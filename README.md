# SecureShare — Multi-Level Corporate File Sharing Portal

**A Role-Aware, Multi-Level File Sharing System with Discretionary and Mandatory Access Control.**

SecureShare is a web-based corporate file-sharing portal designed to manage sensitive organizational documents through structured access-control policies. It combines **Discretionary Access Control (DAC)** and **Mandatory Access Control (MAC)** to ensure that file access is governed by both user permissions and organizational security policies.

The system provides user authentication, department-based restrictions, clearance-level verification, file permissions, and security audit logging.

---

##  Key Features

### 1. Dual-Layer Access Control

- **Discretionary Access Control (DAC):** File owners can grant specific permissions to other users.
- **Mandatory Access Control (MAC):** Enforces organization-defined security policies that users cannot override.
- MAC checks are performed before DAC checks.

### 2. Clearance-Based Security
- Users are assigned security clearance levels (1–3).
- Files have classification levels (1–3).
- Users cannot access files classified above their clearance level.

### 3. Department-Level Restrictions
- Organize employees into corporate departments.
- Define mandatory policies between departments.
- Restrict access to files based on department-level security rules.

### 4. Granular File Permissions

The system supports four permission types:

| Permission | Description |
|---|---|
| VIEW | View file |
| DOWNLOAD | Download file |
| EDIT | Edit file |
| SHARE | Share file |

- Permissions can have expiration dates.
- File owners retain access to their own files.

### 5. User Authentication
- Login and registration interfaces.
- Password hash verification.
- Session-based authentication.
- Active/inactive account status management.

### 6. Security Audit Logging
- Record file-related actions.
- Track successful, denied, and failed operations.
- Maintain information about users and associated files.

### 7. File Version Management
- Maintain file version history.
- Track version numbers, storage paths, checksums, and upload information.

---

##  Technology Stack

| Category | Technologies |
|---|---|
| Backend | Python, Flask |
| Frontend | HTML, CSS, JavaScript |
| Database | MySQL |
| Database Connector | MySQL Connector/Python |
| Security | Werkzeug Password Hashing, Python Cryptography |
| Configuration | Python Dotenv |
| Testing | Python |

---

## System Architecture

```text
             ┌──────────────────────┐
             │      User / Admin    │
             └──────────┬───────────┘
                        │
                        ▼
             ┌──────────────────────┐
             │    Flask Web App     │
             │   Authentication     │
             └──────────┬───────────┘
                        │
                        ▼
             ┌──────────────────────┐
             │   Access Control     │
             │                      │
             │  1. MAC Verification │
             │  2. DAC Verification │
             └──────────┬───────────┘
                        │
                        ▼
             ┌──────────────────────┐
             │    MySQL Database    │
             │                      │
             │ Users & Departments  │
             │ File Permissions     │
             │ Security Policies    │
             │ Audit Logs           │
             └──────────────────────┘
```

**Access Decision Flow:**

1. Verify that the user exists and is active.
2. Check whether the user's clearance level meets the file's classification.
3. Verify mandatory department restrictions.
4. Check file ownership or the required DAC permission.
5. Grant or deny access and record relevant security events.

---

##  Project Structure

```text
SecureShare/
│
├── security/
│
├── static/
│   ├── css/
│   ├── js/
│   └── assets/
│
├── templates/
│   ├── login.html
│   ├── register.html
│   └── index.html
│
├── app.py
├── db.py
├── security.py
├── manage_mac.py
│
├── tables.sql
├── seed.sql
├── requirements.txt
│
├── test_dac_api.py
├── test_login.py
├── test_mac_api.py
├── test_security.py
│
└── README.md
```

---

## Installation & Setup

### Prerequisites

Make sure you have installed:

- Python 3.10+
- MySQL Server
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/Dnyanesh-Gavali/SecureShare-.git

cd SecureShare-
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate it:

**Windows:**
```bash
venv\Scripts\activate
```

**Linux / macOS:**
```bash
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure MySQL Database

Open MySQL and create the database:

```sql
CREATE DATABASE corporate_file_portal;
```

Import the database schema:

```bash
mysql -u root -p corporate_file_portal < tables.sql
```

### 5. Configure Environment Variables

Create a `.env` file in the project root:

```env
FLASK_SECRET_KEY=your_secure_random_secret

DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=corporate_file_portal
```

Replace the example values with your actual configuration.


### 6. Run the Application

```bash
python app.py
```

Open your browser and visit:

```text
http://127.0.0.1:5000/login
```

---

## Testing

The repository includes dedicated test files for:

- Login functionality
- DAC API
- MAC API
- Security and access-control logic

Run the relevant test scripts using Python.

---

## Security Design

SecureShare follows a layered authorization approach:

- Authentication before protected operations.
- Mandatory access checks before discretionary permissions.
- Clearance-level and department-policy enforcement.
- Expiring user permissions.
- Fail-closed behavior when access-control database checks fail.
- Security audit trails for accountability.

---



⭐ If you find this project interesting, consider giving the repository a star!

**Repository:** [SecureShare on GitHub](https://github.com/Dnyanesh-Gavali/SecureShare-)
