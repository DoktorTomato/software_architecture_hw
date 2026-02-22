from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Counter Service")

class TransactionPayload(BaseModel):
    transaction_ID: str
    user_Id: str
    amount: float

balances_db = {}
processed_transactions = set()

@app.post("/")
async def process_transaction(payload: TransactionPayload):
    if payload.transaction_ID in processed_transactions:
        return {"balance": balances_db.get(payload.user_Id, 0.0)}
    
    current_balance = balances_db.get(payload.user_Id, 0.0)
    new_balance = current_balance + payload.amount
    balances_db[payload.user_Id] = new_balance
    processed_transactions.add(payload.transaction_ID)
    
    print(f"Counter Service: Processed transaction {payload.transaction_ID}. New balance for {payload.user_Id} is {new_balance}", flush=True)
    
    return {"balance": new_balance}

@app.get("/user/{user_id}")
async def get_user_balance(user_id: str):
    if user_id not in balances_db:
        return {"balance": 0.0}
    return {"balance": balances_db[user_id]}

@app.get("/")
async def get_all_balances():
    return balances_db
