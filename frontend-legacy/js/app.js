/**
 * app.js - Trang chủ User Portal
 * Chương 2 & 4: Product listing, Cart, AI Recommendations, Chatbot
 */

let cart = JSON.parse(localStorage.getItem('ecom_cart')) || [];
let products = [];

// ---- Cart Badge ----
function updateMainBadge() {
    const totalQty = cart.reduce((sum, item) => sum + item.quantity, 0);
    const badge = document.getElementById('cart-badge');
    if (badge) badge.innerText = totalQty;
}

// ---- Product Icons ----
function getIconForProduct(name) {
    name = name.toLowerCase();
    if (name.includes('laptop') || name.includes('mac')) return 'laptop-outline';
    if (name.includes('phone') || name.includes('mobile') || name.includes('iphone') || name.includes('samsung') || name.includes('galaxy')) return 'phone-portrait-outline';
    if (name.includes('watch') || name.includes('band')) return 'watch-outline';
    if (name.includes('headphone') || name.includes('ear') || name.includes('airpod') || name.includes('sony')) return 'headset-outline';
    if (name.includes('screen') || name.includes('monitor') || name.includes('lg')) return 'desktop-outline';
    if (name.includes('ipad') || name.includes('tablet')) return 'tablet-portrait-outline';
    if (name.includes('book') || name.includes('sách')) return 'book-outline';
    if (name.includes('áo') || name.includes('quần') || name.includes('giày') || name.includes('fashion')) return 'shirt-outline';
    return 'cube-outline';
}

// ---- Fetch Products ----
async function fetchProducts() {
    try {
        const res = await API.get('/api/products/');
        if (res.ok) {
            products = await res.json();
        }
        if (products.length < 3) {
            products = [
                { id: 1, name: "MacBook Pro M3", price: 1999.0, stock: 10 },
                { id: 2, name: "iPhone 15 Pro", price: 999.0, stock: 25 },
                { id: 3, name: "Sony WH-1000XM5", price: 348.0, stock: 15 },
                { id: 4, name: "Apple Watch Ultra 2", price: 799.0, stock: 8 },
                { id: 5, name: "LG UltraGear 27''", price: 299.0, stock: 12 },
                { id: 6, name: "iPad Air M2", price: 599.0, stock: 20 },
            ];
        }
        localStorage.setItem('ecom_products', JSON.stringify(products));
        renderProducts(products, 'product-grid');
        buildCategoryPills();
    } catch (err) {
        console.error("Failed to fetch products", err);
    }
}

// ---- AI Recommendations (Moved logic mostly to cart.js) ----
async function fetchAIRecommendations() {
    // This is now handled in cart.js, but kept here for compatibility if needed.
    // Return empty or fetch depending on context.
    return [];
}

// ---- Fetch Categories ----
let allCategories = [];
async function loadCategories() {
    const menu = document.getElementById('category-menu');
    if (!menu) return;
    try {
        const res = await API.get('/api/products/categories');
        if (res.ok) {
            allCategories = await res.json();
            menu.innerHTML = '';
            allCategories.forEach(c => {
                menu.innerHTML += `<a href="#products-section" onclick="filterByCategory(${c.id})">${c.name}</a>`;
            });
        }
    } catch (e) {
        console.error("Category fetch error:", e);
    }
}

function buildCategoryPills() {
    const container = document.getElementById('category-pills');
    if (!container || !allCategories.length) return;
    container.innerHTML = '<button class="category-pill active" onclick="filterByCategory(\'all\')">Tất Cả</button>';
    allCategories.forEach(c => {
        container.innerHTML += `<button class="category-pill" onclick="filterByCategory(${c.id})">${c.name}</button>`;
    });
}

function filterByCategory(catId) {
    document.querySelectorAll('.category-pill').forEach(p => p.classList.remove('active'));
    if (event && event.target) event.target.classList.add('active');
    
    const grid = document.getElementById('product-grid');
    grid.innerHTML = '';
    if (catId === 'all') {
        renderProducts(products, 'product-grid');
    } else {
        const filtered = products.filter(p => p.category === catId || p.category_id === catId);
        if (filtered.length > 0) {
            renderProducts(filtered, 'product-grid');
        } else {
            renderProducts(products, 'product-grid');
            showToast('Hiển thị tất cả sản phẩm');
        }
    }
}

