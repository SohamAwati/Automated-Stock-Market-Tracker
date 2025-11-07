import os
from joblib import dump, load
import pandas as pd
import gspread
from gspread_dataframe import set_with_dataframe
from gspread import WorksheetNotFound
from oauth2client.service_account import ServiceAccountCredentials

# ensure models directory exists
os.makedirs("models", exist_ok=True)

def save_model(model, name):
    path = f"models/{name}.joblib"
    dump(model, path)
    print(f"✅ Saved model: {path}")
    return path

def load_model(name):
    return load(f"models/{name}.joblib")

# Google Sheets Auth + Upload
def auth_gs(json_creds_path):
    scope = ['https://spreadsheets.google.com/feeds','https://www.googleapis.com/auth/drive']
    creds = ServiceAccountCredentials.from_json_keyfile_name(json_creds_path, scope)
    client = gspread.authorize(creds)
    return client

def push_predictions_df(spreadsheet_name, predictions_df, json_creds_path, worksheet_name="Predictions"):
    client = auth_gs(json_creds_path)
    sh = client.open(spreadsheet_name)

    try:
        worksheet = sh.worksheet(worksheet_name)
        existing = pd.DataFrame(worksheet.get_all_records())

        # ✅ Add Run_Date if missing
        if "Run_Date" not in predictions_df.columns:
            from datetime import datetime
            predictions_df["Run_Date"] = datetime.now().date().isoformat()

        if "Run_Date" not in existing.columns:
            existing["Run_Date"] = None

        # ✅ Identify duplicates by (Ticker + Run_Date)
        updated = existing.copy()

        for _, new_row in predictions_df.iterrows():
            ticker = new_row["Ticker"]
            run_date = new_row["Run_Date"]

            # Check if same ticker and date already exist
            mask = (updated["Ticker"] == ticker) & (updated["Run_Date"] == run_date)

            if mask.any():
                # ✅ Replace existing row
                updated.loc[mask, :] = new_row
                print(f"🔁 Updated existing prediction for {ticker} ({run_date})")
            else:
                # ✅ Append new row
                updated = pd.concat([updated, pd.DataFrame([new_row])], ignore_index=True)
                print(f"➕ Added new prediction for {ticker} ({run_date})")

        # ✅ Write back to sheet
        worksheet.clear()
        set_with_dataframe(worksheet, updated.reset_index(drop=True))
        print(f"✅ Google Sheet updated successfully for {len(predictions_df)} record(s).")

    except gspread.WorksheetNotFound:
        # ✅ If no sheet yet, create and write first predictions
        worksheet = sh.add_worksheet(title=worksheet_name, rows="100", cols="20")
        set_with_dataframe(worksheet, predictions_df.reset_index(drop=True))
        print(f"🆕 Created new sheet '{worksheet_name}' and added predictions.")

