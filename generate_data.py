import pandas as pd
import numpy as np

rows = 1000000

df = pd.DataFrame({
    "order_id": np.arange(rows),
    "customer_id": np.random.randint(1,500000,rows),
    "product": np.random.choice(["Laptop","Phone","Tablet"], rows),
    "amount": np.random.randint(100,10000,rows),
    "date": pd.date_range("2025-01-01", periods=rows, freq="min")
})

df.to_csv("data/raw/sales.csv", index=False)
print("Generated data")