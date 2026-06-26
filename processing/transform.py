import pandas as pd

def transform(df):
    df["date"] = pd.to_datetime(df["date"])
    df["month"] = df["date"].dt.month
    return df.dropna()