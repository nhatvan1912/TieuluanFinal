/**
 * auth.js - Module xác thực dùng chung cho toàn bộ Frontend
 * JWT Authentication theo Chương 4 - 4.4 (User Service)
 */

const Auth = {
    getUser() {
        return JSON.parse(localStorage.getItem('ecom_user')) || null;
    },
    getToken() {
        return localStorage.getItem('ecom_token') || null;
    },
    getUserId() {
        const u = this.getUser();
        return u ? u.id : null;
    },
    isLoggedIn() {
        return !!this.getToken();
    },
    isAdmin() {
        const u = this.getUser();
        return u && u.role === 'admin';
    },
    setAuth(token, user) {
        localStorage.setItem('ecom_token', token);
        localStorage.setItem('ecom_user', JSON.stringify(user));
    },
    logout() {
        localStorage.removeItem('ecom_token');
        localStorage.removeItem('ecom_user');
    },
    authHeaders() {
        const t = this.getToken();
        return t ? { 'Authorization': `Bearer ${t}`, 'Content-Type': 'application/json' } : { 'Content-Type': 'application/json' };
    }
};

// API Helper
const API = {
    BASE: '',
    async get(url) {
        const res = await fetch(this.BASE + url, { headers: Auth.authHeaders() });
        return res;
    },
    async post(url, data) {
        const res = await fetch(this.BASE + url, {
            method: 'POST',
            headers: Auth.authHeaders(),
            body: JSON.stringify(data)
        });
        return res;
    },
    async put(url, data) {
        const res = await fetch(this.BASE + url, {
            method: 'PUT',
            headers: Auth.authHeaders(),
            body: JSON.stringify(data)
        });
        return res;
    },
    async del(url, data) {
        const opts = { method: 'DELETE', headers: Auth.authHeaders() };
        if (data) opts.body = JSON.stringify(data);
        const res = await fetch(this.BASE + url, opts);
        return res;
    }
};

// Toast notification
function showToast(msg, type = 'success') {
    let toast = document.getElementById('toast');
    if (!toast) {
        toast = document.createElement('div');
        toast.id = 'toast';
        toast.className = 'toast';
        document.body.appendChild(toast);
    }
    toast.innerText = msg;
    toast.className = 'toast show ' + type;
    setTimeout(() => toast.classList.remove('show'), 2500);
}

// Format price
function formatPrice(price) {
    return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(price);
}

// Format date
function formatDate(dateStr) {
    return new Date(dateStr).toLocaleDateString('vi-VN', {
        year: 'numeric', month: '2-digit', day: '2-digit',
        hour: '2-digit', minute: '2-digit'
    });
}

// Status badge helper
function statusBadge(status) {
    const map = {
        'PENDING': { color: '#fbbf24', bg: 'rgba(251,191,36,0.15)', label: 'Chờ xử lý' },
        'PAID_AND_PROCESSING': { color: '#22c55e', bg: 'rgba(34,197,94,0.15)', label: 'Đã thanh toán' },
        'PAYMENT_FAILED': { color: '#ef4444', bg: 'rgba(239,68,68,0.15)', label: 'TT thất bại' },
        'Processing': { color: '#3b82f6', bg: 'rgba(59,130,246,0.15)', label: 'Đang xử lý' },
        'Shipping': { color: '#f97316', bg: 'rgba(249,115,22,0.15)', label: 'Đang giao' },
        'Delivered': { color: '#22c55e', bg: 'rgba(34,197,94,0.15)', label: 'Đã giao' },
        'Success': { color: '#22c55e', bg: 'rgba(34,197,94,0.15)', label: 'Thành công' },
        'Pending': { color: '#fbbf24', bg: 'rgba(251,191,36,0.15)', label: 'Đang chờ' },
        'Failed': { color: '#ef4444', bg: 'rgba(239,68,68,0.15)', label: 'Thất bại' },
    };
    const s = map[status] || { color: '#94a3b8', bg: 'rgba(148,163,184,0.15)', label: status };
    return `<span style="background:${s.bg}; color:${s.color}; padding:4px 12px; border-radius:20px; font-size:0.75rem; font-weight:600; border:1px solid ${s.color}30;">${s.label}</span>`;
}
