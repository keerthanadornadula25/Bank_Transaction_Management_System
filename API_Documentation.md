# Bank Transaction Management System (BTMS) — API Documentation

## 1. Overview & Architecture

The Bank Transaction Management System (BTMS) uses a Flask Blueprint architecture consisting primarily of **server-rendered HTML routes (Jinja2)** alongside **8 JSON/AJAX API endpoints** used by the frontend JavaScript (`static/js/dashboard.js`, `static/js/transactions.js`, and `static/js/main.js`) for asynchronous lookups, simulated OTP generation, notification updates, and dashboard Chart.js data feeds.

- **Base URL (Local Development):** `http://127.0.0.1:5000`
- **Authentication Mechanism:** Cookie-based Flask Session (`session['user']`) protected by `@login_required` and `@role_required(...)` decorators (`services/auth_service.py`).
  > **Note:** Because authentication uses browser session cookies, unauthenticated requests to protected API endpoints are redirected (`302 Found`) to `/login` rather than returning a `401 Unauthorized` JSON error, and unauthorized roles are redirected (`302 Found`) to `/dashboard` (except `POST`/`PUT`/`DELETE` requests under `/auditor`, which return `403 Forbidden`).

---

## 2. Implemented JSON / AJAX API Endpoints

| # | Endpoint | HTTP Method | Blueprint / File | Required Role | Purpose |
|---|----------|-------------|------------------|---------------|---------|
| 1 | `/api/account/lookup/<account_number>` | `GET` | `account` (`routes/account_routes.py`) | Any authenticated user | Validate receiver account and fetch account holder details |
| 2 | `/transfer/request-otp` | `POST` | `transfer` (`routes/transfer_routes.py`) | Any authenticated user | Generate and store a 6-digit simulated OTP in session |
| 3 | `/customer/notifications/read/<int:notif_id>` | `POST` | `customer` (`routes/customer_routes.py`) | Any authenticated user | Mark an in-app notification as read |
| 4 | `/customer/api/monthly-chart` | `GET` | `customer` (`routes/customer_routes.py`) | `CUSTOMER` | Fetch monthly deposit vs. withdrawal chart data |
| 5 | `/teller/api/teller-chart` | `GET` | `teller` (`routes/teller_routes.py`) | `Teller`, `Admin` | Fetch daily counter cash turnover chart data |
| 6 | `/manager/api/manager-chart` | `GET` | `manager` (`routes/manager_routes.py`) | `Manager`, `Admin` | Fetch branch weekly activity chart data |
| 7 | `/admin/api/admin-chart` | `GET` | `admin` (`routes/admin_routes.py`) | `Admin` | Fetch system-wide entity count chart data |
| 8 | `/auditor/api/audit-chart` | `GET` | `auditor` (`routes/auditor_routes.py`) | `Auditor`, `Admin` | Fetch live completed, failed, and reversed transaction counts |

---

### 2.1 Receiver Account Lookup API

- **Endpoint:** `/api/account/lookup/<account_number>`
- **HTTP Method:** `GET`
- **Source:** `routes/account_routes.py` (`lookup_account`)
- **Authentication:** `@login_required`
- **Purpose:** Real-time AJAX lookup used on the Fund Transfer page (`static/js/transactions.js`) to validate a receiver's account number and display the holder's name, account status, and KYC state before confirming a transfer.
- **Input Parameters:**
  - **Path Parameter:**
    - `account_number` (`string`, required) — Bank account number to look up (e.g., `1001000000002045`).
  - **Query / Body Parameters:** None.
- **Example Success Response (`200 OK`):**
  ```json
  {
    "found": true,
    "account_number": "1001000000002045",
    "masked_number": "XXXX-2045",
    "customer_name": "Priya Sharma",
    "account_status": "Active",
    "kyc_status": "Verified"
  }
  ```
- **Example Error Response (`404 Not Found`):**
  ```json
  {
    "found": false,
    "message": "Account number does not exist."
  }
  ```

---

### 2.2 Simulated OTP Request API

