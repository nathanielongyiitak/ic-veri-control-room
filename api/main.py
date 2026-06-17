from fastapi import FastAPI, BackgroundTasks
from pymongo import MongoClient
from prometheus_client import Counter, make_asgi_app
import re

app = FastAPI(title="MediaTek EDA Data Platform")

# 1. OBSERVABILITY: Define the Prometheus metric
# This counter tracks exactly how many violation records pass through our pipeline
VIOLATIONS_PROCESSED = Counter('drc_violations_processed_total', 'Total parsed layout violations')

# 2. DATABASE BINDING: Connect via Docker's internal network
# We use 'eda_db' (the container name) and 27017 (the internal port), NOT 8050.
client = MongoClient("mongodb://eda_db:27017/")
db = client["mediatek_simulations"]
collection = db["verification_logs"]

# Mount the metrics endpoint so Prometheus can scrape it
metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)

# 3. THE PIPELINE: Your memory-safe generator and batch loader
def run_etl_pipeline(file_path: str):
    start_pattern = re.compile(r"▲ TYPE:\s*(.*)")
    # (Assume the rest of the regex patterns from Phase 1 are here)
    
    batch = []
    batch_size = 2000

    try:
        with open(file_path, "r", encoding="utf-8") as file:
            for line in file:
                match = start_pattern.search(line.strip())
                if match:
                    record = {"type": match.group(1), "status": "FAILED"}
                    batch.append(record)
                    
                    if len(batch) >= batch_size:
                        collection.insert_many(batch)
                        # Increment the Prometheus metric by the batch size
                        VIOLATIONS_PROCESSED.inc(len(batch))
                        batch = []
            
            # Flush remaining records
            if batch:
                collection.insert_many(batch)
                VIOLATIONS_PROCESSED.inc(len(batch))
                
    except FileNotFoundError:
        print(f"Log file {file_path} not found. Awaiting data drop.")

# 4. THE API ENDPOINTS
@app.post("/jobs/trigger")
def trigger_extraction(background_tasks: BackgroundTasks):
    """
    An orchestration tool like Apache Airflow hits this endpoint to start the job.
    We run it as a BackgroundTask so the API doesn't freeze while processing 50GB of data.
    """
    log_file = "/app/sample_run.log"
    background_tasks.add_task(run_etl_pipeline, log_file)
    return {"status": "success", "message": "Extraction pipeline initiated in background."}

@app.get("/violations/summary")
def get_summary():
    """Downstream analyst dashboards hit this to get instant metrics."""
    pipeline = [{"$group": {"_id": "$type", "count": {"$sum": 1}}}]
    return list(collection.aggregate(pipeline))