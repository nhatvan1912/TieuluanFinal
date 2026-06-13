/**
 * admin.js - Admin Dashboard Logic
 * Quản lý toàn bộ hệ thống: Products, Orders, Users, Shipping, Payments
 * Tương ứng Chương 4 - Xây dựng hệ thống hoàn chỉnh
 */

// ---- Tab Navigation ----
function switchTab(tabName, evt) {
    document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
    document.querySelectorAll('.menu-item').forEach(m => m.classList.remove('active'));
    
    const tabElement = document.getElementById('tab-' + tabName);
    if (tabElement) tabElement.classList.add('active');
    
    if (evt && evt.currentTarget) {
        evt.currentTarget.classList.add('active');
    } else {
        const menuItem = document.getElementById('menu-' + tabName);
        if (menuItem) menuItem.classList.add('active');
    }

    // Load data for tab
    switch (tabName) {
        case 'dashboard': loadDashboard(); break;
        case 'products': loadProducts(); break;
        case 'orders': loadOrders(); break;
        case 'users': loadUsers(); break;
        case 'shipping': loadShipping(); break;
        case 'payments': loadPayments(); break;
    }
}

// ---- RBAC Control ----
function applyRBAC(user) {
    if (!user) {
        window.location.href = 'index.html';
        return;
    }
    
    if (user.role === 'vendor' || user.role === 'staff') {
        // Seller (Vendor/Staff) sees Dashboard, Products, Orders, and Shipping. Hides Users and Payments.
        document.getElementById('menu-dashboard').style.display = 'flex';
        document.getElementById('menu-products').style.display = 'flex';
        document.getElementById('menu-orders').style.display = 'flex';
        document.getElementById('menu-shipping').style.display = 'flex';
        document.getElementById('menu-users').style.display = 'none';
        document.getElementById('menu-payments').style.display = 'none';
        
        // Update header to show Seller role badge
        const nameEl = document.getElementById('admin-name');
        if (nameEl) {
            nameEl.innerHTML = `${user.name || user.username} <span class="staff-role-badge" style="background:rgba(212,175,55,0.15); color:var(--primary); border:1px solid var(--primary)30; padding:2px 8px; border-radius:10px; font-size:0.75rem; font-weight:600;"><ion-icon name="storefront-outline" style="vertical-align:middle; margin-right:4px;"></ion-icon>Người bán</span>`;
        }
        
        // Switch to dashboard (thống kê doanh số) by default
        switchTab('dashboard');
    } else if (user.role === 'admin') {
        // Admin sees everything, including Users list to monitor user count
        document.getElementById('menu-dashboard').style.display = 'flex';
        document.getElementById('menu-products').style.display = 'flex';
        document.getElementById('menu-orders').style.display = 'flex';
        document.getElementById('menu-shipping').style.display = 'flex';
        document.getElementById('menu-users').style.display = 'flex';
        document.getElementById('menu-payments').style.display = 'flex';

        const nameEl = document.getElementById('admin-name');
        if (nameEl) {
            nameEl.innerHTML = `${user.name || user.username} <span class="staff-role-badge" style="background:rgba(168,85,247,0.15); color:var(--accent); border:1px solid var(--accent)30; padding:2px 8px; border-radius:10px; font-size:0.75rem; font-weight:600;"><ion-icon name="shield-checkmark-outline" style="vertical-align:middle; margin-right:4px;"></ion-icon>Admin</span>`;
        }
        
        switchTab('dashboard');
    } else {
        // Customer cannot access admin dashboard
        window.location.href = 'index.html';
    }
}

// ---- Dashboard ----
async function loadDashboard() {
    try {
        // Stats
        const statsRes = await API.get('/api/orders/stats');
        if (statsRes.ok) {
            const s = await statsRes.json();
            document.getElementById('stat-orders').innerText = s.total_orders;
            document.getElementById('stat-revenue').innerText = formatPrice(s.total_revenue);
            document.getElementById('stat-pending').innerText = s.pending;
        }

        // Users count
        const usersRes = await API.get('/api/users/');
        if (usersRes.ok) {
            const users = await usersRes.json();
            document.getElementById('stat-users').innerText = users.length;
        }

        // Products count
        const prodsRes = await API.get('/api/products/');
        if (prodsRes.ok) {
            const prods = await prodsRes.json();
            document.getElementById('stat-products').innerText = prods.length;
        }

        // Recent orders and Chart Data
        const ordersRes = await API.get('/api/orders/');
        if (ordersRes.ok) {
            const orders = await ordersRes.json();
            const recent = orders.slice(0, 5);
            document.getElementById('recent-orders').innerHTML = recent.map(o => `
                <tr>
                    <td>#${o.id}</td>
                    <td>User ${o.user_id}</td>
                    <td>${formatPrice(o.total_price)}</td>
                    <td>${statusBadge(o.status)}</td>
                    <td style="font-size:0.8rem; color:var(--text-muted);">${formatDate(o.created_at)}</td>
                </tr>
            `).join('') || '<tr><td colspan="5" style="text-align:center; color:var(--text-muted);">Chưa có đơn hàng</td></tr>';
            
            renderRevenueChart(orders);
        }
    } catch (e) {
        console.error('Dashboard error:', e);
    }
}

