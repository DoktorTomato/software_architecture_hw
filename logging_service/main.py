from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Logging Service")

class TransactionPayload(BaseModel):
    transaction_ID: str
    user_Id: str
    amount: float

transactions_db = {}

@app.post("/")
async def log_message(payload: TransactionPayload):
    if payload.transaction_ID not in transactions_db:
        transactions_db[payload.transaction_ID] = payload.dict()
        print(f"Logging Service: Stored transaction {payload.transaction_ID} for user {payload.user_Id} with amount {payload.amount}", flush=True)
    return {"status": "success"}

@app.get("/")
async def get_messages():
    return list(transactions_db.values())

@app.get("/user/{user_id}")
async def get_user_transactions(user_id: str):
    return [t for t in transactions_db.values() if t["user_Id"] == user_id]
