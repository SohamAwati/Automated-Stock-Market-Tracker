# 📈 Automated Stock Price Tracker

## 🧩 Phase 1 — Environment Setup

### 🎯 Objective
Set up the development environment, dependencies, folder structure, and connect to Google Sheets for data storage.

---

## 🧱 Project Structure
StockTracker/
├── data/ # For raw & processed stock data
├── scripts/ # Python scripts (API fetchers, automation, ML models)
├── notebooks/ # Jupyter notebooks for analysis and testing
├── reports/ # Charts, visual summaries, reports
├── creds/ # API credentials (Google Sheets, Telegram, etc.)
├── README.md # Project documentation
└── requirements.txt # List of dependencies
---

## ⚙️ Virtual Environment Setup

### Windows
```bash
python -m venv venv
venv\Scripts\activate
Install dependencies:

pip install yfinance pandas numpy scipy scikit-learn matplotlib \
gspread google-auth statsmodels prophet mplfinance ta python-telegram-bot


Freeze requirements:

pip freeze > requirements.txt