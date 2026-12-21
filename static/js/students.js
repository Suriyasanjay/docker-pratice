// Students page: bulk selection (select-all) and search debounce.
document.addEventListener('DOMContentLoaded', function () {
    const selectAll = document.getElementById('selectAll');
    const boxes = () => document.querySelectorAll('.row-check');
    if (selectAll) {
        selectAll.addEventListener('change', () => {
            boxes().forEach(b => (b.checked = selectAll.checked));
            updateBulkBar();
        });
    }
    boxes().forEach(b => b.addEventListener('change', updateBulkBar));

    function updateBulkBar() {
        const count = document.querySelectorAll('.row-check:checked').length;
        const bar = document.getElementById('bulkBar');
        const label = document.getElementById('bulkCount');
        if (!bar) return;
        if (count > 0) { bar.style.display = 'flex'; label.textContent = count + ' selected'; }
        else { bar.style.display = 'none'; }
    }
});