- **Endpoint:** `/transfer/request-otp`
- **HTTP Method:** `POST`
- **Source:** `routes/transfer_routes.py` (`request_simulated_otp`)
- **Authentication:** `@login_required`
- **Purpose:** Generates a 6-digit simulated OTP (`generate_otp()`), saves it to `session['simulated_otp']`, and returns it in JSON so the Fund Transfer UI (`static/js/transactions.js`) can display a simulated SMS alert and pre-fill the OTP field.
- **Input Parameters:**
  - **Path / Query Parameters:** None.
  - **Request Body:** None required (client sends `Content-Type: application/json`).
- **Example Success Response (`200 OK`):**
  ```json
  {
    "success": true,
    "otp": "482915",
    "message": "Simulated SMS Notification: Your BTMS Verification Code is: 482915. Valid for 5 minutes. (College Project Simulation)"
  }
  ```

---

### 2.3 Mark Notification as Read API

- **Endpoint:** `/customer/notifications/read/<int:notif_id>`
- **HTTP Method:** `POST`
- **Source:** `routes/customer_routes.py` (`mark_read`, Blueprint prefix `/customer`)
- **Authentication:** `@login_required`
- **Purpose:** Marks a specific notification record as read (`is_read = TRUE`) asynchronously via `markAsRead()` in `static/js/main.js`.
- **Input Parameters:**
  - **Path Parameter:**
    - `notif_id` (`integer`, required) — Unique notification ID (e.g., `1`).
  - **Query / Body Parameters:** None.
- **Example Success Response (`200 OK`):**
  ```json
  {
    "success": true
  }
  ```

---

### 2.4 Customer Monthly Flow Chart API

- **Endpoint:** `/customer/api/monthly-chart`
- **HTTP Method:** `GET`
- **Source:** `routes/customer_routes.py` (`monthly_chart`, Blueprint prefix `/customer`)
- **Authentication:** `@login_required`, `@role_required('CUSTOMER')`
- **Purpose:** Supplies monthly deposit and withdrawal series data for the Chart.js bar chart on the Customer Dashboard (`static/js/dashboard.js`). Checks whether the logged-in customer owns at least one account.
- **Input Parameters:** None (uses `session['user']['user_id']`).
- **Example Success Response — Customer Has Accounts (`200 OK`):**
  ```json
  {
    "labels": ["Jan", "Feb", "Mar", "Apr", "May", "Jun"],
    "deposits": [10000, 15000, 5000, 20000, 12000, 15000],
    "withdrawals": [4000, 5000, 2000, 8000, 6000, 5000]
  }
  ```
- **Example Response — Customer Has No Accounts (`200 OK`):**
  ```json
  {
    "labels": [],
    "deposits": [],
    "withdrawals": []
  }
  ```

---

### 2.5 Teller Daily Cash Turnover Chart API

- **Endpoint:** `/teller/api/teller-chart`
- **HTTP Method:** `GET`
- **Source:** `routes/teller_routes.py` (`teller_chart`, Blueprint prefix `/teller`)
- **Authentication:** `@login_required`, `@role_required('Teller', 'Admin')`
- **Purpose:** Supplies daily counter deposit and withdrawal trend data for the Chart.js line chart on the Teller Dashboard (`static/js/dashboard.js`).
- **Input Parameters:** None.
- **Example Success Response (`200 OK`):**
  ```json
  {
    "labels": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"],
    "deposits": [25000, 32000, 18000, 45000, 38000, 52000],
    "withdrawals": [12000, 15000, 9000, 22000, 19000, 27000]
  }
  ```

---

### 2.6 Branch Manager Weekly Activity Chart API

- **Endpoint:** `/manager/api/manager-chart`
- **HTTP Method:** `GET`
- **Source:** `routes/manager_routes.py` (`manager_chart`, Blueprint prefix `/manager`)
- **Authentication:** `@login_required`, `@role_required('Manager', 'Admin')`
- **Purpose:** Supplies weekly deposits, withdrawals, and transfers totals for the Chart.js grouped bar chart on the Branch Manager Dashboard (`static/js/dashboard.js`).
- **Input Parameters:** None.
- **Example Success Response (`200 OK`):**
  ```json
  {
    "labels": ["Week 1", "Week 2", "Week 3", "Week 4"],
    "deposits": [85000, 120000, 95000, 140000],
    "withdrawals": [45000, 60000, 52000, 71000],
    "transfers": [30000, 80000, 65000, 110000]
  }
  ```

