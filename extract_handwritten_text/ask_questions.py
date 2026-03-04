"""
Question Answering System for Extracted Journal Content
Uses local Llama3.2 model via Ollama
"""

import json
import asyncio
import requests
from pathlib import Path
from rich.markup import escape
from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, Input, RichLog, Label, Static
from textual.binding import Binding


OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "llama3.2"

SYSTEM_PROMPT = (
    "You are a helpful assistant answering questions about the user's "
    "handwritten journal entries. Use the provided journal content to "
    "answer accurately. If the answer is not in the journal, say so clearly.\n\n"
    "Journal content:\n{context}"
)


def prepare_context(content_file="extracted_content.json"):
    """Load and combine all content from extracted_content.json."""
    with open(content_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    images = data.get('images', [])
    all_text = []

    for image in images:
        content = image.get('content', '')
        cleaned = (
            content
            .replace('TRANSCRIPTION:', '')
            .replace('DESCRIPTION:', '')
            .strip()
        )
        if not cleaned:
            continue
        all_text.append(cleaned)

    return "\n\n".join(all_text), len(images)


def _build_payload(question, context, stream):
    return {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT.format(context=context)},
            {"role": "user", "content": question},
        ],
        "stream": stream,
        "options": {"num_ctx": 32768},
    }


def ask(question, context):
    """Non-streaming query, used for --question CLI mode."""
    response = requests.post(OLLAMA_URL, json=_build_payload(question, context, stream=False))
    response.raise_for_status()
    return response.json()["message"]["content"]


async def stream_ask(question, context):
    """Async generator that yields text chunks from the Ollama streaming API."""
    loop = asyncio.get_running_loop()
    queue: asyncio.Queue = asyncio.Queue()

    def _stream():
        try:
            with requests.post(
                OLLAMA_URL,
                json=_build_payload(question, context, stream=True),
                stream=True,
            ) as resp:
                resp.raise_for_status()
                for line in resp.iter_lines():
                    if line:
                        data = json.loads(line)
                        chunk = data.get("message", {}).get("content", "")
                        if chunk:
                            loop.call_soon_threadsafe(queue.put_nowait, chunk)
                        if data.get("done"):
                            break
        except Exception as exc:
            loop.call_soon_threadsafe(queue.put_nowait, exc)
        finally:
            loop.call_soon_threadsafe(queue.put_nowait, None)

    loop.run_in_executor(None, _stream)

    while True:
        item = await queue.get()
        if item is None:
            break
        if isinstance(item, Exception):
            raise item
        yield item


class JournalQAApp(App):
    CSS = """
    Screen {
        background: $surface;
    }

    Header {
        background: $primary-darken-2;
    }

    #chat {
        height: 1fr;
        margin: 1 2 0 2;
        padding: 1 2;
        border: round $primary;
        scrollbar-gutter: stable;
    }

    #streaming {
        display: none;
        margin: 0 2;
        padding: 0 2;
        height: auto;
    }

    #streaming.active {
        display: block;
    }

    #status {
        height: 1;
        margin: 0 3;
        color: $text-muted;
    }

    #question {
        margin: 0 2 1 2;
    }
    """

    TITLE = "Journal Q&A"
    SUB_TITLE = MODEL

    BINDINGS = [
        Binding("ctrl+c", "quit", "Quit", show=True),
    ]

    def __init__(self, context: str, info: str):
        super().__init__()
        self.context = context
        self.info = info

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        yield RichLog(id="chat", wrap=True, markup=True, highlight=False)
        yield Static("", id="streaming", markup=True)
        yield Label("", id="status")
        yield Input(placeholder="Ask a question about your journal...", id="question")
        yield Footer()

    def on_mount(self) -> None:
        chat = self.query_one("#chat", RichLog)
        chat.write(f"[dim]{self.info}[/dim]")
        chat.write("[dim]Type your question below and press Enter. Ctrl+C to quit.[/dim]")
        chat.write("")
        self.query_one("#question", Input).focus()

    async def on_input_submitted(self, event: Input.Submitted) -> None:
        question = event.value.strip()
        if not question:
            return

        chat = self.query_one("#chat", RichLog)
        streaming = self.query_one("#streaming", Static)
        status = self.query_one("#status", Label)
        input_widget = self.query_one("#question", Input)

        chat.write(f"[bold cyan]You[/]  {question}")
        input_widget.value = ""
        input_widget.disabled = True
        streaming.add_class("active")

        accumulated = ""
        try:
            async for chunk in stream_ask(question, self.context):
                accumulated += chunk
                streaming.update(f"[bold green] AI[/]  {escape(accumulated)}")
        except requests.exceptions.ConnectionError:
            chat.write(
                "[bold red]Error:[/] Cannot connect to Ollama. "
                "Make sure it is running ([italic]ollama serve[/italic])."
            )
        except Exception as e:
            chat.write(f"[bold red]Error:[/] {escape(str(e))}")
        else:
            if accumulated:
                chat.write(f"[bold green] AI[/]  {escape(accumulated)}")
                chat.write("")
                chat.scroll_end(animate=False)

        streaming.update("")
        streaming.remove_class("active")
        status.update("")
        input_widget.disabled = False
        input_widget.focus()


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Ask questions about extracted journal content")
    parser.add_argument("--content", default="extracted_content.json", help="Path to extracted content JSON")
    parser.add_argument("--question", help="Ask a single question (non-interactive mode)")
    args = parser.parse_args()

    context_cache = Path("journal_context.txt")

    if context_cache.exists():
        context = context_cache.read_text(encoding='utf-8')
        info = f"Loaded journal context from cache · {len(context):,} characters"
    else:
        if not Path(args.content).exists():
            print(f"Error: Content file '{args.content}' not found!")
            print("Please run extract_text.py first to extract content from your images.")
            return

        print(f"Loading content from {args.content}...")
        context, num_images = prepare_context(args.content)
        print(f"Loaded {num_images} images · {len(context):,} characters")

        context_cache.write_text(context, encoding='utf-8')
        print(f"Context cached to {context_cache}")

        info = f"{num_images} journal pages · {len(context):,} characters"

    if args.question:
        answer = ask(args.question, context)
        print(f"Question: {args.question}")
        print(f"Answer: {answer}")
    else:
        JournalQAApp(context, info).run()


if __name__ == "__main__":
    main()
