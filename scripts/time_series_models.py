from prophet import Prophet
from scripts.utils_models import save_model
import pandas as pd

def train_prophet(df, ticker, periods_list=[7,30]):
    df_prop = df.reset_index().rename(columns={'Date':'ds','Close':'y'})
    m = Prophet(daily_seasonality=True)
    m.fit(df_prop)
    future = m.make_future_dataframe(periods=max(periods_list))
    forecast = m.predict(future)
    save_model(m, f"{ticker}_prophet")

    results = {}
    for p in periods_list:
        results[p] = forecast[['ds','yhat','yhat_lower','yhat_upper']].tail(p)
    return results
