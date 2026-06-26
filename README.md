# Analytics Platform Demo

Python analytics pipeline.

Stack:
- Python
- Airflow DAG
- Pandas ETL
- PostgreSQL loader
- FastAPI analytics API
- Streamlit dashboard

Run:
1. pip install -r requirements.txt
2. python generate_data.py
3. python pipeline.py
4. uvicorn api.main:app --reload
5. streamlit run dashboard/app.py