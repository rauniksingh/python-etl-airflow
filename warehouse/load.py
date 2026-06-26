from sqlalchemy import create_engine

engine = create_engine(
    "postgresql://user:password@localhost/sales"
)

def load(df):
    df.to_sql(
        "transactions",
        engine,
        if_exists="append",
        chunksize=50000,
        index=False
    )