import pandas as pd

def clean_transform(df):
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df.fillna(0, inplace=True)

    # Example KPI: Efficiency Score = Output / Hours Worked
    if "Output" in df.columns and "Hours_Worked" in df.columns:
        df["Efficiency_Score"] = df["Output"] / df["Hours_Worked"]
    
    return df

if __name__ == "__main__":
    df = pd.read_csv("data/combined_data.csv")
    df_clean = clean_transform(df)
    df_clean.to_csv("data/cleaned_data.csv", index=False)
    print("✅ Data cleaned and transformed successfully.")