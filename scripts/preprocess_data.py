import pandas as pd
import numpy as np
import os
import ta  # Technical Analysis library
from datetime import datetime
import gspread
from oauth2client.service_account import ServiceAccountCredentials

# ============================================================
# 1️⃣ GOOGLE SHEETS CONNECTION
# ============================================================
def connect_to_gsheet(sheet_name, worksheet_name):
    scope = [
        "https://spreadsheets.google.com/feeds",
        "https://www.googleapis.com/auth/drive"
    ]
    creds = ServiceAccountCredentials.from_json_keyfile_name('creds/credentials.json', scope)
    client = gspread.authorize(creds)
    workbook = client.open(sheet_name)

    try:
        sheet = workbook.worksheet(worksheet_name)
    except gspread.exceptions.WorksheetNotFound:
        print(f"🆕 Worksheet '{worksheet_name}' not found. Creating...")
        sheet = workbook.add_worksheet(title=worksheet_name, rows=2000, cols=20)

    data = pd.DataFrame(sheet.get_all_records())
    return data, sheet


# ============================================================
# 2️⃣ FEATURE ENGINEERING
# ============================================================
def preprocess_data(df):
    if df.empty:
        print("⚠️ Empty worksheet — skipping.")
        return pd.DataFrame()

    required_cols = ['Date', 'Open', 'High', 'Low', 'Close', 'Volume']
    for col in required_cols:
        if col not in df.columns:
            print(f"⚠️ Missing column '{col}' in data. Please check your raw data structure.")
            return pd.DataFrame()

    df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
    df = df.sort_values('Date')
    df.set_index('Date', inplace=True)

    # ✅ Replace deprecated fillna(method='ffill') warning
    df = df.ffill()

    # --- Feature Engineering ---
    df['Daily_Return'] = df['Close'].pct_change()
    df['MA_7'] = df['Close'].rolling(window=7).mean()
    df['MA_30'] = df['Close'].rolling(window=30).mean()
    df['Volume_Change'] = df['Volume'].pct_change()
    df['Volatility'] = df['Daily_Return'].rolling(window=7).std()

    df['RSI_14'] = ta.momentum.RSIIndicator(df['Close'], window=14).rsi()

    macd = ta.trend.MACD(df['Close'])
    df['MACD'] = macd.macd()
    df['MACD_Signal'] = macd.macd_signal()
    df['MACD_Hist'] = macd.macd_diff()

    bollinger = ta.volatility.BollingerBands(df['Close'], window=20, window_dev=2)
    df['BB_High'] = bollinger.bollinger_hband()
    df['BB_Low'] = bollinger.bollinger_lband()
    df['BB_Width'] = df['BB_High'] - df['BB_Low']

    df = df.fillna(0)
    df.reset_index(inplace=True)

    print(f"✅ Processed {len(df)} records with {len(df.columns)} features.")
    return df


# ============================================================
# 3️⃣ SAVE & PUSH BACK TO SHEETS
# ============================================================
def save_and_push(df, sheet_name, worksheet_name):
    if df.empty:
        print(f"⚠️ Skipping upload for {worksheet_name}: No data.")
        return

    # Save locally
    os.makedirs('data/processed', exist_ok=True)
    filename = f"data/processed/{worksheet_name}_processed_{datetime.now().strftime('%Y%m%d')}.csv"
    df.to_csv(filename, index=False)
    print(f"💾 Saved processed data to: {filename}")

    # ✅ Convert all values to plain strings for Sheets
    df = df.fillna("")
    for col in df.columns:
        df[col] = df[col].apply(lambda x: str(x) if isinstance(x, (pd.Timestamp, np.datetime64)) else x)

    # Upload
    try:
        _, sheet = connect_to_gsheet(sheet_name, worksheet_name)
        sheet.clear()
        sheet.update(range_name="A1", values=[df.columns.tolist()] + df.values.tolist())
        print(f"☁️ Updated Google Sheet: {sheet_name} → {worksheet_name}")
    except Exception as e:
        print(f"❌ Upload error for {worksheet_name}: {e}")


# ============================================================
# 4️⃣ MAIN EXECUTION
# ============================================================
if __name__ == "__main__":
    SHEET_NAME = "StockMarket"
    WORKSHEETS = ["RELIANCE.NS", "TCS.NS", "INFY.NS", "AAPL", "TSLA"]

    for ws in WORKSHEETS:
        print(f"\n🔹 Processing {ws}...")
        try:
            df_raw, _ = connect_to_gsheet(SHEET_NAME, ws)
            df_processed = preprocess_data(df_raw)
            save_and_push(df_processed, SHEET_NAME, ws)
        except Exception as e:
            print(f"❌ Error processing {ws}: {e}")
