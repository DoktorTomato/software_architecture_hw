import uuid
import asyncio
import time
import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import httpx

app = FastAPI(title="Facade Service")

LOGGING_SVC_URL = os.getenv("LOGGING_SVC_URL", "http://127.0.0.1:8001")
COUNTER_SVC_URL = os.getenv("COUNTER_SVC_URL", "http://127.0.0.1:8002")

http_client = None

@app.on_event("startup")
async def startup():
    global http_client
    http_client = httpx.AsyncClient(limits=httpx.Limits(max_connections=200, max_keepalive_connections=50))

@app.on_event("shutdown")
async def shutdown():
    global http_client
    await http_client.aclose()

class TransactionRequest(BaseModel):
    user_Id: str
    amount: float

metrics = {
    "logging_service_total_time_ms": 0.0,
    "counter_service_total_time_ms": 0.0
}

async def send_to_logging_service(payload: dict, max_retries: int = 5):
    delay = 1
    start_time = time.time()
    for attempt in range(max_retries):
        try:
            response = await http_client.post(f"{LOGGING_SVC_URL}/", json=payload, timeout=15.0)
            response.raise_for_status()
            end_time = time.time()
            metrics["logging_service_total_time_ms"] += (end_time - start_time) * 1000
            return response
        except (httpx.RequestError, httpx.HTTPStatusError) as e:
            if attempt < max_retries - 1:
                await asyncio.sleep(delay)
                delay *= 2
            else:
                raise Exception("Max retries exceeded while connecting to logging-service.")

async def send_to_counter_service(payload: dict, max_retries: int = 5):
    delay = 1
    start_time = time.time()
    for attempt in range(max_retries):
        try:
            response = await http_client.post(f"{COUNTER_SVC_URL}/", json=payload, timeout=15.0)
            response.raise_for_status()
            end_time = time.time()
            metrics["counter_service_total_time_ms"] += (end_time - start_time) * 1000
            return response
        except (httpx.RequestError, httpx.HTTPStatusError) as e:
            if attempt < max_retries - 1:
                await asyncio.sleep(delay)
                delay *= 2
            else:
                raise Exception("Max retries exceeded while connecting to counter-service.")

@app.post("/")
async def create_transaction(req: TransactionRequest):
    transaction_ID = str(uuid.uuid4())
    payload = {
        "transaction_ID": transaction_ID,
        "user_Id": req.user_Id,
        "amount": req.amount
    }
    
    try:
        log_task = send_to_logging_service(payload)
        counter_task = send_to_counter_service(payload)
        log_resp, counter_resp = await asyncio.gather(log_task, counter_task)
        
        balance_data = counter_resp.json()
        return {"transaction_ID": transaction_ID, "balance": balance_data.get("balance")}
    except Exception as e:
        raise HTTPException(status_code=503, detail=str(e))

@app.get("/user/{user_Id}")
async def get_user_data(user_Id: str):
    try:
        start_log = time.time()
        log_task = http_client.get(f"{LOGGING_SVC_URL}/user/{user_Id}", timeout=10.0)
        
        start_count = time.time()
        counter_task = http_client.get(f"{COUNTER_SVC_URL}/user/{user_Id}", timeout=10.0)
        
        log_resp, counter_resp = await asyncio.gather(log_task, counter_task, return_exceptions=True)
        
        if isinstance(log_resp, Exception) or isinstance(counter_resp, Exception):
            raise HTTPException(status_code=500, detail="Error fetching from backend services")
        
        log_resp.raise_for_status()
        counter_resp.raise_for_status()
        
        end_time = time.time()
        metrics["logging_service_total_time_ms"] += (end_time - start_log) * 1000
        metrics["counter_service_total_time_ms"] += (end_time - start_count) * 1000
        
        log_data = log_resp.json()
        counter_data = counter_resp.json()
            
        return {
            "balance": counter_data.get("balance", 0.0),
            "transactions": log_data
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/accounts")
async def get_all_accounts():
    try:
        start_count = time.time()
        response = await http_client.get(f"{COUNTER_SVC_URL}/", timeout=10.0)
        response.raise_for_status()
        end_time = time.time()
        
        metrics["counter_service_total_time_ms"] += (end_time - start_count) * 1000
        
        return response.json()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/stats")
def get_metrics():
    return metrics

@app.post("/stats/reset")
def reset_metrics():
    metrics["logging_service_total_time_ms"] = 0.0
    metrics["counter_service_total_time_ms"] = 0.0
    return {"status": "success"}
