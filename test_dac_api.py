
import requests
from getpass import getpass

client = requests.Session()
base = "http://127.0.0.1:5000"

email = input("Login email: ").strip()
password = getpass("Login password: ")

response = client.post(
    f"{base}/api/login",
    json={"email": email, "password": password}
)
print("Login:", response.status_code, response.text)

if response.status_code != 200:
    raise SystemExit("Login failed")

file_id = int(input("File ID to share (e.g. 2): "))
recipient_email = input("Recipient email: ").strip()
permission_type = input("Permission (VIEW/DOWNLOAD/EDIT/SHARE): ").strip().upper()

response = client.post(
    f"{base}/api/files/{file_id}/permissions",
    json={
        "email": recipient_email,
        "permission_type": permission_type
    }
)
print("Grant:", response.status_code, response.text)

response = client.get(f"{base}/api/files/{file_id}/permissions")
print("Permissions:", response.status_code, response.text)
