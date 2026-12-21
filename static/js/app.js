// Global UI behaviours: toasts, sidebar, delete-confirmation modal, filter auto-submit.
document.addEventListener('DOMContentLoaded', function () {
    // Auto-dismiss toasts
    document.querySelectorAll('.toast').forEach(function (t, i) {
        setTimeout(() => {
            t.classList.add('hide');
            setTimeout(() => t.remove(), 300);
        }, 4000 + i * 400);
    });

    // Sidebar toggle (mobile)
    const menuToggle = document.getElementById('menuToggle');
    const sidebar = document.getElementById('sidebar');
    if (menuToggle && sidebar) {
        menuToggle.addEventListener('click', () => sidebar.classList.toggle('open'));
    }

    // Delete confirmation modal
    const modal = document.getElementById('confirmModal');
    const confirmForm = document.getElementById('confirmForm');
    const confirmText = document.getElementById('confirmText');
    const confirmTitle = document.getElementById('confirmTitle');

    document.querySelectorAll('[data-confirm-url]').forEach(function (btn) {
        btn.addEventListener('click', function (e) {
            e.preventDefault();
            confirmForm.action = btn.getAttribute('data-confirm-url');
            confirmTitle.textContent = btn.getAttribute('data-confirm-title') || 'Confirm delete';
            confirmText.textContent = btn.getAttribute('data-confirm-text') || 'This action cannot be undone. Continue?';
            modal.classList.add('open');
        });
    });
    const cancel = document.getElementById('confirmCancel');
    if (cancel) cancel.addEventListener('click', () => modal.classList.remove('open'));
    if (modal) modal.addEventListener('click', (e) => { if (e.target === modal) modal.classList.remove('open'); });

    // Auto-submit filter selects
    document.querySelectorAll('[data-autosubmit]').forEach(function (el) {
        el.addEventListener('change', () => el.closest('form').submit());
    });
});

function toast(message, type = 'success') {
    const wrap = document.getElementById('toastWrap');
    if (!wrap) return;
    const el = document.createElement('div');
    el.className = 'toast toast-' + type;
    el.innerHTML = '<i class="fa-solid fa-circle-info"></i><span>' + message + '</span>';
    wrap.appendChild(el);
    setTimeout(() => { el.classList.add('hide'); setTimeout(() => el.remove(), 300); }, 4000);
}
