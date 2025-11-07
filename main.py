import subprocess
import datetime

def log(msg):
    print(f"[{datetime.datetime.now()}] {msg}")

def run(script):
    log(f"Running {script}...")
    subprocess.run(["python", script], check=True)
    log(f"Completed {script}")

if __name__ == "__main__":
    try:
        log("=== Automated Stock Tracker Run Started ===")
        
        # 1️⃣ Fetch latest data
        run("scripts/fetch_data.py")
        
        # 2️⃣ Preprocess data
        run("scripts/preprocess_data.py")
        
        # 3️⃣ Run predictions
        run("scripts/predict_prices.py")
        
        # 4️⃣ Generate updated visuals/dashboard
        run("scripts/generate_dashboard.py")
        
        log("=== All Tasks Completed Successfully ===")
    
    except Exception as e:
        log(f"❌ Error: {e}")
