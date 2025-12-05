// Operational Efficiency Dashboard - JavaScript
// =============================================

// API Configuration - Change this to your API URL
const API_BASE_URL = 'http://localhost:5000/api';

// Alternative: Use local data file if API is not running
const USE_LOCAL_DATA = true;
const LOCAL_DATA_PATH = '../data/cleaned_data.csv';

// Global state
let dashboardData = {
    summary: null,
    metrics: [],
    departments: [],
    topPerformers: []
};

let charts = {
    efficiency: null,
    department: null
};

// ============== Initialization ==============

document.addEventListener('DOMContentLoaded', async () => {
    initializeUI();
    await loadDashboardData();
    hideLoading();
});

function initializeUI() {
    // Set current date
    const dateDisplay = document.getElementById('currentDate');
    dateDisplay.textContent = new Date().toLocaleDateString('en-US', {
        weekday: 'long',
        year: 'numeric',
        month: 'long',
        day: 'numeric'
    });

    // Theme toggle
    const themeToggle = document.getElementById('themeToggle');
    themeToggle.addEventListener('click', toggleTheme);

    // Check for saved theme
    const savedTheme = localStorage.getItem('theme') || 'light';
    if (savedTheme === 'dark') {
        document.body.setAttribute('data-theme', 'dark');
        themeToggle.querySelector('.theme-icon').textContent = '☀️';
        themeToggle.querySelector('span:last-child').textContent = 'Light Mode';
    }

    // Refresh button
    document.getElementById('refreshBtn').addEventListener('click', async () => {
        showLoading();
        await loadDashboardData();
        hideLoading();
    });

    // Navigation
    document.querySelectorAll('.nav-item').forEach(item => {
        item.addEventListener('click', (e) => {
            e.preventDefault();
            document.querySelectorAll('.nav-item').forEach(i => i.classList.remove('active'));
            item.classList.add('active');
        });
    });

    // Search and filter
    document.getElementById('searchInput')?.addEventListener('input', filterTable);
    document.getElementById('deptFilter')?.addEventListener('change', filterTable);
}

// ============== Theme ==============

function toggleTheme() {
    const body = document.body;
    const themeToggle = document.getElementById('themeToggle');
    const isDark = body.getAttribute('data-theme') === 'dark';

    if (isDark) {
        body.removeAttribute('data-theme');
        themeToggle.querySelector('.theme-icon').textContent = '🌙';
        themeToggle.querySelector('span:last-child').textContent = 'Dark Mode';
        localStorage.setItem('theme', 'light');
    } else {
        body.setAttribute('data-theme', 'dark');
        themeToggle.querySelector('.theme-icon').textContent = '☀️';
        themeToggle.querySelector('span:last-child').textContent = 'Light Mode';
        localStorage.setItem('theme', 'dark');
    }

    // Update chart colors
    updateChartColors();
}

// ============== Data Loading ==============

async function loadDashboardData() {
    try {
        if (USE_LOCAL_DATA) {
            await loadLocalData();
        } else {
            await loadAPIData();
        }

        updateStatCards();
        updateCharts();
        updateLeaderboard();
        updateTable();
        updateDepartmentFilter();

    } catch (error) {
        console.error('Error loading dashboard data:', error);
        showError('Failed to load dashboard data. Please check your data source.');
    }
}

async function loadLocalData() {
    try {
        const response = await fetch(LOCAL_DATA_PATH);
        const csvText = await response.text();
        dashboardData.metrics = parseCSV(csvText);

        // Calculate summary from local data
        const employees = [...new Set(dashboardData.metrics.map(m => m.Employee))];
        const departments = [...new Set(dashboardData.metrics.map(m => m.Department))];
        const avgEfficiency = dashboardData.metrics.reduce((sum, m) =>
            sum + parseFloat(m.Efficiency_Score || 0), 0) / dashboardData.metrics.length;

        dashboardData.summary = {
            total_employees: employees.length,
            total_metrics: dashboardData.metrics.length,
            avg_efficiency: avgEfficiency.toFixed(2),
            departments: departments.reduce((acc, d) => {
                acc[d] = dashboardData.metrics.filter(m => m.Department === d).length;
                return acc;
            }, {})
        };

        dashboardData.departments = departments.map(d => ({
            name: d,
            employee_count: [...new Set(dashboardData.metrics.filter(m => m.Department === d).map(m => m.Employee))].length
        }));

        // Calculate top performers
        const employeeStats = {};
        dashboardData.metrics.forEach(m => {
            if (!employeeStats[m.Employee]) {
                employeeStats[m.Employee] = { scores: [], dept: m.Department, output: 0 };
            }
            employeeStats[m.Employee].scores.push(parseFloat(m.Efficiency_Score || 0));
            employeeStats[m.Employee].output += parseFloat(m.Output || 0);
        });

        dashboardData.topPerformers = Object.entries(employeeStats)
            .map(([name, data]) => ({
                employee_name: name,
                department: data.dept,
                efficiency_score: (data.scores.reduce((a, b) => a + b, 0) / data.scores.length).toFixed(2),
                output: data.output
            }))
            .sort((a, b) => parseFloat(b.efficiency_score) - parseFloat(a.efficiency_score))
            .slice(0, 10);

    } catch (error) {
        console.error('Error loading local data:', error);
        // Use sample data as fallback
        useSampleData();
    }
}

