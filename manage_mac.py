
import requests

client = requests.Session()
BASE = "http://127.0.0.1:5000"

email = input("Admin email: ").strip()
password = input("Admin password: ")

response = client.post(
    f"{BASE}/api/login",
    json={"email": email, "password": password}
)

if response.status_code != 200:
    print("Login failed:", response.status_code, response.text)
    raise SystemExit

print("\nLogin successful!")

response = client.get(f"{BASE}/api/mac/policies")
if response.status_code != 200:
    print("Cannot manage MAC policies:", response.status_code, response.text)
    raise SystemExit

print("\nExisting MAC policies:")
for policy in response.json()["policies"]:
    print(
        f"ID: {policy['policy_id']} | "
        f"Files department: {policy['file_department']} | "
        f"Blocked department: {policy['blocked_department']} | "
        f"Reason: {policy['reason']}"
    )

print("\nDepartments:")
print("HR = 4")
print("Engineering = 5")
print("Finance = 6")

print("\n1. Add MAC policy")
print("2. Delete MAC policy")
print("3. Exit")

choice = input("Choose an option: ").strip()

if choice == "1":
    file_department_id = int(
        input("Department that owns the files (4/5/6): ")
    )
    blocked_department_id = int(
        input("Department to block (4/5/6): ")
    )
    reason = input("Reason for restriction: ").strip()

    response = client.post(
        f"{BASE}/api/mac/policies",
        json={
            "file_department_id": file_department_id,
            "blocked_department_id": blocked_department_id,
            "reason": reason
        }
    )

    print("Result:", response.status_code, response.text)

elif choice == "2":
    policy_id = int(input("Policy ID to delete: "))

    response = client.delete(
        f"{BASE}/api/mac/policies/{policy_id}"
    )

    print("Result:", response.status_code, response.text)

elif choice == "3":
    print("Exited.")

else:
    print("Invalid option.")
