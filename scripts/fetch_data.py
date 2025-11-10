import gspread
import pandas as pd
from oauth2client.service_account import ServiceAccountCredentials

scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
creds = ServiceAccountCredentials.from_json_keyfile_name("config/credentials.json", scope)
client = gspread.authorize(creds)

def fetch_data(sheet_name, worksheet_name):
    sheet = client.open(sheet_name).worksheet(worksheet_name)
    data = sheet.get_all_records()
    return pd.DataFrame(data)

if __name__ == "__main__":
    df_sales = fetch_data("Department_Data", "Sales")
    df_ops = fetch_data("Department_Data", "Operations")
    df_fin = fetch_data("Department_Data", "Finance")
    combined_df = pd.concat([df_sales, df_ops, df_fin])
    combined_df.to_csv("data/combined_data.csv", index=False)