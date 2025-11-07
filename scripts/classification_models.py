from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, confusion_matrix
from scripts.utils_models import save_model
import pandas as pd
import numpy as np

def make_class_labels(df, target_col='Close', threshold=0.005):
    df = df.copy()
    df['pct_change_next'] = df[target_col].pct_change().shift(-1)
    def lbl(x):
        if x > threshold: return "Rise"
        if x < -threshold: return "Fall"
        return "Stable"
    df['label'] = df['pct_change_next'].apply(lambda x: lbl(x) if pd.notna(x) else np.nan)
    df = df.dropna(subset=['label'])
    # ✅ Keep numeric features only (avoid datetime columns)
    df = df.select_dtypes(include=['number']).join(df['label'])
    return df


def train_classifiers(df, ticker):
    dfc = make_class_labels(df)
    features = [c for c in dfc.columns if c not in ['label','pct_change_next']]
    X, y = dfc[features], dfc['label']
    split = int(len(X)*0.8)
    X_train, X_test = X.iloc[:split], X.iloc[split:]
    y_train, y_test = y.iloc[:split], y.iloc[split:]

    pipelines = {
        'logreg': Pipeline([('scaler', StandardScaler()), ('clf', LogisticRegression(max_iter=1000))]),
        'rf': Pipeline([('scaler', StandardScaler()), ('clf', RandomForestClassifier(n_estimators=200, random_state=42))])
    }

    results = {}
    for name, pl in pipelines.items():
        pl.fit(X_train, y_train)
        pred = pl.predict(X_test)
        results[name] = {
            "accuracy": accuracy_score(y_test, pred),
            "f1": f1_score(y_test, pred, average='macro'),
            "confusion": confusion_matrix(y_test, pred)
        }
        save_model(pl, f"{ticker}_{name}_clf")
    return results
