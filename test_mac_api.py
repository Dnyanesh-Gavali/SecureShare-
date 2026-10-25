
import requests

client = requests.Session()
base = "http://127.0.0.1:5000"

email = input("Admin email: ").strip()
password = input("Admin password: ")

response = client.post(
    f"{base}/api/login",
    json={"email": email, "password": password}
)
print("Login:", response.status_code, response.json())

if response.status_code == 200:
    response = client.get(f"{base}/api/mac/policies")
    print("Existing policies:", response.status_code, response.json())

    # Example: block Finance (department 6) from HR files (department 4).
    response = client.post(
        f"{base}/api/mac/policies",
        json={
            "file_department_id": 4,
            "blocked_department_id": 6,
            "reason": "Testing dynamic MAC policy"
        }
    )
    print("Create policy:", response.status_code, response.json())

    if response.status_code == 201:
        policy_id = response.json()["policy_id"]

        response = client.delete(
            f"{base}/api/mac/policies/{policy_id}"
        )
        print("Delete policy:", response.status_code, response.json())
