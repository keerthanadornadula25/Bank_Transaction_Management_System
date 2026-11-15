# Bank Transaction Management System (BTMS)
**Software Engineering Laboratory Project**  
*Technology Stack: Python Flask, MySQL, Bootstrap 5, Vanilla JavaScript, Chart.js*

---

## 1. Project Introduction & Overview

The **Bank Transaction Management System (BTMS)** is an enterprise-grade, responsive, full-stack digital banking web application designed for a college Software Engineering examination and viva presentation.

BTMS replaces slow, error-prone manual ledger entries and spreadsheet accounting with an **ACID-compliant relational database platform**. The system enforces **Role-Based Access Control (RBAC)** across five distinct stakeholder roles, processes financial calculations using high-precision decimal arithmetic (`Decimal(15,2)`), acquires pessimistic row-level locks (`SELECT ... FOR UPDATE`) in deterministic order to prevent race conditions and deadlocks, and immutably records all activities in an audit trail.

---

## 2. Technology Stack

- **Frontend:** HTML5, CSS3, Vanilla JavaScript (Modern ES6)
- **UI Framework:** Bootstrap 5 (via CDN) & Bootstrap Icons (via CDN)
- **Visualizations:** Chart.js (via CDN)
- **Backend:** Python Flask (Layered Architecture: Client &rarr; Controller/Routes &rarr; Services &rarr; Data Layer)
- **Database:** MySQL 8.0+ with InnoDB storage engine (`mysql-connector-python`)
- **Security & Authentication:** Werkzeug password hashing, Flask session management, simulated multi-factor OTP verification
- **Testing:** Python `unittest` test suite covering 17 end-to-end test cases (TC01 - TC17)
- **Development Environment:** Windows 11 & Visual Studio Code

> **Design Principle:** Zero float arithmetic for money. All monetary amounts use Python `Decimal` and MySQL `DECIMAL(15,2)` to prevent floating-point rounding errors.

---

## 3. Five User Roles & Demo Credentials

BTMS includes a **Quick Demo Login** section on the login page (`/login`) enabling single-click instant authentication into any role without manual credential typing during your examination.

| Role | Name | Username | Password | Purpose / Core Permissions |
| :--- | :--- | :--- | :--- | :--- |
| **1. Customer** | Rajesh Kumar | `rajesh_kumar` | `Customer@123` | Self-service banking: deposits, withdrawals, fund transfers, balance audit, mini-statement. |
| **2. Bank Teller** | Suresh Joshi | `teller_suresh` | `Teller@123` | Counter operations: search customer, verify pending KYC, process counter deposits/withdrawals, daily teller logs. |
| **3. Branch Manager** | Priya Nambiar | `manager_priya` | `Manager@123` | Branch supervision: review & approve high-value transfers (> ₹50,000), branch reports, transaction monitoring. |
| **4. Administrator** | Vikram Malhotra | `admin_vikram` | `Admin@123` | Root institutional administration: create accounts, freeze/activate/close accounts, manage employees, configure daily limits. |
| **5. Auditor** | Anita Desai | `auditor_anita` | `Auditor@123` | **Strictly read-only:** inspect transactions, audit trails, failed attempt logs, export compliance CSV report. |

*Additional Seeded Test Accounts:*
- `sneha_reddy` / `Customer@123` (Customer with **Pending KYC** to demonstrate financial transaction restrictions)
- `vikram_singh` / `Customer@123` (Customer with **Frozen Account** to demonstrate frozen account restrictions)

---

## 4. Nine Core Functional Modules

1. **Customer Registration & KYC Lifecycle:** Self-registration assigns customer ID and initializes KYC to `Pending`. Financial transactions remain locked until an authorized staff member (Teller/Manager/Admin) verifies the customer's KYC.
2. **Account Management:** Supports Savings and Current accounts with unique 16-digit account numbers (e.g., `1001000000001042`), opening balances, and lifecycle states (`Active`, `Frozen`, `Closed`).
3. **Deposit Management:** Counter and digital cash deposits validated against KYC and account status. Generates unique reference code (`REF-DEP-...`) and printable receipt.
4. **Withdrawal Management:** Atomic withdrawal ensuring sufficient funds, KYC verification, and minimum balance rules.
5. **Fund Transfer Engine:** Live beneficiary validation via AJAX, confirmation safeguard, educational simulated OTP generation, deterministic row-level locking (`ORDER BY account_id FOR UPDATE`), and automatic escalation of high-value transfers (> ₹50,000) to Branch Manager approval queue.
6. **Balance Enquiry & Verification Formula:** Rigorous mathematical audit confirming:
   $$\text{Closing Balance} = \text{Opening Balance} + \text{Deposits} - \text{Withdrawals} - \text{Transfers Out} + \text{Transfers In}$$
   Confirms mathematical formula matches the stored MySQL database balance.
