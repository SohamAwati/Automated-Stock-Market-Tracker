import yfinance as yf
import pandas as pd
import gspread
from oauth2client.service_account import ServiceAccountCredentials


# =======================================================
# 1️⃣ GOOGLE SHEETS CONNECTION
# =======================================================
def connect_to_gsheet(sheet_name, worksheet_name):
    scope = [
        "https://spreadsheets.google.com/feeds",
        "https://www.googleapis.com/auth/drive"
    ]
    creds = ServiceAccountCredentials.from_json_keyfile_name('creds/credentials.json', scope)
    client = gspread.authorize(creds)
    workbook = client.open(sheet_name)

    # Try to open worksheet, else create one
    try:
        sheet = workbook.worksheet(worksheet_name)
    except gspread.exceptions.WorksheetNotFound:
        print(f"🆕 Creating new worksheet '{worksheet_name}'...")
        sheet = workbook.add_worksheet(title=worksheet_name, rows=2000, cols=20)

    return sheet


# =======================================================
# 2️⃣ FETCH STOCK DATA
# =======================================================
def fetch_stock_data(ticker, period="6mo"):
    print(f"\n📈 Fetching data for {ticker}...")
    data = yf.download(ticker, period=period, interval='1d', auto_adjust=True, progress=True)

    if data.empty:
        print(f"⚠️ No data for {ticker}. Skipping.")
        return pd.DataFrame()

    # Reset index
    data.reset_index(inplace=True)

    # 🔧 Flatten MultiIndex columns (fix)
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = ['_'.join(col).strip() if isinstance(col, tuple) else col for col in data.columns]
        # After flattening, rename for simplicity
        rename_map = {
            f"Date_": "Date", f"Date": "Date",
            f"Open_{ticker}": "Open",
            f"High_{ticker}": "High",
            f"Low_{ticker}": "Low",
            f"Close_{ticker}": "Close",
            f"Adj Close_{ticker}": "Adj Close",
            f"Volume_{ticker}": "Volume"
        }
        data.rename(columns=rename_map, inplace=True)

    # Ensure essential columns exist
    if "Adj Close" not in data.columns:
        data["Adj Close"] = data["Close"]

    # Format Date column
    data["Date"] = pd.to_datetime(data["Date"]).dt.strftime("%Y-%m-%d")

    # Keep only essential columns
    keep_cols = ["Date", "Open", "High", "Low", "Close", "Adj Close", "Volume"]
    df = data[[col for col in keep_cols if col in data.columns]]

    print(f"✅ Fetched {len(df)} rows for {ticker}. Columns: {list(df.columns)}")
    return df



# =======================================================
# 3️⃣ SAFE PUSH TO GOOGLE SHEETS
# =======================================================
def push_to_sheet(sheet, df):
    if df.empty:
        print(f"⚠️ Skipping upload for {sheet.title}: no data available.")
        return

    # Fill NaN & convert to strings
    df = df.fillna("").astype(str)

    # Combine header + rows into one list of lists
    values = [list(df.columns)] + df.values.tolist()

    # --- Fix: Explicitly ensure all elements are str, no nested lists ---
    clean_values = []
    for row in values:
        clean_values.append([str(item) for item in row])

    # Clear sheet
    sheet.clear()

    # Upload directly (no chunk nesting)
    try:
        sheet.update("A1", clean_values)
        print(f"☁️ Updated Google Sheet → {sheet.title} ({len(df)} rows)")
    except Exception as e:
        print(f"❌ Upload error for {sheet.title}: {e}")


# =======================================================
# 4️⃣ MAIN EXECUTION
# =======================================================
if __name__ == "__main__":
    SHEET_NAME = "StockMarket"
    STOCKS = ["RELIANCE.NS", "TCS.NS", "INFY.NS", "AAPL", "TSLA"]

    for ticker in STOCKS:
        try:
            df = fetch_stock_data(ticker)
            sheet = connect_to_gsheet(SHEET_NAME, ticker)
            push_to_sheet(sheet, df)
        except Exception as e:
            print(f"❌ Error processing {ticker}: {e}")

    print("\n✅ All stock data updated successfully!")