let revenueChartInstance = null;
function renderRevenueChart(orders) {
    const ctx = document.getElementById('revenueChart');
    if (!ctx) return;
    
    // Group orders by date
    const dailyRevenue = {};
    orders.forEach(o => {
        if (o.status !== 'CANCELLED' && o.status !== 'PAYMENT_FAILED') {
            const date = new Date(o.created_at).toLocaleDateString('vi-VN');
            dailyRevenue[date] = (dailyRevenue[date] || 0) + o.total_price;
        }
    });
    
    const labels = Object.keys(dailyRevenue).slice(-7); // Last 7 days with orders
    const data = labels.map(l => dailyRevenue[l]);
    
    if (revenueChartInstance) {
        revenueChartInstance.destroy();
    }
    
    revenueChartInstance = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'Doanh thu (USD)',
                data: data,
                borderColor: '#2563eb',
                backgroundColor: 'rgba(37, 99, 235, 0.1)',
                borderWidth: 2,
                fill: true,
                tension: 0.3
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false }
            },
            scales: {
                y: { beginAtZero: true }
            }
        }
    });
}

// ---- Products Management ----
function toggleCategoryFields() {
    const cat = document.getElementById('prod-category').value;
    document.getElementById('fields-book').style.display = cat === '1' ? 'block' : 'none';
    document.getElementById('fields-electronics').style.display = cat === '2' ? 'block' : 'none';
    document.getElementById('fields-fashion').style.display = cat === '3' ? 'block' : 'none';
}

async function addProduct() {
    const msg = document.getElementById('prod-msg');
    const cat = document.getElementById('prod-category').value;
    const payload = {
        name: document.getElementById('prod-name').value.trim(),
        price: parseFloat(document.getElementById('prod-price').value) || 0,
        stock: parseInt(document.getElementById('prod-stock').value) || 0,
        category_id: parseInt(cat),
        image: document.getElementById('prod-image').value.trim(),
    };

    if (!payload.name || !payload.price) {
        msg.style.color = 'var(--danger)'; msg.innerText = 'Nhập tên và giá!'; msg.style.display = 'block'; return;
    }

    // Domain specific fields
    if (cat === '1') {
        payload.author = document.getElementById('book-author').value.trim();
        payload.publisher = document.getElementById('book-publisher').value.trim();
        payload.isbn = document.getElementById('book-isbn').value.trim();
    } else if (cat === '2') {
        payload.brand = document.getElementById('elec-brand').value.trim();
        payload.warranty = parseInt(document.getElementById('elec-warranty').value) || 0;
    } else if (cat === '3') {
        payload.size = document.getElementById('fash-size').value.trim();
        payload.color = document.getElementById('fash-color').value.trim();
    }

    try {
        const res = await API.post('/api/products/', payload);
        if (res.ok) {
            msg.style.color = 'var(--success)'; msg.innerText = 'Tạo sản phẩm thành công!'; msg.style.display = 'block';
            showToast('Đã thêm sản phẩm');
            loadProducts();
            // Clear form
            document.getElementById('prod-name').value = '';
            document.getElementById('prod-price').value = '';
            document.getElementById('prod-stock').value = '';
        } else {
            const err = await res.json();
            msg.style.color = 'var(--danger)'; msg.innerText = JSON.stringify(err); msg.style.display = 'block';
        }
    } catch {
        msg.style.color = 'var(--danger)'; msg.innerText = 'Lỗi kết nối Product Service'; msg.style.display = 'block';
    }
}

