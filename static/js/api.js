// Lightweight API helper with CSRF support for the Placement Management System.
function getCookie(name) {
    const v = document.cookie.match('(^|;)\\s*' + name + '\\s*=\\s*([^;]+)');
    return v ? v.pop() : '';
}

const API = {
    async request(url, options = {}) {
        const opts = Object.assign({ headers: {} }, options);
        opts.headers['X-CSRFToken'] = getCookie('csrftoken');
        opts.credentials = 'same-origin';
        if (opts.body && !(opts.body instanceof FormData)) {
            opts.headers['Content-Type'] = 'application/json';
            opts.body = JSON.stringify(opts.body);
        }
        const res = await fetch(url, opts);
        if (!res.ok) {
            let detail = res.statusText;
            try { detail = JSON.stringify(await res.json()); } catch (e) {}
            throw new Error(detail);
        }
        const ct = res.headers.get('content-type') || '';
        return ct.includes('application/json') ? res.json() : res.text();
    },
    get(url) { return this.request(url); },
    post(url, body) { return this.request(url, { method: 'POST', body }); },
    patch(url, body) { return this.request(url, { method: 'PATCH', body }); },
    delete(url) { return this.request(url, { method: 'DELETE' }); },
};

// Shared Chart.js theme
const CHART_COLORS = ['#2563eb', '#16a34a', '#d97706', '#dc2626', '#0891b2', '#7c3aed', '#db2777', '#0d9488', '#ca8a04', '#4f46e5'];
Chart.defaults.font.family = "'Inter', sans-serif";
Chart.defaults.color = '#64748b';
Chart.defaults.plugins.legend.labels.usePointStyle = true;
