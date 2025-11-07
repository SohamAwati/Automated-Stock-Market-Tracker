from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from scripts.utils_models import save_model

import pandas as pd

def make_supervised(df, target_col="Close", n_lag=3):
    df = df.copy()
    for lag in range(1, n_lag+1):
        df[f"lag_{lag}"] = df[target_col].shift(lag)
    df['target_next'] = df[target_col].shift(-1)
    df = df.dropna()
    X = df.drop(columns=['target_next'])
    y = df['target_next']
    return X, y

def train_regression_models(df, ticker, n_lag=3):
    X, y = make_supervised(df, n_lag=n_lag)

    # Keep only numeric columns to avoid datetime/object dtype errors
    X = X.select_dtypes(include=['number'])

    tscv = TimeSeriesSplit(n_splits=5)
    models = {
        "linear": LinearRegression(),
        "rf": RandomForestRegressor(n_estimators=200, random_state=42)
    }

    train_idx, test_idx = list(tscv.split(X))[-1]
    X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
    y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]

    results = {}
    for name, model in models.items():
        model.fit(X_train, y_train)
        pred = model.predict(X_test)
        mae = mean_absolute_error(y_test, pred)
        rmse = mean_squared_error(y_test, pred) ** 0.5
        r2 = r2_score(y_test, pred)
        results[name] = {"mae": mae, "rmse": rmse, "r2": r2}
        save_model(model, f"{ticker}_{name}_reg")

    return results

