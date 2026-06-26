from datetime import date, timedelta
from typing import Optional

from fastapi import FastAPI, Query
from sqlalchemy import text

from warehouse.load import engine

app = FastAPI(title="Sales Analytics API")


def _filters(
    product: Optional[str],
    start_date: Optional[date],
    end_date: Optional[date],
):
    clauses = []
    params = {}
    if product:
        clauses.append("product = :product")
        params["product"] = product
    if start_date:
        clauses.append("date >= :start_date")
        params["start_date"] = start_date
    if end_date:
        clauses.append("date < :end_exclusive")
        params["end_exclusive"] = end_date + timedelta(days=1)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    return where, params


@app.get("/")
def home():
    return {"service": "analytics-api"}


@app.get("/metrics")
def metrics(
    product: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
):
    where, params = _filters(product, start_date, end_date)
    query = text(f"""
        SELECT
            COUNT(*) AS total_orders,
            COUNT(DISTINCT customer_id) AS unique_customers,
            COALESCE(SUM(amount), 0) AS total_revenue,
            COALESCE(AVG(amount), 0) AS avg_order_value,
            COALESCE(MAX(amount), 0) AS max_order_value
        FROM transactions
        {where}
    """)
    with engine.connect() as conn:
        row = conn.execute(query, params).mappings().one()
    return dict(row)


@app.get("/analytics/by-product")
def by_product(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
):
    where, params = _filters(None, start_date, end_date)
    query = text(f"""
        SELECT
            product,
            COUNT(*) AS orders,
            SUM(amount) AS revenue,
            AVG(amount) AS avg_order_value
        FROM transactions
        {where}
        GROUP BY product
        ORDER BY revenue DESC
    """)
    with engine.connect() as conn:
        rows = conn.execute(query, params).mappings().all()
    return [dict(row) for row in rows]


@app.get("/analytics/daily-trend")
def daily_trend(
    product: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
):
    where, params = _filters(product, start_date, end_date)
    query = text(f"""
        SELECT
            DATE(date) AS day,
            COUNT(*) AS orders,
            SUM(amount) AS revenue
        FROM transactions
        {where}
        GROUP BY DATE(date)
        ORDER BY day
    """)
    with engine.connect() as conn:
        rows = conn.execute(query, params).mappings().all()
    return [dict(row) for row in rows]


@app.get("/analytics/monthly-trend")
def monthly_trend(
    product: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
):
    where, params = _filters(product, start_date, end_date)
    query = text(f"""
        SELECT
            month,
            COUNT(*) AS orders,
            SUM(amount) AS revenue
        FROM transactions
        {where}
        GROUP BY month
        ORDER BY month
    """)
    with engine.connect() as conn:
        rows = conn.execute(query, params).mappings().all()
    return [dict(row) for row in rows]


@app.get("/analytics/top-customers")
def top_customers(
    limit: int = Query(default=10, ge=1, le=100),
    product: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
):
    where, params = _filters(product, start_date, end_date)
    params["limit"] = limit
    query = text(f"""
        SELECT
            customer_id,
            COUNT(*) AS orders,
            SUM(amount) AS total_spend,
            AVG(amount) AS avg_order_value
        FROM transactions
        {where}
        GROUP BY customer_id
        ORDER BY total_spend DESC
        LIMIT :limit
    """)
    with engine.connect() as conn:
        rows = conn.execute(query, params).mappings().all()
    return [dict(row) for row in rows]


@app.get("/analytics/order-distribution")
def order_distribution(
    product: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
):
    where, params = _filters(product, start_date, end_date)
    query = text(f"""
        SELECT
            CASE
                WHEN amount < 1000 THEN 'Under $1k'
                WHEN amount < 2500 THEN '$1k – $2.5k'
                WHEN amount < 5000 THEN '$2.5k – $5k'
                WHEN amount < 7500 THEN '$5k – $7.5k'
                ELSE '$7.5k+'
            END AS bucket,
            COUNT(*) AS orders
        FROM transactions
        {where}
        GROUP BY 1
        ORDER BY MIN(amount)
    """)
    with engine.connect() as conn:
        rows = conn.execute(query, params).mappings().all()
    return [dict(row) for row in rows]


@app.get("/meta/date-range")
def date_range():
    query = text("""
        SELECT
            MIN(DATE(date)) AS min_date,
            MAX(DATE(date)) AS max_date
        FROM transactions
    """)
    with engine.connect() as conn:
        row = conn.execute(query).mappings().one()
    return dict(row)
