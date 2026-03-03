import os
import time

# Folder to clean up — update this path if needed
folder = "/Users/thuvu/Documents/projects/python_projects/test"

# 6 months in seconds (6 * 30 days * 24 hours * 60 mins * 60 secs)
SIX_MONTHS = 6 * 30 * 24 * 60 * 60

# Get the current time
now = time.time()

# Loop through every item in the folder
for filename in os.listdir(folder):
    filepath = os.path.join(folder, filename)

    # Skip subfolders
    if not os.path.isfile(filepath):
        continue

    # Get the last modified time of the file
    file_age = now - os.path.getmtime(filepath)

    # Delete the file if it's older than 6 months
    if file_age > SIX_MONTHS:
        os.remove(filepath)
        print(f"Deleted: {filename}")
