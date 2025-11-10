import os
import shutil

os.makedirs("dashboard", exist_ok=True)

def export_to_powerbi():
    src = "data/cleaned_data.csv"
    dst = "dashboard/cleaned_data.csv"
    shutil.copy(src, dst)
    print("✅ Data exported for Power BI dashboard.")

if __name__ == "__main__":
    export_to_powerbi()