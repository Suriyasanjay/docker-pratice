// Dashboard charts — all data pulled live from /api/analytics/dashboard/
async function initDashboard() {
    let d;
    try {
        d = await API.get('/api/analytics/dashboard/');
    } catch (e) {
        console.error('Dashboard load failed', e);
        return;
    }

    const mk = (id, cfg) => {
        const el = document.getElementById(id);
        if (el) new Chart(el, cfg);
    };
    const barOpts = { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: true } }, scales: { y: { beginAtZero: true, grid: { color: '#eef2f7' } }, x: { grid: { display: false } } } };

    // Monthly placement trend (line)
    mk('chartMonthly', {
        type: 'line',
        data: { labels: d.monthly_placement.labels, datasets: [{ label: 'Placements', data: d.monthly_placement.data, borderColor: '#2563eb', backgroundColor: 'rgba(37,99,235,.12)', fill: true, tension: .35, pointRadius: 3 }] },
        options: Object.assign({}, barOpts, { plugins: { legend: { display: false } } })
    });

    // Department placement (grouped bar)
    mk('chartDept', {
        type: 'bar',
        data: { labels: d.department_placement.labels, datasets: [
            { label: 'Total', data: d.department_placement.total, backgroundColor: '#c7d7fb', borderRadius: 5 },
            { label: 'Placed', data: d.department_placement.placed, backgroundColor: '#2563eb', borderRadius: 5 }
        ] },
        options: barOpts
    });

    // Company selection (bar)
    mk('chartCompany', {
        type: 'bar',
        data: { labels: d.company_selection.labels, datasets: [{ label: 'Selected', data: d.company_selection.data, backgroundColor: '#16a34a', borderRadius: 5 }] },
        options: Object.assign({}, barOpts, { plugins: { legend: { display: false } } })
    });

    // Application status (doughnut)
    mk('chartStatus', {
        type: 'doughnut',
        data: { labels: d.application_status.labels, datasets: [{ data: d.application_status.data, backgroundColor: CHART_COLORS }] },
        options: { responsive: true, maintainAspectRatio: false, cutout: '62%', plugins: { legend: { position: 'right' } } }
    });

    // Category placement (bar)
    mk('chartCategory', {
        type: 'bar',
        data: { labels: d.category_placement.labels, datasets: [
            { label: 'Total', data: d.category_placement.total, backgroundColor: '#fde68a', borderRadius: 5 },
            { label: 'Placed', data: d.category_placement.placed, backgroundColor: '#d97706', borderRadius: 5 }
        ] },
        options: barOpts
    });

    // Intellect placement (bar)
    mk('chartIntellect', {
        type: 'bar',
        data: { labels: d.intellect_placement.labels, datasets: [
            { label: 'Total', data: d.intellect_placement.total, backgroundColor: '#ddd6fe', borderRadius: 5 },
            { label: 'Placed', data: d.intellect_placement.placed, backgroundColor: '#7c3aed', borderRadius: 5 }
        ] },
        options: barOpts
    });
}
document.addEventListener('DOMContentLoaded', initDashboard);
