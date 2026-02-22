import asyncio
import time
import httpx

FACADE_URL = "http://127.0.0.1:8000"

async def make_requests(client_id, target_user_id, num_requests, amount, client):
    for i in range(num_requests):
        payload = {"user_Id": target_user_id, "amount": amount}
        try:
            response = await client.post(f"{FACADE_URL}/", json=payload, timeout=60.0)
            response.raise_for_status()
        except Exception as e:
            print(f"Client {client_id} failed on request {i}: {e}")

async def run_scenario(scenario_name, num_clients, requests_per_client, shared_account=False):
    print(f"\n--- Starting {scenario_name} ---")
    async with httpx.AsyncClient() as client:
        await client.post(f"{FACADE_URL}/stats/reset")

    total_requests = num_clients * requests_per_client
    
    start_time = time.time()
    
    async with httpx.AsyncClient(limits=httpx.Limits(max_connections=100)) as client:
        tasks = []
        for i in range(num_clients):
            user_id = "SharedBank" if shared_account else f"User_{i+1}"
            tasks.append(make_requests(i, user_id, requests_per_client, 1.0, client))
            
        await asyncio.gather(*tasks)
        
    end_time = time.time()
    total_time = end_time - start_time
    rps = total_requests / total_time if total_time > 0 else 0
    
    print(f"Total Time: {total_time:.2f} seconds")
    print(f"Requests Per Second (RPS): {rps:.2f}")

    async with httpx.AsyncClient() as client:
        stats_resp = await client.get(f"{FACADE_URL}/stats")
        stats = stats_resp.json()
        log_time_sec = stats["logging_service_total_time_ms"] / 1000.0
        counter_time_sec = stats["counter_service_total_time_ms"] / 1000.0
        
        print(f"Total time spent in Logging Service: {log_time_sec:.2f} s")
        print(f"Total time spent in Counter Service: {counter_time_sec:.2f} s")

        accounts_resp = await client.get(f"{FACADE_URL}/accounts")
        accounts = accounts_resp.json()
        
        if shared_account:
            print(f"Final SharedBank balance: {accounts.get('SharedBank', 0)}")
        else:
            print(f"Sample balance (User_1): {accounts.get('User_1', 0)}")
            print(f"Sample balance (User_10): {accounts.get('User_10', 0)}")

async def run_correctness_test():
    print("\n--- Starting Correctness Test ---")
    async with httpx.AsyncClient() as client:
        await client.post(f"{FACADE_URL}/", json={"user_Id": "Bob", "amount": 100})
        await client.post(f"{FACADE_URL}/", json={"user_Id": "Alice", "amount": 200})
        await client.post(f"{FACADE_URL}/", json={"user_Id": "Bob", "amount": -50})
        
        bob_resp = await client.get(f"{FACADE_URL}/user/Bob")
        alice_resp = await client.get(f"{FACADE_URL}/user/Alice")
        
        bob_data = bob_resp.json()
        alice_data = alice_resp.json()
        
        print("Bob's Context:")
        print(f"Balance: {bob_data['balance']} (Expected: 50)")
        print(f"Transactions: {len(bob_data['transactions'])} (Expected: 2)")

        print("Alice's Context:")
        print(f"Balance: {alice_data['balance']} (Expected: 200)")
        print(f"Transactions: {len(alice_data['transactions'])} (Expected: 1)")

if __name__ == "__main__":
    asyncio.run(run_correctness_test())
    asyncio.run(run_scenario("Scenario 1: 10 clients, 10k uniquely", 10, 10000, shared_account=False))
    asyncio.run(run_scenario("Scenario 2: 10 clients, 10k shared", 10, 10000, shared_account=True))
