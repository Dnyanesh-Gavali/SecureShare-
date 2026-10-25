
import getpass
import requests

email = input("Enter email: ")
password = getpass.getpass("Enter password: ")

response = requests.post(
    "http://127.0.0.1:5000/api/login",
    json={
        "email": email,
        "password": password
    },
    timeout=10
)

print("Status code:", response.status_code)
print("Response:", response.text)
