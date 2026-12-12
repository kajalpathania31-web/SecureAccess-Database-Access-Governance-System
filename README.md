# SecureAccess — Database Access Governance System

**Tagline: Control. Monitor. Audit.**

## 1. Project Introduction

SecureAccess is a Python-based Database Access Governance System developed to manage, monitor and review user access to database resources.

The system provides a centralized platform where administrators can manage users, database resources, roles, access requests, approvals and temporary access.

It also helps identify potential security risks, maintain audit records, manage inactive users and simulate emergency database access.

The project is developed as an academic prototype using Python, Streamlit and MySQL.

## 2. Main Features

- Dashboard: Displays important system statistics and visual reports.
- User Management: Add, search and manage user accounts.
- Database Inventory: Register and manage database resources.
- Roles & Access Explorer: View roles, permissions and access assignments.
- Access Request: Allow users to submit database access requests.
- Approval Center: Approve or reject access requests.
- Temporary Access: Monitor, expire and revoke temporary access grants.
- Risk Center: Identify potentially risky access assignments.
- Audit Trail: Maintain records of important system activities.
- User Lifecycle: Manage inactive users and their access.
- Emergency Access: Simulate emergency access requests and revocation.

## 3. Technologies Used

| Technology | Purpose |
| Python | Backend programming |
| Streamlit | Web application interface |
| MySQL | Database management |
| MySQL Connector | Python–MySQL connectivity |
| Pandas | Data processing |
| Plotly | Charts and visualization |
| SQL | Database queries and operations |

## 4. Project Structure

```text
SecureAccess/
│
├── app.py
├── db_connection.py
├── requirements.txt
├── README.md
├── .gitignore
│
└── pages/
    ├── 01_User_Management.py
    ├── 02_Database_Inventory.py
    ├── 03_Roles_Access_Explorer.py
    ├── 04_Access_Request.py
    ├── 05_Approval_Center.py
    ├── 06_Temporary_Access.py
    ├── 07_Risk_Center.py
    ├── 08_Audit_Trail.py
    ├── 09_User_Lifecycle.py
    └── 10_Emergency_Access.py
```

## 5. Installation Instructions

### Prerequisites

- Python installed on your computer.
- MySQL Server installed and running.
- MySQL Workbench (recommended).
- Visual Studio Code (recommended).

### Step 1: Clone the repository


git clone https://github.com/kajalpathania31-web/SecureAccess-Database-Access-Governance-System.git


### Step 2: Open the project folder


cd SecureAccess-Database-Access-Governance-System


### Step 3: Install required libraries


python -m pip install -r requirements.txt


### Step 4: Configure MySQL

1. Start MySQL Server.
2. Create a database named `secureaccess_db`.
3. Create the required tables.
4. Configure your MySQL connection credentials in `db_connection.py` using secure environment variables.

**Note:** The application requires the database tables and their required initial data to be configured before running.

## 6. How to Run the Project

Open the project folder in VS Code.

Open the terminal and execute:

python -m streamlit run app.py

The application will open in your default browser.

If it does not open automatically, visit:

```text
http://localhost:8501
```

## 7. Project Objectives

- To provide centralized database access management.
- To manage users, roles and permissions.
- To maintain an access request and approval workflow.
- To monitor temporary access grants.
- To identify potentially risky access assignments.
- To maintain audit records of system activities.
- To simulate emergency access management.

## 8. Future Scope

- Implement secure user login and authentication.
- Introduce role-based administrator authorization.
- Integrate with real database permission systems.
- Add automated access expiration using background scheduling.
- Improve audit log integrity and security.
- Add email notifications for access requests and approvals.

## 9. Project Limitations

SecureAccess is an academic prototype. Access grants and governance activities are recorded in its own MySQL database. The application does not directly enforce permissions on external database systems.

## 10. Conclusion

SecureAccess provides a centralized prototype for database access governance. It demonstrates how Python, Streamlit and MySQL can be combined to manage users, database resources, access requests, approvals, temporary access and security monitoring.

The project helps demonstrate important database management and access governance concepts through a practical application.

---

**Developed as a BTech Computer Science and Engineering project.**