async function loadAPIData() {
    try {
        // Load summary
        const summaryRes = await fetch(`${API_BASE_URL}/summary`);
        const summaryData = await summaryRes.json();
        dashboardData.summary = summaryData.overview;

        // Load metrics
        const metricsRes = await fetch(`${API_BASE_URL}/metrics?limit=100`);
        const metricsData = await metricsRes.json();
        dashboardData.metrics = metricsData.data;

        // Load departments
        const deptsRes = await fetch(`${API_BASE_URL}/departments`);
        const deptsData = await deptsRes.json();
        dashboardData.departments = deptsData.departments;

        // Load top performers
        const topRes = await fetch(`${API_BASE_URL}/rankings/top?limit=10`);
        const topData = await topRes.json();
        dashboardData.topPerformers = topData.rankings;

    } catch (error) {
        console.error('API Error:', error);
        throw error;
    }
}

function useSampleData() {
    dashboardData.metrics = [
        { Date: '2025-10-01', Employee: 'Alice', Department: 'sales', Output: 120, Hours_Worked: 8, Efficiency_Score: 15.0, Performance_Rating: 4 },
        { Date: '2025-10-01', Employee: 'Bob', Department: 'sales', Output: 150, Hours_Worked: 9, Efficiency_Score: 16.67, Performance_Rating: 4 },
        { Date: '2025-10-01', Employee: 'Fiona', Department: 'operations', Output: 200, Hours_Worked: 9, Efficiency_Score: 22.22, Performance_Rating: 5 },
        { Date: '2025-10-02', Employee: 'George', Department: 'operations', Output: 220, Hours_Worked: 9, Efficiency_Score: 24.44, Performance_Rating: 5 },
        { Date: '2025-10-01', Employee: 'Karen', Department: 'finance', Output: 90, Hours_Worked: 7, Efficiency_Score: 12.86, Performance_Rating: 3 },
    ];

    dashboardData.summary = {
        total_employees: 15,
        total_metrics: 15,
        avg_efficiency: 17.54,
        departments: { sales: 5, operations: 5, finance: 5 }
    };

    dashboardData.departments = [
        { name: 'sales', employee_count: 5 },
        { name: 'operations', employee_count: 5 },
        { name: 'finance', employee_count: 5 }
    ];

    dashboardData.topPerformers = [
        { employee_name: 'George', efficiency_score: 24.44, department: 'operations' },
        { employee_name: 'Fiona', efficiency_score: 22.22, department: 'operations' },
        { employee_name: 'Bob', efficiency_score: 16.67, department: 'sales' },
    ];
}

// ============== CSV Parser ==============

function parseCSV(csvText) {
    const lines = csvText.trim().split('\n');
    const headers = lines[0].split(',').map(h => h.trim());

    return lines.slice(1).map(line => {
        const values = line.split(',');
        const obj = {};
        headers.forEach((header, index) => {
            obj[header] = values[index]?.trim() || '';
        });
        return obj;
    }).filter(row => row.Employee); // Filter empty rows
}

// ============== UI Updates ==============

function updateStatCards() {
    const summary = dashboardData.summary;

    document.getElementById('totalEmployees').textContent = summary?.total_employees || '--';
    document.getElementById('avgEfficiency').textContent = summary?.avg_efficiency ?
        parseFloat(summary.avg_efficiency).toFixed(1) : '--';
    document.getElementById('totalMetrics').textContent = summary?.total_metrics || '--';
    document.getElementById('totalDepts').textContent = summary?.departments ?
        Object.keys(summary.departments).length : '--';
}

