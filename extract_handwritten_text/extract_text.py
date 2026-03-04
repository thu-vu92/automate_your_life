"""
Journal Text Extractor using Ollama
Extracts text and descriptions from handwritten journal images
"""

import os
import json
from pathlib import Path
from tqdm import tqdm
import ollama


class JournalExtractor:
    def __init__(self, model_name="qwen3-vl"):
        """
        Initialize the extractor with an Ollama vision model

        Args:
            model_name: Ollama model name (must be pulled first via `ollama pull <model>`)
        """
        self.model_name = model_name
        print(f"Using Ollama model: {model_name}")
        print("Make sure Ollama is running and the model is pulled:")
        print(f"  ollama pull {model_name}\n")

    def extract_from_image(self, image_path):
        """
        Extract text and description from a single image

        Args:
            image_path: Path to the image file

        Returns:
            dict with extracted text and description
        """
        print(f"  Processing {Path(image_path).name}...")

        response = ollama.chat(
            model=self.model_name,
            messages=[{
                'role': 'user',
                'content': (
                    "Respond with exactly these two sections:\n\n"
                    "TRANSCRIPTION:\n"
                    "<copy every word of handwritten text exactly as written, write [illegible] for unreadable words>\n\n"
                    "DESCRIPTION:\n"
                    "<list only drawings, sketches, or diagrams; write None if there are none>"
                ),
                'images': [str(image_path)]
            }]
        )

        response_text = response['message']['content'].strip()

        if "DESCRIPTION:" in response_text:
            parts = response_text.split("DESCRIPTION:", 1)
            text = parts[0].replace("TRANSCRIPTION:", "").strip()
            description = parts[1].strip()
        else:
            text = response_text
            description = ""

        return {'text': text, 'description': description}

    def process_folder(self, folder_path, output_file="extracted_content.json"):
        """
        Process all PNG images in a folder

        Args:
            folder_path: Path to folder containing PNG images
            output_file: Path to save the extracted content

        Returns:
            dict with all extracted content
        """
        folder = Path(folder_path)
        image_files = sorted(folder.glob("*.jpg")) + sorted(folder.glob("*.JPG"))

        if not image_files:
            print(f"No JPG files found in {folder_path}")
            return None

        print(f"Found {len(image_files)} PNG images")
        print("=" * 60)

        all_content = {
            'images': [],
            'concatenated_content': ''
        }

        for img_path in tqdm(image_files, desc="Processing images"):
            try:
                result = self.extract_from_image(img_path)

                image_content = (
                    f"TRANSCRIPTION:\n{result['text']}\n\n"
                    f"DESCRIPTION:\n{result['description']}"
                )

                all_content['images'].append({
                    'filename': img_path.name,
                    'content': image_content
                })

                all_content['concatenated_content'] += f"\n\n--- From {img_path.name} ---\n{image_content}"

            except Exception as e:
                print(f"\nError processing {img_path.name}: {e}")
                continue

        # Save to JSON
        output_path = Path(output_file)
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(all_content, f, indent=2, ensure_ascii=False)

        print(f"\n{'=' * 60}")
        print(f"Extraction complete! Results saved to: {output_path}")
        print(f"Total images processed: {len(all_content['images'])}")

        return all_content


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Extract text from handwritten journal images using Ollama")
    parser.add_argument("folder", help="Path to folder containing PNG images")
    parser.add_argument("--output", default="extracted_content.json", help="Output JSON file")
    parser.add_argument("--model", default="qwen3-vl", help="Ollama model to use")

    args = parser.parse_args()

    if not os.path.exists(args.folder):
        print(f"Error: Folder '{args.folder}' not found!")
        return

    extractor = JournalExtractor(model_name=args.model)
    extractor.process_folder(args.folder, args.output)


if __name__ == "__main__":
    main()
