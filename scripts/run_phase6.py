# scripts/run_phase6.py
import os
import glob
import pandas as pd
from datetime import datetime

# your existing model trainers / utilities
from scripts.regression_models import train_regression_models
from scripts.time_series_models import train_prophet
from scripts.classification_models import train_classifiers
from scripts.utils_models import push_predictions_df

# new helper to update the main ticker sheet
from scripts.verify_gsheets import update_predictions_to_sheet


def run_phase6_for_ticker(df, ticker, spreadsheet_name, creds_path):
    """
    Run ML models for a single ticker, push short summary to Predictions sheet,
    update main ticker tab's Predicted_Close column (X),
    and log results in model_summary.csv.
    """
    print(f"\n🚀 Running Phase 6 for {ticker}")

    # --- Train Models ---
    try:
        reg_results = train_regression_models(df, ticker)
    except Exception as e:
        print(f"⚠️ Regression training failed for {ticker}: {e}")
        reg_results = {}

    try:
        prop_results = train_prophet(df, ticker)
    except Exception as e:
        print(f"⚠️ Prophet training failed for {ticker}: {e}")
        prop_results = {}

    try:
        clf_results = train_classifiers(df, ticker)
    except Exception as e:
        print(f"⚠️ Classification training failed for {ticker}: {e}")
        clf_results = {}

    # --- Helper function to ensure scalar outputs ---
    import numpy as np
    def safe_scalar(value):
        if isinstance(value, (list, np.ndarray)):
            return float(value[0])
        try:
            return float(value)
        except Exception:
            return None

    # --- Select Best Regression & Classification Models ---
    best_reg_model, best_rmse = None, float("inf")
    for name, metrics in reg_results.items():
        rmse = safe_scalar(metrics.get("rmse"))
        if rmse is not None and rmse < best_rmse:
            best_rmse = rmse
            best_reg_model = name

    best_clf_model, best_acc = None, -1
    for name, metrics in clf_results.items():
        acc = safe_scalar(metrics.get("accuracy"))
        if acc is not None and acc > best_acc:
            best_acc = acc
            best_clf_model = name

    next_close_pred = best_rmse if best_rmse != float("inf") else None
    next_trend_pred = best_acc if best_acc >= 0 else None

    # --- Build Predictions DataFrame ---
    from datetime import datetime
    predictions_df = pd.DataFrame([{
        "Ticker": ticker,
        "NextDay_Close_Pred": next_close_pred,
        "NextDay_Trend_Pred": next_trend_pred,
        "Best_Regression_Model": best_reg_model,
        "Best_Classification_Model": best_clf_model,
        "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }])

    # --- Push Predictions to Google Sheets ---
    try:
        push_predictions_df(
            spreadsheet_name,
            predictions_df,
            creds_path,
            worksheet_name="Predictions"
        )
        print(f"✅ Predictions uploaded to Google Sheets tab: 'Predictions'")
    except Exception as e:
        print(f"⚠️ Failed to push summary Predictions for {ticker}: {e}")

    # --- Write Results Markdown Report ---
    try:
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        reports_dir = os.path.join(base_dir, "reports")
        os.makedirs(reports_dir, exist_ok=True)
        report_path = os.path.join(reports_dir, "model_results.md")
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        with open(report_path, "a", encoding="utf-8") as f:
            f.write(f"\n\n## 📈 {ticker} - Results ({timestamp})\n\n")
            f.write("### 🧮 Regression Models:\n")
            for model_name, metrics in reg_results.items():
                f.write(
                    f"- {model_name}: MAE={safe_scalar(metrics.get('mae'))}, "
                    f"RMSE={safe_scalar(metrics.get('rmse'))}, "
                    f"R²={safe_scalar(metrics.get('r2'))}\n"
                )

            f.write("\n### 🎯 Classification Models:\n")
            for model_name, metrics in clf_results.items():
                f.write(
                    f"- {model_name}: Accuracy={safe_scalar(metrics.get('accuracy'))}, "
                    f"F1={safe_scalar(metrics.get('f1'))}\n"
                )

            if prop_results and isinstance(prop_results, dict):
                for v in prop_results.values():
                    if isinstance(v, pd.DataFrame) and "yhat" in v.columns:
                        avg_pred = v["yhat"].mean()
                        f.write(f"\n### 🔮 Prophet Forecast (7d avg): {avg_pred:.2f}\n")
                        break
    except Exception as e:
        print(f"⚠️ Failed to write markdown report for {ticker}: {e}")

    # --- Write CSV Summary ---
    try:
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        reports_dir = os.path.join(base_dir, "reports")
        os.makedirs(reports_dir, exist_ok=True)
        summary_path = os.path.join(reports_dir, "model_summary.csv")

        summary_rows = []

        # Regression Models
        for model_name, metrics in reg_results.items():
            summary_rows.append({
                "Ticker": ticker,
                "Category": "Regression",
                "Model": model_name,
                "MAE": safe_scalar(metrics.get("mae")),
                "RMSE": safe_scalar(metrics.get("rmse")),
                "R2": safe_scalar(metrics.get("r2")),
                "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })

        # Classification Models
        for model_name, metrics in clf_results.items():
            summary_rows.append({
                "Ticker": ticker,
                "Category": "Classification",
                "Model": model_name,
                "Accuracy": safe_scalar(metrics.get("accuracy")),
                "F1": safe_scalar(metrics.get("f1")),
                "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })

        df_new = pd.DataFrame(summary_rows)

        if os.path.exists(summary_path):
            df_existing = pd.read_csv(summary_path)
            df_all = pd.concat([df_existing, df_new], ignore_index=True)
        else:
            df_all = df_new

        # ✅ Moved OUTSIDE 'else' block
        df_all.to_csv(summary_path, index=False)
        print(f"📊 Model performance summary updated for {ticker}")

    except Exception as e:
        print(f"⚠️ Failed to save model summary for {ticker}: {e}")

    print(f"✅ Completed {ticker}\n")



def run_phase6_all(spreadsheet_name, creds_path):
    """
    Runs Phase 6 (ML Models) for ALL processed stock files in /data/processed.
    Automatically calls run_phase6_for_ticker() for each CSV and logs results.
    """
    from datetime import datetime

    print("🚀 Starting automated Phase 6 for all processed tickers...\n")

    # --- Setup paths ---
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    processed_dir = os.path.join(base_dir, "data", "processed")
    reports_dir = os.path.join(base_dir, "reports")
    os.makedirs(reports_dir, exist_ok=True)

    # --- Validate credentials path ---
    creds_full_path = os.path.abspath(creds_path)
    if not os.path.exists(creds_full_path):
        print(f"❌ Credentials file not found: {creds_full_path}")
        print("💡 Tip: Make sure your creds/credentials.json file exists and path is correct.")
        return

    print(f"✅ Using credentials: {creds_full_path}\n")

    # --- Find all processed CSVs ---
    csv_files = glob.glob(os.path.join(processed_dir, "*_processed_*.csv"))

    if not csv_files:
        print("⚠️ No processed CSV files found in /data/processed/. Please complete Phase 3 first.")
        return

    print(f"🔍 Found {len(csv_files)} processed files:\n")
    for f in csv_files:
        print(f"   📄 {os.path.basename(f)}")

    # --- Initialize report log ---
    summary_log_path = os.path.join(reports_dir, "phase6_run_log.txt")
    start_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(summary_log_path, "a", encoding="utf-8") as log:
        log.write(f"\n\n=============================\n")
        log.write(f"🚀 Phase 6 Run Started: {start_time}\n")
        log.write(f"=============================\n")

    successful, failed = [], []

    # --- Loop through each file ---
    for file_path in csv_files:
        try:
            # Extract ticker from filename (e.g., RELIANCE.NS_processed_20251021.csv)
            file_name = os.path.basename(file_path)
            ticker = file_name.replace("_processed_", "_").replace(".csv", "").split("_")[0]

            print(f"\n📊 Processing {ticker} ({file_name}) ...")
            df = pd.read_csv(file_path, parse_dates=["Date"])

            run_phase6_for_ticker(df, ticker, spreadsheet_name, creds_full_path)
            successful.append(ticker)

            with open(summary_log_path, "a", encoding="utf-8") as log:
                log.write(f"✅ {ticker} completed successfully at {datetime.now().strftime('%H:%M:%S')}\n")

        except Exception as e:
            print(f"⚠️ Skipped {file_path} due to error: {e}")
            failed.append(ticker if 'ticker' in locals() else file_path)

            with open(summary_log_path, "a", encoding="utf-8") as log:
                log.write(f"❌ {ticker if 'ticker' in locals() else file_path} failed: {e}\n")

    # --- Final summary ---
    end_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print("\n=============================")
    print(f"🏁 Phase 6 Completed: {end_time}")
    print("=============================\n")

    print(f"✅ Successful tickers: {len(successful)} → {', '.join(successful) if successful else 'None'}")
    print(f"⚠️ Failed tickers: {len(failed)} → {', '.join(failed) if failed else 'None'}")

    with open(summary_log_path, "a", encoding="utf-8") as log:
        log.write(f"\n✅ Successful tickers: {', '.join(successful)}")
        log.write(f"\n⚠️ Failed tickers: {', '.join(failed)}")
        log.write(f"\n🏁 Phase 6 Run Completed: {end_time}\n")
        log.write("=============================\n")

    print("\n📊 Results logged in:")
    print(f"   🧾 /reports/model_results.md")
    print(f"   📈 /reports/model_summary.csv")
    print(f"   🪶 /reports/phase6_run_log.txt\n")



if __name__ == "__main__":
    # default args (adjust if needed)
    run_phase6_all(
        spreadsheet_name="StockMarket",
        creds_path="creds/credentials.json"
    )