// ---- Render Products ----
function renderProducts(items, containerId) {
    const container = document.getElementById(containerId);
    if(!container) return;
    items.forEach(p => {
        const aiBadge = p.isAI ? `<div class="ai-badge"><ion-icon name="analytics"></ion-icon> ${p.source}</div>` : '';
        const stockInfo = p.stock !== undefined ? `<div class="stock">Sẵn sàng: ${p.stock} sản phẩm</div>` : '';
        const escapedName = p.name.replace(/'/g, "\\'");
        const catName = p.category_name || (allCategories.find(c => c.id === p.category)?.name) || '';
        const safeImgUrl = p.image || p.image_url || `https://images.unsplash.com/photo-1600185365483-26d7a4cc7519?ixlib=rb-4.0.3&auto=format&fit=crop&w=600&q=80`;

        container.innerHTML += `
            <div class="product-card" onclick="showProductDetail(${p.id})" style="cursor:pointer;">
                ${aiBadge}
                <div class="product-img">
                    <img src="${safeImgUrl}" alt="${p.name}">
                </div>
                <div class="product-info">
                    ${catName ? `<span class="vendor-name">${catName}</span>` : ''}
                    <h3>${p.name}</h3>
                    ${stockInfo}
                    <div class="price">${formatPrice(p.price)}</div>
                </div>
                <button class="btn-primary" onclick="event.stopPropagation(); addToCart(${p.id}, '${escapedName}', ${p.price})">
                    <ion-icon name="bag-add-outline"></ion-icon> Thêm vào giỏ
                </button>
            </div>
        `;
    });
}

// ---- Product Detail Modal ----
async function showProductDetail(productId) {
    const overlay = document.getElementById('product-detail-overlay');
    const content = document.getElementById('product-detail-content');
    if (!overlay || !content) return;
    
    content.innerHTML = '<div class="mock-loading">Đang tải chi tiết...</div>';
    overlay.classList.add('active');
    
    try {
        const res = await API.get(`/api/products/${productId}/`);
        if (!res.ok) throw new Error('Not found');
        const p = await res.json();
        const safeImgUrl = p.image || p.image_url || `https://images.unsplash.com/photo-1600185365483-26d7a4cc7519?ixlib=rb-4.0.3&auto=format&fit=crop&w=600&q=80`;
        const escapedName = p.name.replace(/'/g, "\\'");
        
        let domainHtml = '';
        if (p.book) {
            domainHtml = `
                <div class="pd-domain">
                    <h4><ion-icon name="book-outline"></ion-icon> Thông tin Sách</h4>
                    <div class="pd-field"><span>Tác giả</span><span>${p.book.author}</span></div>
                    <div class="pd-field"><span>NXB</span><span>${p.book.publisher}</span></div>
                    <div class="pd-field"><span>ISBN</span><span>${p.book.isbn}</span></div>
                </div>`;
        } else if (p.electronics) {
            domainHtml = `
                <div class="pd-domain">
                    <h4><ion-icon name="hardware-chip-outline"></ion-icon> Thông tin Điện tử</h4>
                    <div class="pd-field"><span>Thương hiệu</span><span>${p.electronics.brand}</span></div>
                    <div class="pd-field"><span>Bảo hành</span><span>${p.electronics.warranty} tháng</span></div>
                </div>`;
        } else if (p.fashion) {
            domainHtml = `
                <div class="pd-domain">
                    <h4><ion-icon name="shirt-outline"></ion-icon> Thông tin Thời trang</h4>
                    <div class="pd-field"><span>Kích cỡ</span><span>${p.fashion.size}</span></div>
                    <div class="pd-field"><span>Màu sắc</span><span>${p.fashion.color}</span></div>
                </div>`;
        }
        
        content.innerHTML = `
            <div class="pd-header">
                <div class="pd-img"><img src="${safeImgUrl}" alt="${p.name}"></div>
                <div class="pd-info">
                    <div class="pd-category">${p.category_name || 'Sản phẩm'}</div>
                    <h2>${p.name}</h2>
                    <div class="pd-price">${formatPrice(p.price)}</div>
                    <div class="pd-stock">Còn lại: ${p.stock} sản phẩm</div>
                    <button class="btn-primary w-100" onclick="addToCart(${p.id}, '${escapedName}', ${p.price}); closeProductDetail();">
                        <ion-icon name="bag-add-outline"></ion-icon> Thêm vào giỏ hàng
                    </button>
                </div>
            </div>
            ${domainHtml}
            
            <!-- Reviews Area (Review Service) -->
            <div class="reviews-section" style="margin-top: 24px; padding-top: 24px; border-top: 1px solid var(--glass-border);">
                <h3 style="font-size: 1.1rem; margin-bottom: 16px;"><ion-icon name="star-outline" style="color:var(--primary); vertical-align:middle;"></ion-icon> Đánh Giá & Nhận Xét</h3>
                <div id="reviews-summary" style="display:flex; gap:30px; align-items:center; margin-bottom:20px; background:rgba(255,255,255,0.02); padding:16px; border-radius:10px; border:1px solid var(--glass-border);">
                    Đang tải đánh giá...
                </div>
                
                <!-- Gửi đánh giá mới -->
                <div id="new-review-form" style="margin-bottom:24px; background:rgba(255,255,255,0.03); padding:16px; border-radius:10px; border:1px solid var(--glass-border);">
                    <h4 style="font-size:0.9rem; margin-bottom:12px;">Đánh giá của bạn về sản phẩm này</h4>
                    <div style="display:flex; gap:8px; font-size:1.5rem; color:#fbbf24; cursor:pointer; margin-bottom:12px;" id="star-selector">
                        <ion-icon name="star" data-val="1" onclick="selectStar(1)"></ion-icon>
                        <ion-icon name="star" data-val="2" onclick="selectStar(2)"></ion-icon>
                        <ion-icon name="star" data-val="3" onclick="selectStar(3)"></ion-icon>
                        <ion-icon name="star" data-val="4" onclick="selectStar(4)"></ion-icon>
                        <ion-icon name="star" data-val="5" onclick="selectStar(5)"></ion-icon>
                    </div>
                    <textarea id="new-review-comment" class="form-input" style="height:70px; margin-bottom:12px;" placeholder="Hãy chia sẻ cảm nhận của bạn về sản phẩm..."></textarea>
                    <button class="btn-primary btn-sm" onclick="submitReview(${p.id})">Gửi nhận xét</button>
                </div>
                
                <div id="reviews-list">
                    Đang tải danh sách bình luận...
                </div>
            </div>
        `;
        
        // Load reviews dynamically
        loadReviews(p.id);
        
    } catch (e) {
        content.innerHTML = '<div class="empty-state">Không tìm thấy sản phẩm.</div>';
    }
}

function closeProductDetail() {
    document.getElementById('product-detail-overlay')?.classList.remove('active');
}

// ---- Reviews Section Logic ----
let selectedStarRating = 5;
function selectStar(val) {
    selectedStarRating = val;
    const stars = document.querySelectorAll('#star-selector ion-icon');
    stars.forEach((s, idx) => {
        if (idx < val) {
            s.name = 'star';
            s.style.color = '#fbbf24';
        } else {
            s.name = 'star-outline';
            s.style.color = '#94a3b8';
        }
    });
}

async function submitReview(productId) {
    if (!Auth.isLoggedIn()) {
        showToast('Vui lòng đăng nhập để đánh giá!', 'error');
        return;
    }
    const comment = document.getElementById('new-review-comment').value.trim();
    const rating = selectedStarRating;
    
    try {
        const res = await API.post('/api/reviews/', {
            product_id: productId,
            rating: rating,
            comment: comment
        });
        if (res.ok) {
            showToast('Cảm ơn bạn đã đánh giá sản phẩm!');
            document.getElementById('new-review-comment').value = '';
            selectStar(5);
            loadReviews(productId);
        } else {
            const data = await res.json();
            showToast(data.detail || 'Không thể gửi đánh giá', 'error');
        }
    } catch (err) {
        showToast('Lỗi kết nối Review Service', 'error');
    }
}

async function loadReviews(productId) {
    const summaryContainer = document.getElementById('reviews-summary');
    const listContainer = document.getElementById('reviews-list');
    if (!summaryContainer || !listContainer) return;
    
    try {
        // 1. Fetch Summary
        const sumRes = await API.get(`/api/reviews/product/${productId}/summary`);
        if (sumRes.ok) {
            const sumData = await sumRes.json();
            const starsHtml = '★'.repeat(Math.round(sumData.avg_rating)) + '☆'.repeat(5 - Math.round(sumData.avg_rating));
            summaryContainer.innerHTML = `
                <div style="text-align:center; min-width:80px; border-right:1px solid var(--glass-border); padding-right:24px;">
                    <div style="font-size:2.5rem; font-weight:800; color:var(--primary); line-height:1;">${sumData.avg_rating || 0}</div>
                    <div style="color:#fbbf24; font-size:1.1rem; margin:6px 0;">${starsHtml}</div>
                    <div style="font-size:0.75rem; color:var(--text-muted);">${sumData.total_reviews || 0} nhận xét</div>
                </div>
                <div style="flex:1; display:flex; flex-direction:column; gap:4px; font-size:0.75rem;">
                    ${[5,4,3,2,1].map(star => {
                        const count = sumData.distribution ? (sumData.distribution[star] || 0) : 0;
                        const pct = sumData.total_reviews ? (count / sumData.total_reviews * 100) : 0;
                        return `
                            <div style="display:flex; align-items:center; gap:8px;">
                                <span style="width:35px; color:var(--text-muted);">${star} sao</span>
                                <div style="flex:1; height:6px; background:rgba(255,255,255,0.05); border-radius:3px; overflow:hidden;">
                                    <div style="width:${pct}%; height:100%; background:var(--primary);"></div>
                                </div>
                                <span style="width:20px; text-align:right; color:var(--text-muted);">${count}</span>
                            </div>`;
                    }).join('')}
                </div>
            `;
        } else {
            summaryContainer.innerHTML = 'Chưa có thông tin đánh giá.';
        }
        
        // 2. Fetch Review List
        const listRes = await API.get(`/api/reviews/product/${productId}/`);
        if (listRes.ok) {
            const reviews = await listRes.json();
            listContainer.innerHTML = '';
            if (reviews.length === 0) {
                listContainer.innerHTML = '<p style="color:var(--text-muted); font-style:italic; font-size:0.85rem;">Chưa có nhận xét nào cho mặt hàng này.</p>';
                return;
            }
            reviews.forEach(r => {
                const dateStr = formatDate(r.created_at || new Date());
                const rStars = '★'.repeat(r.rating) + '☆'.repeat(5 - r.rating);
                listContainer.innerHTML += `
                    <div class="review-item" style="border-bottom:1px solid rgba(255,255,255,0.03); padding:12px 0;">
                        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
                            <b style="font-size:0.85rem; color:var(--primary);">${r.username}</b>
                            <span style="font-size:0.7rem; color:var(--text-muted);">${dateStr}</span>
                        </div>
                        <div style="color:#fbbf24; font-size:0.75rem; margin-bottom:6px;">${rStars}</div>
                        <p style="font-size:0.85rem; color:var(--text-secondary); line-height:1.4;">${r.comment || 'Khách hàng không để lại nhận xét chữ.'}</p>
                    </div>
                `;
            });
        } else {
            listContainer.innerHTML = 'Không thể tải bình luận.';
        }
    } catch (err) {
        summaryContainer.innerHTML = 'Không có kết nối Review Service.';
        listContainer.innerHTML = 'Chưa có nhận xét.';
    }
}

// ---- Add to Cart ----
function addToCart(id, name, price) {
    const existing = cart.find(x => x.product_id === id);
    if (existing) {
        existing.quantity += 1;
    } else {
        cart.push({ product_id: id, name, price, quantity: 1 });
    }
    localStorage.setItem('ecom_cart', JSON.stringify(cart));
    updateMainBadge();
    showToast("Đã thêm vào giỏ hàng!");

    // Track behavior for AI
    const uid = Auth.getUserId();
    if (uid) {
        API.post('/api/ai/behavior', { user_id: uid, product_id: id, action: 'add_to_cart' })
            .catch(() => {});
    }
}

function scrollToProducts() {
    document.getElementById('products-section').scrollIntoView({ behavior: 'smooth' });
}

// ---- Chatbot ----
function toggleChat() {
    const w = document.getElementById('chat-widget');
    const icon = document.getElementById('chat-toggle-icon');
    if (w.classList.contains('closed')) {
        w.classList.remove('closed');
        icon.name = 'chevron-down-outline';
    } else {
        w.classList.add('closed');
        icon.name = 'chevron-up-outline';
    }
}

function handleChatKeyPress(e) {
    if (e.key === 'Enter') sendChatMessage();
}

async function sendChatMessage() {
    const input = document.getElementById('chat-input');
    const msg = input.value.trim();
    if (!msg) return;

    appendMessage(msg, 'user-message');
    input.value = '';

    const loadingId = 'loading-' + Date.now();
    appendMessage('<ion-icon name="sync" class="spin"></ion-icon> Đang phân tích NLP và tra cứu RAG...', 'ai-message', loadingId);

    try {
        const uid = Auth.getUserId() || 15;
        const res = await API.post('/api/ai/chatbot', { message: msg, user_id: uid });
        const data = await res.json();
        document.getElementById(loadingId)?.remove();

        let replyHtml = data.response.replace(/\n/g, '<br/>');
        if (data.retrieved_products && data.retrieved_products.length > 0) {
            replyHtml += '<div style="margin-top:8px;">';
            data.retrieved_products.forEach(p => {
                replyHtml += `
                    <div class="chat-product-card">
                        <b>${p.name}</b>
                        <span>Giá: ${p.price ? formatPrice(p.price) : 'Liên hệ'}</span>
                        <button onclick="addToCart(${p.product_id}, '${p.name}', ${p.price || 0})">Thêm giỏ</button>
                    </div>`;
            });
            replyHtml += '</div>';
        }
        appendMessage(replyHtml, 'ai-message');
    } catch {
        document.getElementById(loadingId)?.remove();
        appendMessage("Xin lỗi, hệ thống AI đang bận. Vui lòng thử lại.", 'ai-message');
    }
}

function appendMessage(html, className, id = null) {
    const body = document.getElementById('chat-body');
    const div = document.createElement('div');
    div.className = 'message ' + className;
    div.innerHTML = html;
    if (id) div.id = id;
    body.appendChild(div);
    body.scrollTop = body.scrollHeight;
}

// ---- Auth UI ----
function showLoginModal() { document.getElementById('login-modal').classList.add('active'); }
function closeLoginModal() { document.getElementById('login-modal').classList.remove('active'); }
function showRegisterModal() { document.getElementById('register-modal').classList.add('active'); }
function closeRegisterModal() { document.getElementById('register-modal').classList.remove('active'); }
function showProfileModal() { document.getElementById('profile-modal').classList.add('active'); loadProfile(); }
function closeProfileModal() { document.getElementById('profile-modal').classList.remove('active'); }
function closeModal() { document.getElementById('overlay').classList.remove('active'); }

async function processLogin() {
    const un = document.getElementById('login-username').value.trim();
    const pw = document.getElementById('login-password').value.trim();
    const err = document.getElementById('login-error');
    const btn = document.getElementById('submit-login-btn');

    if (!un || !pw) { err.innerText = "Vui lòng nhập Username và Password"; err.style.display = 'block'; return; }
    btn.innerText = "Đang xử lý..."; btn.disabled = true;

    try {
        const res = await API.post('/api/users/auth/login', { username: un, password: pw });
        const data = await res.json();
        if (res.ok) {
            Auth.setAuth(data.access_token, data.user);
            closeLoginModal();
            updateAuthUI();
            showToast(`Chào mừng ${data.user.name}!`);
            // fetchAIRecommendations();
        } else {
            err.innerText = data.detail || "Sai tài khoản hoặc mật khẩu";
            err.style.display = 'block';
        }
    } catch {
        err.innerText = "Lỗi kết nối server"; err.style.display = 'block';
    } finally {
        btn.innerText = "Đăng nhập"; btn.disabled = false;
    }
}

function logout() {
    Auth.logout();
    updateAuthUI();
    showToast("Đã đăng xuất");
}

function updateAuthUI() {
    const user = Auth.getUser();
    const greeting = document.getElementById('user-greeting');
    const loginBtn = document.getElementById('login-btn');
    const regBtn = document.getElementById('register-btn');
    const adminLink = document.getElementById('admin-link');
    const staffLink = document.getElementById('staff-link');
    const uName = document.getElementById('user-name');

    if (user) {
        greeting.style.display = 'inline';
        loginBtn.style.display = 'none';
        if (regBtn) regBtn.style.display = 'none';
        uName.innerText = user.name;
        if (adminLink) adminLink.style.display = (user.role === 'admin') ? 'inline-flex' : 'none';
        if (staffLink) staffLink.style.display = (user.role === 'staff') ? 'inline-flex' : 'none';
    } else {
        greeting.style.display = 'none';
        loginBtn.style.display = 'inline-flex';
        if (regBtn) regBtn.style.display = 'inline-flex';
        if (adminLink) adminLink.style.display = 'none';
        if (staffLink) staffLink.style.display = 'none';
    }
}

async function processRegister() {
    const name = document.getElementById('reg-name').value.trim();
    const un = document.getElementById('reg-username').value.trim();
    const pw = document.getElementById('reg-password').value.trim();
    const err = document.getElementById('register-error');

    if (!un || !pw || !name) { err.innerText = "Nhập đầy đủ thông tin"; err.style.display = 'block'; return; }

    try {
        const res = await API.post('/api/users/auth/register', { username: un, password: pw, name: name });
        if (res.ok) {
            closeRegisterModal();
            showToast("Đăng ký thành công! Hãy đăng nhập.");
            document.getElementById('login-username').value = un;
            document.getElementById('login-password').value = pw;
            setTimeout(showLoginModal, 500);
        } else {
            const data = await res.json();
            err.innerText = data.detail || JSON.stringify(data);
            err.style.display = 'block';
        }
    } catch { err.innerText = "Lỗi server"; err.style.display = 'block'; }
}

async function loadProfile() {
    const token = Auth.getToken();
    if (!token) return;
    document.getElementById('profile-msg').style.display = 'none';
    try {
        const res = await API.get('/api/users/profile/me');
        if (res.ok) {
            const data = await res.json();
            document.getElementById('prof-name').value = data.name || '';
            document.getElementById('prof-phone').value = data.phone || '';
            document.getElementById('prof-address').value = data.address || '';
        }
    } catch {}
}

async function updateProfile() {
    const name = document.getElementById('prof-name').value.trim();
    const phone = document.getElementById('prof-phone').value.trim();
    const addr = document.getElementById('prof-address').value.trim();
    const msg = document.getElementById('profile-msg');

    try {
        const res = await API.put('/api/users/profile/me', { name, phone, address: addr });
        const data = await res.json();
        if (res.ok) {
            msg.style.color = 'var(--success)';
            msg.innerText = "Cập nhật thành công!";
            msg.style.display = 'block';
            const user = Auth.getUser();
            user.name = data.name;
            localStorage.setItem('ecom_user', JSON.stringify(user));
            updateAuthUI();
        } else {
            msg.style.color = 'var(--danger)';
            msg.innerText = data.detail || "Lỗi cập nhật";
            msg.style.display = 'block';
        }
    } catch {
        msg.style.color = 'var(--danger)'; msg.innerText = "Lỗi mạng"; msg.style.display = 'block';
    }
}

// ---- Init ----
window.onload = () => {
    updateAuthUI();
    updateMainBadge();
    loadCategories();
    fetchProducts();
};