async function loadProducts() {
    try {
        const res = await API.get('/api/products/');
        if (!res.ok) return;
        const products = await res.json();
        document.getElementById('admin-product-list').innerHTML = products.map(p => `
            <tr>
                <td>${p.id}</td>
                <td style="font-weight:600;">${p.name}</td>
                <td><span style="font-size:0.8rem; color:var(--text-muted);">${p.category_name || '-'}</span></td>
                <td>${p.stock}</td>
                <td style="color:var(--primary); font-weight:600;">${formatPrice(p.price)}</td>
                <td><button class="btn-danger" onclick="deleteProduct(${p.id})">Xóa</button></td>
            </tr>
        `).join('') || '<tr><td colspan="6" class="text-center text-muted">Chưa có sản phẩm</td></tr>';
    } catch (e) {
        console.error('Load products error:', e);
    }
}

async function deleteProduct(id) {
    if (!confirm('Xóa sản phẩm #' + id + '?')) return;
    try {
        await API.del(`/api/products/${id}/`);
        showToast('Đã xóa sản phẩm');
        loadProducts();
    } catch {}
}

// ---- Orders Management ----
async function loadOrders() {
    try {
        const res = await API.get('/api/orders/');
        if (!res.ok) return;
        const orders = await res.json();
        document.getElementById('admin-orders-list').innerHTML = orders.map(o => {
            const itemsSummary = o.items ? o.items.map(i => `#${i.product_id}×${i.quantity}`).join(', ') : '-';
            return `
                <tr>
                    <td>#${o.id}</td>
                    <td>User ${o.user_id}</td>
                    <td style="font-size:0.8rem; color:var(--text-muted);">${itemsSummary}</td>
                    <td style="font-weight:600;">${formatPrice(o.total_price)}</td>
                    <td>${statusBadge(o.status)}</td>
                    <td style="font-size:0.8rem; color:var(--text-muted);">${formatDate(o.created_at)}</td>
                    <td>
                        <select class="form-input" style="padding:4px 8px; font-size:0.75rem; width:auto;" onchange="updateOrderStatus(${o.id}, this.value)">
                            <option value="">-- Đổi --</option>
                            <option value="PENDING">PENDING</option>
                            <option value="PAID_AND_PROCESSING">PAID</option>
                            <option value="PAYMENT_FAILED">FAILED</option>
                            <option value="COMPLETED">COMPLETED</option>
                            <option value="CANCELLED">CANCELLED</option>
                        </select>
                        ${o.status === 'PENDING' ? `<button class="btn-primary mt-1" style="font-size:0.7rem; padding:4px 8px;" onclick="simulatePaymentSuccess(${o.id})">Giả lập Thanh Toán</button>` : ''}
                    </td>
                </tr>`;
        }).join('') || '<tr><td colspan="7" class="text-center text-muted">Chưa có đơn hàng</td></tr>';
    } catch (e) {
        console.error('Load orders error:', e);
    }
}

async function updateOrderStatus(orderId, newStatus) {
    if (!newStatus) return;
    try {
        const res = await API.put(`/api/orders/${orderId}/status`, { status: newStatus });
        if (res.ok) {
            showToast(`Đơn #${orderId} → ${newStatus}`);
            loadOrders();
        }
    } catch {}
}

async function simulatePaymentSuccess(orderId) {
    if (!confirm('Giả lập thanh toán thành công cho đơn #' + orderId + '?')) return;
    try {
        // Change order status to PAID_AND_PROCESSING
        const res = await API.put(`/api/orders/${orderId}/status`, { status: 'PAID_AND_PROCESSING' });
        if (res.ok) {
            showToast('Đã giả lập thanh toán thành công!');
            // Ideally, we would also update payment-service and create shipping record here.
            // Since order-service automatically created a shipping record when PAID_AND_PROCESSING was set during create, 
            // if it was PENDING it might not have. For this assignment, we will just update the order status.
            loadOrders();
        }
    } catch {}
}

