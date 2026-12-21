// Reports page: print handler.
function printReport() { window.print(); }
document.addEventListener('DOMContentLoaded', function () {
    const p = document.getElementById('printBtn');
    if (p) p.addEventListener('click', printReport);
});