7. **Transaction History & Statements:** Chronological ledger with multi-parameter filtering (date range, transaction type, status, keyword search), pagination, CSV statement export, and printable receipt modals.
8. **Security, Audit & Notifications:** Werkzeug password hashing, session expiration, brute-force lockout after 5 consecutive failures, real-time in-app alerts, and immutable logging in `AUDIT_LOG` and `FAILED_TRANSACTION_LOG`.
9. **Admin & Auditor Portals:** Policy configuration (daily transfer limits, fee rules), employee onboarding, account freezing, and read-only compliance inspection.

---

## 5. Installation & Setup on Windows 11 (VS Code)

### Prerequisites
- Python 3.10+ (Python 3.14 recommended)
- MySQL Server 8.0+ or XAMPP (Apache + MySQL)
- Visual Studio Code

### Step 1: Open the Project in VS Code
1. Open Visual Studio Code.
2. Select **File &rarr; Open Folder...** and choose `c:\Users\Keerthana\OneDrive\Desktop\SE_Project`.
3. Open the integrated terminal (`Ctrl + \`` or **Terminal &rarr; New Terminal**).

### Step 2: Install Dependencies
Run the following command in PowerShell:
```powershell
pip install -r requirements.txt
```
*(Packages installed: `Flask`, `mysql-connector-python`, `Werkzeug`, `python-dotenv`)*

### Step 3: Configure Database Settings
A `.env` file is included in the project root:
```ini
SECRET_KEY=btms_secure_secret_key_college_project_2026
FLASK_ENV=development
DEBUG=True
PORT=5000

# MySQL Configuration
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=
MYSQL_DB=bank_transaction_management

# Banking Limits
SAVINGS_DAILY_TRANSFER_LIMIT=100000.00
CURRENT_DAILY_TRANSFER_LIMIT=500000.00
HIGH_VALUE_THRESHOLD=50000.00
```
*If your MySQL root user has a password, update `MYSQL_PASSWORD` in `.env`.*

### Step 4: Initialize and Seed MySQL Database
Make sure your MySQL Server or XAMPP MySQL service is running, then execute:
```powershell
python seed.py
```
This script will:
- Create the database `bank_transaction_management` if it does not exist.
- Execute `schema.sql` to create all 12 InnoDB tables with proper indexes and constraints.
- Seed branches, employees, customers, accounts, transaction history, pending approvals, and audit logs.

> **Zero-Friction Standby Mode:** If MySQL is not running when you start the app, BTMS automatically activates its built-in in-memory fallback engine so the website and demonstration never crash or fail during a viva!

### Step 5: Start the BTMS Web Server
```powershell
python app.py
```
Open your browser and navigate to:
```
http://127.0.0.1:5000
```

---

## 6. Live Examination Demonstration Script

Follow this step-by-step walkthrough to present the project to your examiner:

### Phase 1: Landing Page & Public Navigation
1. Open `http://127.0.0.1:5000`.
2. Showcase the **Hero Section**: "Smart Banking. Secure Transactions. Better Experience."
3. Scroll through **About Project**, **Core Banking Services**, **Security Features**, and the **Demonstration Contact Form**.
4. Click **Login** in the top navbar.

### Phase 2: Quick Demo Role Login
1. On the login page (`/login`), highlight the **QUICK DEMO LOGIN – SELECT YOUR ROLE** section.
2. Explain that each button authenticates against the actual MySQL database with hashed passwords.
3. Click **1. Customer** (`rajesh_kumar`).