function updateCharts() {
    updateEfficiencyChart();
    updateDepartmentChart();
}

function updateEfficiencyChart() {
    const ctx = document.getElementById('efficiencyChart').getContext('2d');

    // Group by date
    const dateGroups = {};
    dashboardData.metrics.forEach(m => {
        const date = m.Date || m.date;
        if (!dateGroups[date]) dateGroups[date] = [];
        dateGroups[date].push(parseFloat(m.Efficiency_Score || m.efficiency_score || 0));
    });

    const sortedDates = Object.keys(dateGroups).sort();
    const avgByDate = sortedDates.map(date => {
        const scores = dateGroups[date];
        return scores.reduce((a, b) => a + b, 0) / scores.length;
    });

    // Destroy existing chart
    if (charts.efficiency) {
        charts.efficiency.destroy();
    }

    const isDark = document.body.getAttribute('data-theme') === 'dark';

    charts.efficiency = new Chart(ctx, {
        type: 'line',
        data: {
            labels: sortedDates.map(d => formatDate(d)),
            datasets: [{
                label: 'Avg Efficiency',
                data: avgByDate,
                borderColor: '#6366f1',
                backgroundColor: 'rgba(99, 102, 241, 0.1)',
                borderWidth: 3,
                fill: true,
                tension: 0.4,
                pointBackgroundColor: '#6366f1',
                pointBorderColor: '#fff',
                pointBorderWidth: 2,
                pointRadius: 5,
                pointHoverRadius: 7
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                x: {
                    grid: {
                        color: isDark ? 'rgba(255,255,255,0.1)' : 'rgba(0,0,0,0.05)'
                    },
                    ticks: {
                        color: isDark ? '#cbd5e1' : '#64748b'
                    }
                },
                y: {
                    grid: {
                        color: isDark ? 'rgba(255,255,255,0.1)' : 'rgba(0,0,0,0.05)'
                    },
                    ticks: {
                        color: isDark ? '#cbd5e1' : '#64748b'
                    }
                }
            }
        }
    });
}

function updateDepartmentChart() {
    const ctx = document.getElementById('departmentChart').getContext('2d');

    // Calculate avg efficiency per department
    const deptStats = {};
    dashboardData.metrics.forEach(m => {
        const dept = m.Department || m.department;
        if (!deptStats[dept]) deptStats[dept] = [];
        deptStats[dept].push(parseFloat(m.Efficiency_Score || m.efficiency_score || 0));
    });

    const departments = Object.keys(deptStats);
    const avgEfficiencies = departments.map(dept => {
        const scores = deptStats[dept];
        return scores.reduce((a, b) => a + b, 0) / scores.length;
    });

    // Destroy existing chart
    if (charts.department) {
        charts.department.destroy();
    }

    const isDark = document.body.getAttribute('data-theme') === 'dark';

    charts.department = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: departments.map(d => capitalizeFirst(d)),
            datasets: [{
                label: 'Avg Efficiency',
                data: avgEfficiencies,
                backgroundColor: [
                    'rgba(99, 102, 241, 0.8)',
                    'rgba(139, 92, 246, 0.8)',
                    'rgba(236, 72, 153, 0.8)',
                    'rgba(59, 130, 246, 0.8)',
                    'rgba(16, 185, 129, 0.8)'
                ],
                borderColor: [
                    '#6366f1',
                    '#8b5cf6',
                    '#ec4899',
                    '#3b82f6',
                    '#10b981'
                ],
                borderWidth: 2,
                borderRadius: 8,
                borderSkipped: false
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                x: {
                    grid: {
                        display: false
                    },
                    ticks: {
                        color: isDark ? '#cbd5e1' : '#64748b'
                    }
                },
                y: {
                    grid: {
                        color: isDark ? 'rgba(255,255,255,0.1)' : 'rgba(0,0,0,0.05)'
                    },
                    ticks: {
                        color: isDark ? '#cbd5e1' : '#64748b'
                    }
                }
            }
        }
    });
}

