import schedule
import time
import subprocess

def job():
    # Run the cleanup script as a separate process
    subprocess.run(["python3", "/Users/thuvu/Documents/projects/python_projects/automation/file_management/cleanup.py"])
    print("cleanup.py executed.")
    # Run the organize script as a separate process
    subprocess.run(["python3", "/Users/thuvu/Documents/projects/python_projects/automation/file_management/organize.py"])
    print("organize.py executed.")

# Schedule the job to run every day at 9:00am
schedule.every().monday.at("09:00").do(job)

print("Scheduler running... Press Ctrl+C to stop.")

# Keep the script alive, checking every 60 seconds if a job is due
while True:
    schedule.run_pending()
    time.sleep(60)