### Phase 3: Customer Self-Service & Balance Audit
1. View the **Customer Dashboard**: current balance (₹50,000.00), masked account (`XXXX-1042`), monthly cash flow chart, recent transactions, and notification alerts.
2. Click **Balance Enquiry** in the sidebar. Show the examiner the exact balance verification formula:
   $$\text{₹50,000 (Opening)} + \text{₹15,000 (Deposits)} - \text{₹5,000 (Withdrawal)} - \text{₹10,000 (Transfer Out)} = \text{₹50,000 (Closing)}$$
   Point out that the mathematical formula matches the database balance with 100% precision.
3. Click **Fund Transfer**:
   - Receiver: Enter `1001000000002045` (Priya Sharma). Notice the beneficiary's name appears dynamically via real-time AJAX lookup!
   - Amount: Enter `2000.00`.
   - Click **Generate Simulated OTP**. Show the examiner the simulated SMS verification alert.
   - Click **Authorize & Execute Transfer**. Showcase the instant confirmation voucher and print modal.
4. Test High-Value Transfer Escalation:
   - Enter Amount: `60000.00` (exceeds ₹50,000 threshold).
   - Enter OTP and submit.
   - Notice the status: **Pending Manager Approval**! Neither account balance has been debited yet.
5. Logout.

### Phase 4: Branch Manager Authorization
1. On the login page, click **3. Branch Manager** (`manager_priya`).
2. Show the **Pending Approvals Queue**. The ₹60,000 transfer from the customer is waiting for managerial review.
3. Click **Approve**. Explain to the examiner that upon approval, the system acquires row locks on both accounts in deterministic order (`ORDER BY account_id FOR UPDATE`) and executes the debit and credit atomically.
4. Show the branch activity chart.
5. Logout.

### Phase 5: Bank Teller Counter Operations
1. Click **2. Bank Teller** (`teller_suresh`).
2. Show **Pending KYC Queue**. Find `Sneha Reddy` whose KYC is Pending.
3. Click **Verify KYC**. Show the instant verification confirmation.
4. Click **Search Customers**: search for "Rajesh" or "1042" to view customer profile, balance, and KYC status.
5. Logout.

### Phase 6: System Administrator Oversight
1. Click **4. Administrator** (`admin_vikram`).
2. Showcase the 6 institution metric cards, daily limit policy configuration table, and employee directory.
3. Under **Bank Accounts Directory**, show the ability to **Freeze** or **Activate** accounts.
4. Open the **System Audit Trail Logs** displaying immutable records of logins, deposits, withdrawals, and approvals.
5. Logout.

### Phase 7: Compliance Auditor (Read-Only Enforcement)
1. Click **5. Auditor** (`auditor_anita`).
2. Highlight the **Strictly Read-Only** banner. Explain that the backend HTTP layer enforces read-only access (POST/PUT/DELETE requests return `403 Forbidden`).
3. View the **Transaction Integrity Pie Chart** (Completed vs Failed Attempts).
4. Click **Export Compliance CSV** to download the official audit report for regulatory inspection.

---

## 7. Running the Automated Test Suite

BTMS includes automated test cases validating all 17 core requirements:
- **TC01:** Valid login
- **TC02:** Invalid password rejection & attempt tracking
- **TC03:** Customer registration with Pending KYC
- **TC04:** Cash deposit of ₹5,000
- **TC05:** Cash withdrawal within balance
- **TC06:** Withdrawal exceeding balance rejection
- **TC07:** Atomic fund transfer between accounts
- **TC08:** Failed transfer rollback
- **TC09:** Statement balance formula verification
- **TC10:** Unauthorized admin access block
- **TC11:** Pending KYC transaction restriction
- **TC12:** Frozen account transaction restriction
- **TC13:** Idempotency via unique reference numbers
- **TC14:** Branch Manager high-value transfer approval workflow
- **TC15:** Auditor read-only HTTP 403 restriction
- **TC16:** Invalid account number rejection
- **TC17:** Daily transfer limit enforcement

To execute all tests, run:
```powershell
python -m unittest discover tests
```
*Expected Output:*
```
Ran 17 tests in ...s

OK
```

---

## 8. Project Directory Structure

