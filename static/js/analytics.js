// Analytics page — filterable, all data from Django analytics APIs.
let ANALYTIC_CHARTS = {};

function buildQuery() {
    const form = document.getElementById('analyticsFilters');
    const params = new URLSearchParams();
    if (form) {
        new FormData(form).forEach((v, k) => { if (v) params.append(k, v); });
    }
    return params.toString();
}

function renderChart(id, cfg) {
    const el = document.getElementById(id);
    if (!el) return;
    if (ANALYTIC_CHARTS[id]) ANALYTIC_CHARTS[id].destroy();
    ANALYTIC_CHARTS[id] = new Chart(el, cfg);
}

async function loadAnalytics() {
    const q = buildQuery();
    const suffix = q ? '?' + q : '';
    const barOpts = { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true, grid: { color: '#eef2f7' } }, x: { grid: { display: false } } } };

    let d, salary, rounds;
    try {
        [d, salary, rounds] = await Promise.all([
            API.get('/api/analytics/dashboard/' + suffix),
            API.get('/api/analytics/salary/' + suffix),
            API.get('/api/analytics/rounds/' + suffix),
        ]);
    } catch (e) { console.error(e); toast('Failed to load analytics', 'error'); return; }

    // KPIs
    const s = d.stats;
    const setTxt = (id, val) => { const e = document.getElementById(id); if (e) e.textContent = val; };
    setTxt('kpiTotal', s.total_students);
    setTxt('kpiPlaced', s.placed);
    setTxt('kpiNotPlaced', s.not_placed);
    setTxt('kpiProgress', s.in_progress);
    setTxt('kpiPct', s.placement_percentage + '%');
    setTxt('salHigh', salary.highest + ' LPA');
    setTxt('salLow', salary.lowest + ' LPA');
    setTxt('salAvg', salary.average + ' LPA');
    setTxt('salMedian', salary.median + ' LPA');

    renderChart('aDept', { type: 'bar', data: { labels: d.department_placement.labels, datasets: [
        { label: 'Total', data: d.department_placement.total, backgroundColor: '#c7d7fb', borderRadius: 5 },
        { label: 'Placed', data: d.department_placement.placed, backgroundColor: '#2563eb', borderRadius: 5 }] }, options: barOpts });

    renderChart('aCategory', { type: 'bar', data: { labels: d.category_placement.labels, datasets: [
        { label: 'Total', data: d.category_placement.total, backgroundColor: '#fde68a', borderRadius: 5 },
        { label: 'Placed', data: d.category_placement.placed, backgroundColor: '#d97706', borderRadius: 5 }] }, options: barOpts });

    renderChart('aIntellect', { type: 'bar', data: { labels: d.intellect_placement.labels, datasets: [
        { label: 'Total', data: d.intellect_placement.total, backgroundColor: '#ddd6fe', borderRadius: 5 },
        { label: 'Placed', data: d.intellect_placement.placed, backgroundColor: '#7c3aed', borderRadius: 5 }] }, options: barOpts });

    renderChart('aSalary', { type: 'bar', data: { labels: salary.distribution.labels, datasets: [
        { label: 'Students', data: salary.distribution.data, backgroundColor: '#0891b2', borderRadius: 5 }] }, options: Object.assign({}, barOpts, { plugins: { legend: { display: false } } }) });

    renderChart('aMonthly', { type: 'line', data: { labels: d.monthly_placement.labels, datasets: [
        { label: 'Placements', data: d.monthly_placement.data, borderColor: '#16a34a', backgroundColor: 'rgba(22,163,74,.12)', fill: true, tension: .35 }] }, options: Object.assign({}, barOpts, { plugins: { legend: { display: false } } }) });

    renderChart('aRounds', { type: 'bar', data: { labels: rounds.labels, datasets: [
        { label: 'Participants', data: rounds.participants, backgroundColor: '#c7d7fb', borderRadius: 5 },
        { label: 'Cleared', data: rounds.cleared, backgroundColor: '#16a34a', borderRadius: 5 }] }, options: barOpts });

    // Interview round table
    const tbody = document.getElementById('roundTableBody');
    if (tbody) {
        tbody.innerHTML = rounds.rows.map(r => `<tr>
            <td><strong>${r.round}</strong></td><td>${r.participants}</td>
            <td><span class="badge b-green">${r.cleared}</span></td>
            <td><span class="badge b-red">${r.eliminated}</span></td>
            <td>${r.conversion}%</td></tr>`).join('') || '<tr><td colspan="5" class="muted">No data</td></tr>';
    }
}

document.addEventListener('DOMContentLoaded', function () {
    loadAnalytics();
    const apply = document.getElementById('applyFilters');
    if (apply) apply.addEventListener('click', (e) => { e.preventDefault(); loadAnalytics(); });
    const reset = document.getElementById('resetFilters');
    if (reset) reset.addEventListener('click', (e) => { e.preventDefault(); document.getElementById('analyticsFilters').reset(); loadAnalytics(); });
});
