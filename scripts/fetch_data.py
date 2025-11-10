import pandas as pd
import glob
import os

def fetch_data(data_folder="data"):
    files = glob.glob(os.path.join(data_folder, "*.xlsx"))
    all_data = []

    for file in files:
        sheet_name = os.path.splitext(os.path.basename(file))[0]
        df = pd.read_excel(file)
        df["Department"] = sheet_name
        all_data.append(df)

    combined_df = pd.concat(all_data, ignore_index=True)
    combined_df.to_csv("data/combined_data.csv", index=False)
    print("✅ Data combined successfully.")
    return combined_df

if __name__ == "__main__":
    fetch_data()