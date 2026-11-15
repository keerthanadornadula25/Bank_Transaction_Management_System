/**
 * Bank Transaction Management System (BTMS)
 * Transaction and Transfer Handler (static/js/transactions.js)
 */

document.addEventListener('DOMContentLoaded', function () {
    // --------------------------------------------------------------------------
    // Real-Time Receiver Account Lookup
    // --------------------------------------------------------------------------
    const receiverInput = document.getElementById('receiver_account');
    const receiverInfoBox = document.getElementById('receiverInfoBox');
    const receiverNameDisplay = document.getElementById('receiverNameDisplay');
    const receiverStatusDisplay = document.getElementById('receiverStatusDisplay');

    if (receiverInput && receiverInfoBox) {
        let debounceTimer;
        receiverInput.addEventListener('input', function () {
            clearTimeout(debounceTimer);
            const accNo = this.value.trim();
            if (accNo.length >= 10) {
                debounceTimer = setTimeout(() => {
                    fetch('/api/account/lookup/' + accNo)
                        .then(res => {
                            if (!res.ok) throw new Error('Account not found');
                            return res.json();
                        })
                        .then(data => {
                            if (data.found) {
                                receiverInfoBox.classList.remove('d-none');
                                receiverInfoBox.classList.remove('alert-danger');
                                receiverInfoBox.classList.add('alert-success');
                                receiverNameDisplay.textContent = data.customer_name;
                                receiverStatusDisplay.textContent = 'Account Status: ' + data.account_status + ' | KYC: ' + data.kyc_status;
                            }
                        })
                        .catch(() => {
                            receiverInfoBox.classList.remove('d-none');
                            receiverInfoBox.classList.remove('alert-success');
                            receiverInfoBox.classList.add('alert-danger');
                            receiverNameDisplay.textContent = 'Account not found';
                            receiverStatusDisplay.textContent = 'Please check the 16-digit account number';
                        });
                }, 400);
            } else {
                receiverInfoBox.classList.add('d-none');
            }
        });
    }

    // --------------------------------------------------------------------------
    // Simulated OTP Generation
    // --------------------------------------------------------------------------
    const requestOtpBtn = document.getElementById('requestOtpBtn');
    const otpInput = document.getElementById('otpInput');
    const simulatedSmsAlert = document.getElementById('simulatedSmsAlert');
    const smsMessageText = document.getElementById('smsMessageText');

    if (requestOtpBtn) {
        requestOtpBtn.addEventListener('click', function () {
            requestOtpBtn.disabled = true;
            requestOtpBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span> Sending OTP...';

            fetch('/transfer/request-otp', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' }
            })
            .then(res => res.json())
            .then(data => {
                if (data.success) {
                    if (simulatedSmsAlert && smsMessageText) {
                        simulatedSmsAlert.classList.remove('d-none');
                        smsMessageText.textContent = data.message;
                    }
                    if (otpInput) {
                        otpInput.value = data.otp; // Auto-fill for ultra-smooth college demo
                    }
                    requestOtpBtn.innerHTML = '<i class="bi bi-check-circle me-1"></i> OTP Sent';
                }
            })
            .catch(err => {
                alert('Error requesting OTP: ' + err);
                requestOtpBtn.disabled = false;
                requestOtpBtn.innerHTML = 'Generate Simulated OTP';
            });
        });
    }
});
