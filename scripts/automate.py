import schedule
import time
import subprocess

def run_workflow():
    print("🚀 Running weekly automation...")
    subprocess.run(["python", "scripts/fetch_data.py"])
    subprocess.run(["python", "scripts/clean_transform.py"])
    subprocess.run(["python", "scripts/push_to_powerbi.py"])
    print("✅ Weekly workflow completed.\n")

schedule.every().monday.at("07:00").do(run_workflow)

while True:
    schedule.run_pending()
    time.sleep(60)