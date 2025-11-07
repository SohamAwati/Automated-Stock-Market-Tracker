import os
import glob
import pandas as pd
from datetime import datetime

from dash import Dash, dcc, html, Input, Output
import plotly.express as px
import plotly.graph_objects as go

# =====================================
# 1️⃣ Load Latest Processed Files
# =====================================
def load_latest_data():
    data_dir = "../data/processed"
    tickers = ["RELIANCE.NS", "TCS.NS", "INFY.NS", "AAPL", "TSLA"]
    frames = []

    for ticker in tickers:
        pattern = os.path.join(data_dir, f"{ticker}_processed_*.csv")
        files = glob.glob(pattern)
        if not files:
            continue
        latest = max(files, key=os.path.getctime)
        df = pd.read_csv(latest)
        df["Ticker"] = ticker
        frames.append(df)

    if not frames:
        return pd.DataFrame()

    df_all = pd.concat(frames, ignore_index=True)
    df_all["Date"] = pd.to_datetime(df_all["Date"], errors='coerce', format='mixed')

    return df_all


# =====================================
# 2️⃣ Initialize Dash App
# =====================================
app = Dash(__name__)
app.title = "📈 Stock Tracker Dashboard"

# Load Data
df_all = load_latest_data()

# =====================================
# 3️⃣ App Layout
# =====================================
app.layout = html.Div(
    style={
        "backgroundColor": "#0e1117",
        "color": "white",
        "padding": "20px",
        "fontFamily": "Segoe UI, sans-serif",
    },
    children=[
        # Header
        html.H1(
            "📊 Stock Tracker Dashboard",
            style={
                "textAlign": "center",
                "color": "#f5f5f5",  # bright white text
                "fontWeight": "700",
                "fontSize": "36px",
                "marginBottom": "10px",
            },
        ),

        html.Div(
            [
                html.Label(
                    "Select Stock Tickers:",
                    style={
                        "fontSize": "18px",
                        "color": "#f5f5f5",
                        "marginRight": "10px",
                    },
                ),
                dcc.Dropdown(
                    id="ticker-dropdown",
                    options=[{"label": t, "value": t} for t in sorted(df_all["Ticker"].unique())],
                    value=["RELIANCE.NS", "AAPL"],
                    multi=True,
                    style={
                        "width": "60%",
                        "margin": "auto",
                        "color": "black",
                    },
                ),
            ],
            style={
                "textAlign": "center",
                "marginBottom": "30px",
            },
        ),

        # Tabs
        dcc.Tabs(
            id="tabs",
            value="price",
            children=[
                dcc.Tab(label="Price Trends", value="price"),
                dcc.Tab(label="Daily Returns", value="returns"),
                dcc.Tab(label="Volatility", value="volatility"),
                dcc.Tab(label="RSI", value="rsi"),
                dcc.Tab(label="MACD", value="macd"),
            ],
            style={"fontWeight": "600", "color": "#000"},
        ),

        # Graph Output
        html.Div(id="graph-content", style={"marginTop": "40px"}),

        html.Hr(style={"borderTop": "1px solid #555", "marginTop": "40px"}),

        # Footer
        html.Footer(
            "Developed with by Soham",
            style={
                "textAlign": "center",
                "padding": "12px",
                "color": "#f5f5f5",  # bright white
                "fontSize": "16px",
                "fontWeight": "500",
            },
        ),
    ],
)



# =====================================
# 4️⃣ Callbacks — Dynamic Graph Updates
# =====================================
@app.callback(
    Output("graph-content", "children"),
    [Input("ticker-dropdown", "value"), Input("tabs", "value")]
)
def update_graph(selected_tickers, selected_tab):
    if not selected_tickers:
        return html.H4("Please select at least one stock ticker.", style={"color": "orange"})

    df_filtered = df_all[df_all["Ticker"].isin(selected_tickers)]

    if selected_tab == "price":
        fig = px.line(df_filtered, x="Date", y="Close", color="Ticker", title="Close Price Over Time")
    elif selected_tab == "returns":
        df_filtered["Daily_Return"] = df_filtered.groupby("Ticker")["Close"].pct_change()
        fig = px.line(df_filtered, x="Date", y="Daily_Return", color="Ticker", title="Daily Returns Over Time")
    elif selected_tab == "volatility":
        df_filtered["Volatility"] = df_filtered.groupby("Ticker")["Daily_Return"].rolling(7).std().reset_index(0, drop=True)
        fig = px.line(df_filtered, x="Date", y="Volatility", color="Ticker", title="7-Day Rolling Volatility")
    elif selected_tab == "rsi":
        fig = px.line(df_filtered, x="Date", y="RSI_14", color="Ticker", title="RSI Indicator (14-day)")
        fig.add_hline(y=70, line_dash="dash", line_color="red")
        fig.add_hline(y=30, line_dash="dash", line_color="green")
    elif selected_tab == "macd":
        fig = go.Figure()
        for t in selected_tickers:
            stock = df_filtered[df_filtered["Ticker"] == t]
            fig.add_trace(go.Scatter(x=stock["Date"], y=stock["MACD"], mode="lines", name=f"{t} MACD"))
            fig.add_trace(go.Scatter(x=stock["Date"], y=stock["MACD_Signal"], mode="lines", name=f"{t} Signal"))
        fig.update_layout(title="MACD Comparison", template="plotly_dark")
    else:
        fig = px.line(df_filtered, x="Date", y="Close", color="Ticker", title="Default View")

    fig.update_layout(template="plotly_dark", height=600)
    return dcc.Graph(figure=fig)


# =====================================
# 5️⃣ Run Server
# =====================================
if __name__ == "__main__":
    app.run(debug=True)