function updateLeaderboard() {
    const container = document.getElementById('topPerformers');

    if (!dashboardData.topPerformers || dashboardData.topPerformers.length === 0) {
        container.innerHTML = '<div class="loading-text">No data available</div>';
        return;
    }

    container.innerHTML = dashboardData.topPerformers.slice(0, 5).map((performer, index) => `
        <div class="leaderboard-item">
            <div class="rank ${index < 3 ? `rank-${index + 1}` : 'rank-default'}">${index + 1}</div>
            <div class="leaderboard-info">
                <div class="leaderboard-name">${performer.employee_name}</div>
                <div class="leaderboard-dept">${capitalizeFirst(performer.department || '')}</div>
            </div>
            <div class="leaderboard-score">${parseFloat(performer.efficiency_score).toFixed(1)}</div>
        </div>
    `).join('');

    // Update recent activity
    const activityContainer = document.getElementById('recentActivity');
    const recentMetrics = dashboardData.metrics.slice(0, 5);

    activityContainer.innerHTML = recentMetrics.map(m => `
        <div class="activity-item">
            <div class="activity-icon">📊</div>
            <div class="activity-content">
                <div class="activity-text"><strong>${m.Employee || m.employee_name}</strong> logged ${m.Output || m.output} units</div>
                <div class="activity-time">${formatDate(m.Date || m.date)}</div>
            </div>
        </div>
    `).join('');
}

function updateTable() {
    const tbody = document.getElementById('metricsTable');

    if (!dashboardData.metrics || dashboardData.metrics.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" class="loading-text">No data available</td></tr>';
        return;
    }

    tbody.innerHTML = dashboardData.metrics.slice(0, 20).map(m => {
        const rating = parseInt(m.Performance_Rating || m.performance_rating || 3);
        return `
            <tr>
                <td>${m.Employee || m.employee_name}</td>
                <td>${capitalizeFirst(m.Department || m.department || '')}</td>
                <td>${formatDate(m.Date || m.date)}</td>
                <td>${m.Output || m.output}</td>
                <td>${m.Hours_Worked || m.hours_worked}</td>
                <td>${parseFloat(m.Efficiency_Score || m.efficiency_score || 0).toFixed(2)}</td>
                <td><span class="rating-badge rating-${rating}">${'★'.repeat(rating)}</span></td>
            </tr>
        `;
    }).join('');
}

function updateDepartmentFilter() {
    const filter = document.getElementById('deptFilter');
    if (!filter) return;

    const departments = [...new Set(dashboardData.metrics.map(m => m.Department || m.department))];

    filter.innerHTML = '<option value="">All Departments</option>' +
        departments.map(d => `<option value="${d}">${capitalizeFirst(d)}</option>`).join('');
}

function filterTable() {
    const searchTerm = document.getElementById('searchInput')?.value.toLowerCase() || '';
    const deptFilter = document.getElementById('deptFilter')?.value.toLowerCase() || '';

    const filtered = dashboardData.metrics.filter(m => {
        const name = (m.Employee || m.employee_name || '').toLowerCase();
        const dept = (m.Department || m.department || '').toLowerCase();

        const matchesSearch = name.includes(searchTerm);
        const matchesDept = !deptFilter || dept === deptFilter;

        return matchesSearch && matchesDept;
    });

    const tbody = document.getElementById('metricsTable');

    if (filtered.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" class="loading-text">No matching records</td></tr>';
        return;
    }

    tbody.innerHTML = filtered.slice(0, 20).map(m => {
        const rating = parseInt(m.Performance_Rating || m.performance_rating || 3);
        return `
            <tr>
                <td>${m.Employee || m.employee_name}</td>
                <td>${capitalizeFirst(m.Department || m.department || '')}</td>
                <td>${formatDate(m.Date || m.date)}</td>
                <td>${m.Output || m.output}</td>
                <td>${m.Hours_Worked || m.hours_worked}</td>
                <td>${parseFloat(m.Efficiency_Score || m.efficiency_score || 0).toFixed(2)}</td>
                <td><span class="rating-badge rating-${rating}">${'★'.repeat(rating)}</span></td>
            </tr>
        `;
    }).join('');
}

function updateChartColors() {
    // Re-render charts with new theme colors
    if (charts.efficiency || charts.department) {
        updateCharts();
    }
}

// ============== Utilities ==============

function formatDate(dateStr) {
    if (!dateStr) return 'N/A';
    const date = new Date(dateStr);
    return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
}

function capitalizeFirst(str) {
    if (!str) return '';
    return str.charAt(0).toUpperCase() + str.slice(1);
}

function showLoading() {
    document.getElementById('loadingOverlay').classList.remove('hidden');
}

function hideLoading() {
    document.getElementById('loadingOverlay').classList.add('hidden');
}

function showError(message) {
    console.error(message);
    // Could implement a toast notification here
}
