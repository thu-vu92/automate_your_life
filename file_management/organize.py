import os
import shutil

# Folder to organize — update this path if needed
folder = "/Users/thuvu/Documents/projects/python_projects/test"

# Map file extensions to their destination subfolders
ext_map = {
    ".mp3": "videos",
    ".mp4": "videos",
    ".jpg": "images",
    ".jpeg": "images",
    ".png": "images",
}

# Loop through every item in the folder
for filename in os.listdir(folder):
    filepath = os.path.join(folder, filename)

    # Skip subfolders
    if not os.path.isfile(filepath):
        continue

    # Get the file extension (e.g. ".mp4") and look up its subfolder
    ext = os.path.splitext(filename)[1].lower()
    subfolder = ext_map.get(ext)

    if subfolder:
        # Create the subfolder if it doesn't exist, then move the file
        dest_dir = os.path.join(folder, subfolder)
        os.makedirs(dest_dir, exist_ok=True)
        shutil.move(filepath, os.path.join(dest_dir, filename))
        print(f"Moved: {filename} → {subfolder}/")
    else:
        # File extension not in ext_map — leave it in place
        print(f"Skipped (unknown extension): {filename}")
