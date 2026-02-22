# Microservices Architecture Homework

This project implements three interacting microservices over HTTP REST using FastAPI to form a transactional financial system.

## Services
- **Facade Service** (Port 8000): Provides the main API for the client.
  - `POST /`: Accepts a transaction `{user_Id, amount}`, generates a `transaction_ID`, sends it to Logging and Counter Services concurrently, and returns the updated balance.
  - `GET /user/{user_Id}`: Fetches balance from Counter Service and transaction history from Logging Service.
  - `GET /accounts`: Fetches all client balances from Counter Service.
  - `GET /stats`: Returns accumulated request metrics logic processing durations.
  - `POST /stats/reset`: Resets latency timing metrics measurements.
- **Logging Service** (Port 8001): Stores transactions (with deduplication mapping via `transaction_ID`) and prints them to console.
- **Counter Service** (Port 8002): Manages account balances based on `user_Id` and prevents balance duplications from network retries.

## How to Run
Ensure you have Docker and Docker Compose installed.

1. **Start the services**:
   Run the following command at the root of the project to build the images and start the containers together:
   ```powershell
   docker-compose up --build
   ```
   (Alternatively, add the `-d` flag to run in detached mode).

## Testing (Using curl or Postman)
### POST a transaction (Deposit)
```powershell
curl -X POST http://127.0.0.1:8000/ -H "Content-Type: application/json" -d '{"user_Id": "ClientA", "amount": 100.50}'
```

### POST a transaction (Withdrawal)
```powershell
curl -X POST http://127.0.0.1:8000/ -H "Content-Type: application/json" -d '{"user_Id": "ClientA", "amount": -20.0}'
```

### GET user context (Balance and Transactions)
```powershell
curl http://127.0.0.1:8000/user/ClientA
```

### GET all accounts (Balances)
```powershell
curl http://127.0.0.1:8000/accounts
```

### GET performance metrics
```powershell
curl http://127.0.0.1:8000/stats
```