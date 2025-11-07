import gspread
from google.oauth2.service_account import Credentials

# Define scopes
scopes = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]

# Load credentials
creds = Credentials.from_service_account_file(
    'creds/credentials.json',
    scopes=scopes
)

# Authorize the client
gc = gspread.authorize(creds)

def update_predictions_to_sheet(ticker, predictions):
    """
    Updates Predicted_Close values (column X) in the respective ticker sheet
    inside the 'StockMarket' Google Spreadsheet.

    Args:
        ticker (str): The worksheet name (e.g., 'RELIANCE.NS')
        predictions (list or array): List of predicted close prices
    """
    try:
        # Open your Google Sheet
        sheet = gc.open("StockMarket")
        worksheet = sheet.worksheet(ticker)

        # Clear old predictions from column X (Predicted_Close)
        worksheet.batch_clear(['X2:X'])

        # Format predictions into list-of-lists for gspread
        pred_values = [[float(p)] for p in predictions]

        # Update starting at X2
        worksheet.update('X2', pred_values)

        print(f"✅ Successfully updated {len(pred_values)} predictions for {ticker}")

    except Exception as e:
        print(f"⚠️ Error updating {ticker} predictions: {e}")


# Optional: Quick test connection (can be commented out)
if __name__ == "__main__":
    sheet = gc.open("StockMarket")
    worksheet = sheet.sheet1
    worksheet.update('A1', [['✅ Connected successfully!']])
    print("Google Sheets connection verified successfully!")