```
SE_Project/
│
├── app.py                     # Main Flask Application Entry Point
├── config.py                  # Application Configuration & Business Rules
├── requirements.txt           # Python Dependencies
├── schema.sql                 # MySQL Database Schema (12 Tables, InnoDB)
├── seed.py                    # Database Initialization & Seeding Script
├── README.md                  # Comprehensive Documentation & Viva Guide
├── .env                       # Environment Variables Configuration
├── .env.example               # Example Configuration Template
├── .gitignore                 # Git Ignore File
│
├── database/
│   └── db.py                  # MySQL Connection Pool & ACID Transaction Manager
│
├── routes/
│   ├── auth_routes.py         # Login, Quick Demo Login, Register, Public Pages
│   ├── customer_routes.py     # Customer Dashboard, Profile, Accounts
│   ├── account_routes.py      # Balance Enquiry, AJAX Account Lookup
│   ├── transaction_routes.py  # Deposit, Withdrawal, Transaction History, CSV Export
│   ├── transfer_routes.py     # Fund Transfer, Simulated OTP Verification
│   ├── teller_routes.py       # Teller Counter Ops, KYC Verification, Search
│   ├── manager_routes.py      # Branch Supervision, High-Value Transfer Approvals
│   ├── admin_routes.py        # System Administration, Limits Policy, Employees
│   └── auditor_routes.py      # Strictly Read-Only Compliance & Export
│
├── services/
│   ├── auth_service.py        # Werkzeug Hashing, Session, RBAC Decorators
│   ├── account_service.py     # 16-Digit Account Gen, Balance Formula Check
│   ├── transaction_service.py # ACID Deposits/Withdrawals, Failed Transaction Logs
│   ├── transfer_service.py    # Atomic Row-Locked Transfers, Manager Approvals
│   └── notification_service.py# Customer & Staff Alerts
│
├── templates/
│   ├── base.html              # Base Layout with CDNs (Bootstrap 5, Icons, Chart.js)
│   ├── index.html             # Landing Page (Hero, About, Services, Contact)
│   ├── about.html             # Academic Project Architecture & Design Details
│   ├── services.html          # Core Banking Capabilities
│   ├── contact.html           # Project Demonstration Feedback Form
│   ├── login.html             # Login with 5 Quick Demo Role Buttons
│   ├── register.html          # Customer Registration Form (Pending KYC)
│   ├── customer_dashboard.html# Customer Portal with Cash Flow Chart
│   ├── teller_dashboard.html  # Teller Portal with Counter Turnover Chart
│   ├── manager_dashboard.html # Manager Portal with High-Value Approval Queue
│   ├── admin_dashboard.html   # Admin Portal with Policy Limits & Entity Stats
│   ├── auditor_dashboard.html # Read-Only Compliance Portal with Audit Chart
│   ├── deposit.html           # Cash Deposit Form with Voucher Popup
│   ├── withdrawal.html        # Cash Withdrawal Form with Voucher Popup
│   ├── transfer.html          # Fund Transfer with Simulated OTP Modal
│   ├── balance.html           # Balance Enquiry with Formula Audit Table
│   ├── transactions.html      # Filterable History & Receipts
│   ├── statements.html        # Official Printable Account Statement
│   ├── profile.html           # Customer Profile & Linked Accounts
│   └── error.html             # Standard HTTP Error Handler (403, 404, 500)
│
├── static/
│   ├── css/
│   │   └── style.css          # Professional Banking Design System Palette
│   └── js/
│       ├── main.js            # Tooltips, Auto-Dismiss Alerts, Print Handler
│       ├── dashboard.js       # Chart.js Visualizations for all 5 Roles
│       └── transactions.js    # Beneficiary Lookup & Simulated OTP Handler
│
└── tests/
    ├── test_auth.py           # Unit Tests: Login, Register, RBAC, Auditor Read-Only
    ├── test_transactions.py   # Unit Tests: Deposits, Withdrawals, Balances, KYC Locks
    └── test_transfers.py      # Unit Tests: Transfers, Rollbacks, Manager Approvals, Limits
```

---

## 9. Academic Project Disclaimer

This application is developed strictly as an educational software engineering project for demonstration and academic evaluation. All money values and simulated OTP messages are educational and do not connect to live banking networks or payment gateways.
