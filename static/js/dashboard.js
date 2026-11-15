/**
 * Bank Transaction Management System (BTMS)
 * Dashboard Visualization Charts (static/js/dashboard.js)
 * Powered by Chart.js (CDN)
 */

document.addEventListener('DOMContentLoaded', function () {
    // 1. Customer Monthly Inflow / Outflow Chart
    const customerChartCtx = document.getElementById('customerFlowChart');
    if (customerChartCtx) {
        fetch('/customer/api/monthly-chart')
            .then(res => res.json())
            .then(data => {
                new Chart(customerChartCtx, {
                    type: 'bar',
                    data: {
                        labels: data.labels,
                        datasets: [
                            {
                                label: 'Deposits (₹)',
                                data: data.deposits,
                                backgroundColor: 'rgba(22, 163, 74, 0.8)',
                                borderColor: '#16A34A',
                                borderWidth: 1,
                                borderRadius: 4
                            },
                            {
                                label: 'Withdrawals & Transfers (₹)',
                                data: data.withdrawals,
                                backgroundColor: 'rgba(220, 38, 38, 0.8)',
                                borderColor: '#DC2626',
                                borderWidth: 1,
                                borderRadius: 4
                            }
                        ]
                    },
                    options: {
                        responsive: true,
                        plugins: {
                            legend: { position: 'top' },
                            title: { display: true, text: 'Monthly Cash Inflow vs Outflow (₹)' }
                        },
                        scales: {
                            y: {
                                beginAtZero: true,
                                ticks: {
                                    callback: function(value) { return '₹' + value.toLocaleString('en-IN'); }
                                }
                            }
                        }
                    }
                });
            });
    }

    // 2. Teller Daily Transactions Chart
    const tellerChartCtx = document.getElementById('tellerDailyChart');
    if (tellerChartCtx) {
        fetch('/teller/api/teller-chart')
            .then(res => res.json())
            .then(data => {
                new Chart(tellerChartCtx, {
                    type: 'line',
                    data: {
                        labels: data.labels,
                        datasets: [
                            {
                                label: 'Counter Deposits (₹)',
                                data: data.deposits,
                                borderColor: '#16A34A',
                                backgroundColor: 'rgba(22, 163, 74, 0.1)',
                                fill: true,
                                tension: 0.3
                            },
                            {
                                label: 'Counter Withdrawals (₹)',
                                data: data.withdrawals,
                                borderColor: '#DC2626',
                                backgroundColor: 'rgba(220, 38, 38, 0.1)',
                                fill: true,
                                tension: 0.3
                            }
                        ]
                    },
                    options: {
                        responsive: true,
                        plugins: {
                            title: { display: true, text: 'Weekly Counter Cash Turnover' }
                        }
                    }
                });
            });
    }

    // 3. Manager Branch Activity Chart
    const managerChartCtx = document.getElementById('managerBranchChart');
    if (managerChartCtx) {
        fetch('/manager/api/manager-chart')
            .then(res => res.json())
            .then(data => {
                new Chart(managerChartCtx, {
                    type: 'bar',
                    data: {
                        labels: data.labels,
                        datasets: [
                            {
                                label: 'Deposits',
                                data: data.deposits,
                                backgroundColor: '#1E3A8A'
                            },
                            {
                                label: 'Withdrawals',
                                data: data.withdrawals,
                                backgroundColor: '#F59E0B'
                            },
                            {
                                label: 'Transfers',
                                data: data.transfers,
                                backgroundColor: '#2563EB'
                            }
                        ]
                    },
                    options: {
                        responsive: true,
                        plugins: {
                            title: { display: true, text: 'Branch Weekly Financial Activity Breakdown (₹)' }
                        }
                    }
                });
            });
    }

    // 4. Admin System Overview Chart
    const adminChartCtx = document.getElementById('adminOverviewChart');
    if (adminChartCtx) {
        fetch('/admin/api/admin-chart')
            .then(res => res.json())
            .then(data => {
                new Chart(adminChartCtx, {
                    type: 'doughnut',
                    data: {
                        labels: data.categories,
                        datasets: [{
                            data: data.values,
                            backgroundColor: ['#2563EB', '#16A34A', '#0F172A', '#F59E0B', '#DC2626']
                        }]
                    },
                    options: {
                        responsive: true,
                        plugins: {
                            legend: { position: 'bottom' },
                            title: { display: true, text: 'BTMS Database Entity Distribution' }
                        }
                    }
                });
            });
    }

    // 5. Auditor Compliance Chart
    const auditorChartCtx = document.getElementById('auditorComplianceChart');
    if (auditorChartCtx) {
        fetch('/auditor/api/audit-chart')
            .then(res => res.json())
            .then(data => {
                new Chart(auditorChartCtx, {
                    type: 'pie',
                    data: {
                        labels: data.labels,
                        datasets: [{
                            data: data.data,
                            backgroundColor: ['#16A34A', '#DC2626', '#64748B']
                        }]
                    },
                    options: {
                        responsive: true,
                        plugins: {
                            legend: { position: 'bottom' },
                            title: { display: true, text: 'Transaction Execution Integrity (Completed vs Failed)' }
                        }
                    }
                });
            });
    }
});
