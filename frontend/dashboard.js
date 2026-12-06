// Dashboard script: loads recent saved assessments and draws crop distribution.
let cropChartInstance = null;


// Fetch dashboard data and update the chart and recent-records table.
async function loadDashboard() {
    const message = document.getElementById('dashboardMessage');
    const recentTable = document.getElementById('recentTable');
    message.textContent = '';
    recentTable.innerHTML = '<tr><td colspan="6">Loading...</td></tr>';

    try {
        const response = await fetch(apiUrl('/api/dashboard'));
        const result = await readApiJson(response);
        if (!response.ok) throw new Error(result.error || 'Unable to load dashboard.');
        createCropChart(result.crop_counts || {});
        displayRecentAssessments(result.recent_assessments || []);
    } catch (error) {
        message.textContent = error.message;
        recentTable.innerHTML = '<tr><td colspan="6">Unable to load data.</td></tr>';
    }
}


// Create/recreate the doughnut chart showing assessments by crop.
function createCropChart(cropCounts) {
    const canvas = document.getElementById('cropChart');
    if (cropChartInstance) cropChartInstance.destroy();
    cropChartInstance = new Chart(canvas, {
        type: 'doughnut',
        data: {
            labels: Object.keys(cropCounts),
            datasets: [{ label: 'Assessments', data: Object.values(cropCounts) }]
        },
        options: { responsive: true, maintainAspectRatio: false }
    });
}


// Render the latest assessment records into the dashboard table.
function displayRecentAssessments(records) {
    const table = document.getElementById('recentTable');
    table.innerHTML = '';
    if (!records.length) {
        table.innerHTML = '<tr><td colspan="6">No assessments found.</td></tr>';
        return;
    }
    records.forEach(a => {
        const row = document.createElement('tr');
        [a.id, a.state, a.district, a.crop, a.yield_per_hectare, a.created_at].forEach(value => {
            const cell = document.createElement('td');
            cell.textContent = value ?? '';
            row.appendChild(cell);
        });
        table.appendChild(row);
    });
}


// Automatically load dashboard content on page entry.
loadDashboard();
