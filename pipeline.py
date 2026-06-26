from ingestion.extract import extract
from processing.transform import transform
from warehouse.load import load

def run():
    data = extract()
    cleaned = transform(data)
    load(cleaned)

if __name__ == "__main__":
    run()