// Interview tracking: bulk apply a status to all selected students.
document.addEventListener('DOMContentLoaded', function () {
    const bulkSelect = document.getElementById('bulkStatus');
    const applyBtn = document.getElementById('bulkApply');
    if (applyBtn) {
        applyBtn.addEventListener('click', function (e) {
            e.preventDefault();
            const val = bulkSelect.value;
            if (!val) { toast('Pick a status to apply', 'info'); return; }
            let applied = 0;
            document.querySelectorAll('.track-check:checked').forEach(function (chk) {
                const id = chk.getAttribute('data-app');
                const sel = document.querySelector('select[name="status_' + id + '"]');
                if (sel) { sel.value = val; applied++; }
            });
            toast(applied ? ('Applied "' + val + '" to ' + applied + ' student(s). Click Save to persist.') : 'Select students first', applied ? 'success' : 'info');
        });
    }
    const selectAll = document.getElementById('trackSelectAll');
    if (selectAll) selectAll.addEventListener('change', () => document.querySelectorAll('.track-check').forEach(c => (c.checked = selectAll.checked)));
});