// ---- Users Management ----
async function loadUsers() {
    try {
        const res = await API.get('/api/users/');
        if (!res.ok) return;
        const users = await res.json();
        document.getElementById('admin-users-list').innerHTML = users.map(u => {
            const roleBadge = u.role === 'admin'
                ? `<span style="background:rgba(168,85,247,0.15); color:var(--accent); padding:3px 10px; border-radius:20px; font-size:0.75rem; font-weight:600;">Admin</span>`
                : u.role === 'staff'
                    ? `<span style="background:rgba(59,130,246,0.15); color:var(--info); padding:3px 10px; border-radius:20px; font-size:0.75rem; font-weight:600;">Staff</span>`
                    : `<span style="background:rgba(255,255,255,0.05); color:var(--text-muted); padding:3px 10px; border-radius:20px; font-size:0.75rem; font-weight:600;">Customer</span>`;
            return `
                <tr>
                    <td>${u.id}</td>
                    <td style="font-weight:600;">${u.username}</td>
                    <td>${u.name || '-'}</td>
                    <td style="font-size:0.8rem; color:var(--text-muted);">${u.email || '-'}</td>
                    <td>${roleBadge}</td>
                    <td>
                        <select class="form-input" style="padding:4px 8px; font-size:0.75rem; width:auto;" onchange="updateUserRole(${u.id}, this.value)">
                            <option value="">-- Đổi role --</option>
                            <option value="admin">Admin</option>
                            <option value="staff">Staff</option>
                            <option value="customer">Customer</option>
                        </select>
                    </td>
                </tr>`;
        }).join('') || '<tr><td colspan="6" class="text-center text-muted">Chưa có user</td></tr>';
    } catch (e) {
        console.error('Load users error:', e);
    }
}

async function updateUserRole(userId, newRole) {
    if (!newRole) return;
    try {
        const res = await API.put(`/api/users/${userId}/role`, { role: newRole });
        if (res.ok) {
            showToast(`User #${userId} → ${newRole}`);
            loadUsers();
        }
    } catch {}
}

// ---- Shipping Management ----
async function loadShipping() {
    try {
        const res = await API.get('/api/shipping/');
        if (!res.ok) return;
        const shipments = await res.json();
        document.getElementById('admin-shipping-list').innerHTML = shipments.map(s => {
            // Determine next action button
            let actionBtn = '';
            if (s.status === 'Processing') {
                actionBtn = `<button class="btn-primary" style="font-size:0.7rem; padding:4px 10px;" onclick="updateShipStatus(${s.order_id}, 'Shipping')"><ion-icon name="car-outline"></ion-icon> Bắt đầu giao</button>`;
            } else if (s.status === 'Shipping') {
                actionBtn = `<button class="btn-primary" style="font-size:0.7rem; padding:4px 10px; background:var(--success); border-color:var(--success);" onclick="updateShipStatus(${s.order_id}, 'Delivered')"><ion-icon name="checkmark-circle-outline"></ion-icon> Đã giao</button>`;
            } else if (s.status === 'Delivered') {
                actionBtn = `<span style="font-size:0.75rem; color:var(--success);">✓ Hoàn thành</span>`;
            }
            return `
            <tr>
                <td>#${s.id}</td>
                <td>Order #${s.order_id}</td>
                <td style="font-size:0.85rem;">${s.address}</td>
                <td>${statusBadge(s.status)}</td>
                <td style="font-size:0.8rem; color:var(--text-muted);">${formatDate(s.created_at)}</td>
                <td>
                    ${actionBtn}
                </td>
            </tr>`;
        }).join('') || '<tr><td colspan="6" class="text-center text-muted">Chưa có shipment</td></tr>';
    } catch (e) {
        console.error('Load shipping error:', e);
    }
}

async function updateShipStatus(orderId, newStatus) {
    if (!newStatus) return;
    try {
        const res = await API.put(`/api/shipping/status?order_id=${orderId}`, { status: newStatus });
        if (res.ok) {
            showToast(`Shipping order #${orderId} → ${newStatus}`);
            loadShipping();
        }
    } catch {}
}

// ---- Payments ----
async function loadPayments() {
    try {
        const res = await API.get('/api/payment/');
        if (!res.ok) return;
        const payments = await res.json();
        document.getElementById('admin-payments-list').innerHTML = payments.map(p => `
            <tr>
                <td>#${p.id}</td>
                <td>Order #${p.order_id}</td>
                <td style="font-weight:600; color:var(--primary);">${formatPrice(p.amount)}</td>
                <td>${statusBadge(p.status)}</td>
                <td style="font-size:0.8rem; color:var(--text-muted);">${formatDate(p.created_at)}</td>
            </tr>
        `).join('') || '<tr><td colspan="5" class="text-center text-muted">Chưa có thanh toán</td></tr>';
    } catch (e) {
        console.error('Load payments error:', e);
    }
}

// ---- Init ----
window.onload = () => {
    const u = Auth.getUser();
    if (u) {
        document.getElementById('admin-name').innerText = u.name || u.username;
        applyRBAC(u);
    } else {
        window.location.href = 'index.html';
    }
};