---

### 2.7 Administrator System Metrics Chart API

- **Endpoint:** `/admin/api/admin-chart`
- **HTTP Method:** `GET`
- **Source:** `routes/admin_routes.py` (`admin_chart`, Blueprint prefix `/admin`)
- **Authentication:** `@login_required`, `@role_required('Admin')`
- **Purpose:** Supplies database entity distribution counts for the Chart.js doughnut chart on the Administrator Dashboard (`static/js/dashboard.js`).
- **Input Parameters:** None.
- **Example Success Response (`200 OK`):**
  ```json
  {
    "categories": ["Customers", "Accounts", "Transactions", "Audit Logs", "Failed Txns"],
    "values": [5, 5, 20, 25, 4]
  }
  ```

---

### 2.8 Auditor Compliance Integrity Chart API

- **Endpoint:** `/auditor/api/audit-chart`
- **HTTP Method:** `GET`
- **Source:** `routes/auditor_routes.py` (`audit_chart`, Blueprint prefix `/auditor`)
- **Authentication:** `@login_required`, `@role_required('Auditor', 'Admin')` (Blueprint enforces read-only HTTP methods `GET`, `HEAD`, `OPTIONS` via `@auditor_bp.before_request`; non-GET methods return `403 Forbidden`).
- **Purpose:** Dynamically queries the database (or in-memory standby store) for counts of `Completed`, failed (`FAILED_TRANSACTION_LOG`), and `Reversed` transactions to render the Chart.js pie chart on the Auditor Dashboard (`static/js/dashboard.js`).
- **Input Parameters:** None.
- **Example Success Response (`200 OK`):**
  ```json
  {
    "labels": ["Completed", "Failed Attempts", "Reversals"],
    "data": [8, 3, 0]
  }
  ```
  *(Values in `data` reflect live counts from `TRANSACTION` and `FAILED_TRANSACTION_LOG`.)*

---

## 3. Non-API Routes (Standard Web Pages, Form Submissions & File Exports)

All remaining Flask routes in the project are standard web application endpoints returning rendered HTML templates (`render_template`), HTTP redirects (`redirect`), or downloadable CSV files (`text/csv`), rather than JSON APIs:

- **Public & Auth (`routes/auth_routes.py`):**
  - `GET /`, `GET /about`, `GET /services`, `GET/POST /contact`, `GET/POST /login`, `GET/POST /quick-login/<role_name>`, `GET/POST /register`, `GET /logout`, `GET /dashboard`
- **Customer Views (`routes/customer_routes.py`):**
  - `GET /customer/dashboard`, `GET /customer/accounts`, `GET /customer/profile`
- **Account Views (`routes/account_routes.py`):**
  - `GET /balance`
- **Transactions & Statements (`routes/transaction_routes.py`):**
  - `GET/POST /deposit`, `GET/POST /withdrawal`, `GET /transactions`, `GET /statements`, `GET /export/statement` *(CSV download)*
- **Fund Transfers (`routes/transfer_routes.py`):**
  - `GET/POST /transfer`
- **Teller Actions (`routes/teller_routes.py`):**
  - `GET /teller/dashboard`, `POST /teller/verify-kyc/<int:customer_id>`, `GET/POST /teller/search`
- **Manager Actions (`routes/manager_routes.py`):**
  - `GET /manager/dashboard`, `POST /manager/review-transfer/<int:transfer_id>`
- **Admin Actions (`routes/admin_routes.py`):**
  - `GET /admin/dashboard`, `POST /admin/accounts/create`, `POST /admin/accounts/status/<int:account_id>`, `POST /admin/employees/create`, `POST /admin/limits/update`
- **Auditor Views & Exports (`routes/auditor_routes.py`):**
  - `GET /auditor/dashboard`, `GET /auditor/export/compliance` *(CSV download)*
