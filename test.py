import requests

# Login
response = requests.post("http://127.0.0.1:8000/token", data={"username": "admin", "password": "admin"})
token = response.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}

# Create transaction
data = {
    "amount": 100.0,
    "type": "income",
    "category": "salary",
    "date": "2023-01-01T00:00:00",
    "notes": "Monthly salary"
}
response = requests.post("http://127.0.0.1:8000/transactions/", json=data, headers=headers)
print("Create transaction:", response.json())

# Get summary
response = requests.get("http://127.0.0.1:8000/summary/", headers=headers)
print("Summary:", response.json())

# Get transactions
response = requests.get("http://127.0.0.1:8000/transactions/", headers=headers)
print("Transactions:", response.json())