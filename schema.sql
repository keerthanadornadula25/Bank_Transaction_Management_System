-- ============================================================================
-- BANK TRANSACTION MANAGEMENT SYSTEM (BTMS)
-- Database: bank_transaction_management
-- Architecture: Relational / ACID Compliant (InnoDB)
-- ============================================================================

CREATE DATABASE IF NOT EXISTS bank_transaction_management
CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE bank_transaction_management;

-- ----------------------------------------------------------------------------
-- 1. BRANCH TABLE
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS BRANCH (
    branch_id INT AUTO_INCREMENT PRIMARY KEY,
    branch_name VARCHAR(100) NOT NULL,
    ifsc_code VARCHAR(11) NOT NULL UNIQUE,
    address VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_branch_ifsc (ifsc_code)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 2. CUSTOMER TABLE
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS CUSTOMER (
    customer_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    date_of_birth DATE NOT NULL,
    phone VARCHAR(20) NOT NULL UNIQUE,
    email VARCHAR(100) NOT NULL UNIQUE,
    address VARCHAR(255) NOT NULL,
    kyc_status ENUM('Pending', 'Verified', 'Rejected') NOT NULL DEFAULT 'Pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_customer_phone (phone),
    INDEX idx_customer_email (email),
    INDEX idx_customer_kyc (kyc_status)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 3. EMPLOYEE TABLE
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS EMPLOYEE (
    employee_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    role ENUM('Teller', 'Manager', 'Admin', 'Auditor') NOT NULL,
    branch_id INT NOT NULL,
    phone VARCHAR(20) NOT NULL UNIQUE,
    email VARCHAR(100) NOT NULL UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (branch_id) REFERENCES BRANCH(branch_id) ON DELETE RESTRICT,
    INDEX idx_employee_role (role)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 4. LOGIN TABLE
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS LOGIN (
    login_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    user_type ENUM('CUSTOMER', 'EMPLOYEE') NOT NULL,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL,
    last_login TIMESTAMP NULL DEFAULT NULL,
    failed_attempts INT NOT NULL DEFAULT 0,
    account_status ENUM('Active', 'Locked') NOT NULL DEFAULT 'Active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_login_username (username),
    INDEX idx_login_role (role)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 5. ACCOUNT TABLE
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS ACCOUNT (
    account_id INT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT NOT NULL,
    branch_id INT NOT NULL,
    account_number VARCHAR(16) NOT NULL UNIQUE,
    account_type ENUM('Savings', 'Current') NOT NULL,
    balance DECIMAL(15,2) NOT NULL DEFAULT 0.00,
    opening_balance DECIMAL(15,2) NOT NULL DEFAULT 0.00,
    account_status ENUM('Active', 'Frozen', 'Closed') NOT NULL DEFAULT 'Active',
    date_opened DATE NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES CUSTOMER(customer_id) ON DELETE RESTRICT,
    FOREIGN KEY (branch_id) REFERENCES BRANCH(branch_id) ON DELETE RESTRICT,
    INDEX idx_account_number (account_number),
    INDEX idx_account_customer (customer_id),
    INDEX idx_account_status (account_status),
    CONSTRAINT chk_account_balance CHECK (balance >= 0.00)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 6. TRANSACTION TABLE
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS TRANSACTION (
    transaction_id VARCHAR(36) PRIMARY KEY,
    account_id INT NOT NULL,
    transaction_type ENUM('Deposit', 'Withdrawal', 'Transfer') NOT NULL,
    amount DECIMAL(15,2) NOT NULL,
    balance_after DECIMAL(15,2) NOT NULL,
    transaction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    description VARCHAR(200) NOT NULL,
    status ENUM('Pending', 'Completed', 'Failed', 'Reversed') NOT NULL DEFAULT 'Completed',
    reference_no VARCHAR(40) NOT NULL UNIQUE,
    FOREIGN KEY (account_id) REFERENCES ACCOUNT(account_id) ON DELETE RESTRICT,
    INDEX idx_txn_account (account_id),
    INDEX idx_txn_date (transaction_date),
    INDEX idx_txn_type (transaction_type),
    INDEX idx_txn_status (status),
    INDEX idx_txn_ref (reference_no)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 7. FUND_TRANSFER TABLE
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS FUND_TRANSFER (
    transfer_id INT AUTO_INCREMENT PRIMARY KEY,
    sender_account_id INT NOT NULL,
    receiver_account_id INT NOT NULL,
    amount DECIMAL(15,2) NOT NULL,
    transfer_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status ENUM('Pending', 'Completed', 'Failed', 'Rejected') NOT NULL DEFAULT 'Completed',
    requires_approval BOOLEAN NOT NULL DEFAULT FALSE,
    approved_by INT NULL,
    approval_remarks VARCHAR(255) NULL,
    reference_no VARCHAR(40) NOT NULL UNIQUE,
    FOREIGN KEY (sender_account_id) REFERENCES ACCOUNT(account_id) ON DELETE RESTRICT,
    FOREIGN KEY (receiver_account_id) REFERENCES ACCOUNT(account_id) ON DELETE RESTRICT,
    FOREIGN KEY (approved_by) REFERENCES EMPLOYEE(employee_id) ON DELETE SET NULL,
    INDEX idx_transfer_sender (sender_account_id),
    INDEX idx_transfer_receiver (receiver_account_id),
    INDEX idx_transfer_status (status),
    INDEX idx_transfer_ref (reference_no)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 8. AUDIT_LOG TABLE
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS AUDIT_LOG (
    log_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NULL,
    username VARCHAR(50) NOT NULL,
    action VARCHAR(50) NOT NULL,
    activity_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    reference_id VARCHAR(40) NULL,
    remarks VARCHAR(255) NULL,
    ip_address VARCHAR(45) NULL,
    INDEX idx_audit_user (username),
    INDEX idx_audit_action (action),
    INDEX idx_audit_date (activity_date)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 9. FAILED_TRANSACTION_LOG TABLE
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS FAILED_TRANSACTION_LOG (
    log_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    account_id INT NULL,
    amount DECIMAL(15,2) NOT NULL,
    transaction_type VARCHAR(20) NOT NULL,
    reason VARCHAR(150) NOT NULL,
    attempted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_failed_account (account_id),
    INDEX idx_failed_date (attempted_at)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 10. DAILY_LIMITS TABLE
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS DAILY_LIMITS (
    limit_id INT AUTO_INCREMENT PRIMARY KEY,
    account_type VARCHAR(20) NOT NULL UNIQUE,
    max_daily_transfer DECIMAL(15,2) NOT NULL,
    max_single_transfer DECIMAL(15,2) NOT NULL,
    high_value_threshold DECIMAL(15,2) NOT NULL
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 11. FEE_RULES TABLE
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS FEE_RULES (
    rule_id INT AUTO_INCREMENT PRIMARY KEY,
    rule_name VARCHAR(100) NOT NULL,
    transaction_type VARCHAR(20) NOT NULL,
    fee_amount DECIMAL(15,2) NOT NULL DEFAULT 0.00,
    min_balance_required DECIMAL(15,2) NOT NULL DEFAULT 1000.00,
    status ENUM('Active', 'Inactive') NOT NULL DEFAULT 'Active'
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 12. NOTIFICATION TABLE
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS NOTIFICATION (
    notification_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    user_type ENUM('CUSTOMER', 'EMPLOYEE') NOT NULL,
    title VARCHAR(100) NOT NULL,
    message TEXT NOT NULL,
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_notif_user (user_id, user_type),
    INDEX idx_notif_read (is_read)
) ENGINE=InnoDB;
