let currentUser = JSON.parse(localStorage.getItem('ecom_user')) || null;
let currentToken = localStorage.getItem('ecom_token') || null;

// Lấy user id thực tế, nếu chưa đăng nhập thì mặc định 0 hoặc null
function getUserId() {
    return currentUser ? currentUser.id : null;
}

let cart = JSON.parse(localStorage.getItem('ecom_cart')) || [];
let products = [];

// Cập nhật số lượng túi trên icon ngay khi khởi động
function updateMainBadge() {
    const totalQty = cart.reduce((sum, item) => sum + item.quantity, 0);
    document.getElementById('cart-badge').innerText = totalQty;
}

// Icons mappings based on product keywords
function getIconForProduct(name) {
    name = name.toLowerCase();
    if(name.includes('laptop') || name.includes('mac')) return 'laptop-outline';
    if(name.includes('phone') || name.includes('mobile')) return 'phone-portrait-outline';
    if(name.includes('watch') || name.includes('band')) return 'watch-outline';
    if(name.includes('headphone') || name.includes('ear') || name.includes('airpod')) return 'headset-outline';
    if(name.includes('screen') || name.includes('monitor')) return 'desktop-outline';
    return 'cube-outline';
}

// Fetch general products
async function fetchProducts() {
    try {
        const res = await fetch('/api/products/');
        
        // Handling fallback if product service is simple mock
        if(res.ok) {
            products = await res.json();
        }
        
        // Enrich data if it only returned simple IDs (as the mock does)
        if(products.length < 5) {
             products = [
                {id: 1, name: "MacBook Pro M3", price: 1999.0},
                {id: 2, name: "iPhone 15 Pro", price: 999.0},
                {id: 3, name: "Sony WH-1000XM5", price: 348.0},
                {id: 4, name: "Apple Watch Ultra 2", price: 799.0},
                {id: 5, name: "LG UltraGear 27''", price: 299.0},
                {id: 6, name: "Logitech MX Master 3S", price: 99.0},
                {id: 7, name: "iPad Air 5", price: 599.0},
                {id: 8, name: "Nintendo Switch OLED", price: 349.0}
            ];
        }

        renderProducts(products, 'product-grid');
        fetchAIRecommendations();
    } catch(err) {
        console.error("Failed to fetch products", err);
    }
}

// Fetch AI recommendations
async function fetchAIRecommendations() {
    const aiGrid = document.getElementById('ai-product-grid');
    try {
        const uid = getUserId() || 15; // fallback to 15 if not logged in for visual demo
        const res = await fetch(`/api/ai/recommend?user_id=${uid}`);
        if(res.ok) {
            const data = await res.json();
            // Expected data: { recommendations: [{product_id: 1, score: 0.9, source: "lstm"}, ...] }
            let aiProducts = data.recommendations.map(r => {
                // Find matching product detail if it exists, else generate dummy
                const realP = products.find(p => p.id === r.product_id);
                return {
                    id: r.product_id,
                    name: realP ? realP.name : "Smart Gadget #" + r.product_id,
                    price: realP ? realP.price : (r.product_id * 10) + 99.0,
                    isAI: true,
                    score: r.score,
                    source: r.source // e.g: "lstm", "graph"
                };
            });
            
            // If AI returned empty (user has no data), generate fallback
            if(aiProducts.length === 0) {
                 aiProducts = [
                    {id: 11, name: "Meta Quest 3 (VR)", price: 499.0, isAI: true, score: 0.99, source: "LSTM & Graph"},
                    {id: 12, name: "Samsung Galaxy S24", price: 899.0, isAI: true, score: 0.85, source: "Graph Network"}
                ];
            }
            
            // Add to global products array so cart functionality works
            products = [...products, ...aiProducts];
            localStorage.setItem('ecom_products', JSON.stringify(products));
            
            aiGrid.innerHTML = ''; // clear loading text
            renderProducts(aiProducts, 'ai-product-grid');
        } else {
            throw new Error("Lỗi gọi API AI");
        }
    } catch(e) {
        console.error("AI Recommendation Error:", e);
        aiGrid.innerHTML = '<span class="mock-loading">Gợi ý AI tạm thời chưa có do đang nạp dữ liệu Model...</span>';
    }
}

function renderProducts(items, containerId) {
    const container = document.getElementById(containerId);
    items.forEach(p => {
        const icon = getIconForProduct(p.name);
        const aiBadge = p.isAI ? `<div class="ai-badge"><ion-icon name="analytics"></ion-icon> Suggested by ${p.source}</div>` : '';
        
        container.innerHTML += `
            <div class="product-card">
                ${aiBadge}
                <div class="product-img">
                    <ion-icon name="${icon}"></ion-icon>
                </div>
                <div class="product-info">
                    <h3>${p.name}</h3>
                    <div class="price">$${p.price.toFixed(2)}</div>
                </div>
                <button class="btn-primary" onclick="addToCart(${p.id}, '${p.name}', ${p.price})">
                    <ion-icon name="cart"></ion-icon> Add to Cart
                </button>
            </div>
        `;
    });
}

function addToCart(id, name, price) {
    const existing = cart.find(x => x.product_id === id);
    if(existing) {
        existing.quantity += 1;
    } else {
        cart.push({ product_id: id, name, price, quantity: 1 });
    }
    
    localStorage.setItem('ecom_cart', JSON.stringify(cart));
    updateMainBadge();
    
    showToast("Added to Cart!");
    
    // Asynchronously notify AI of 'add_to_cart' behavior
    const uid = getUserId();
    if(uid) {
        fetch('/api/ai/behavior', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${currentToken}`
            },
            body: JSON.stringify({
                user_id: uid,
                product_id: id,
                action: 'add_to_cart'
            })
        }).catch(e => console.log('Silently ignoring AI ingest error'));
    }
}

// ---- CHATBOT SECTION ----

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
    if(e.key === 'Enter') {
        sendChatMessage();
    }
}

async function sendChatMessage() {
    const input = document.getElementById('chat-input');
    const msg = input.value.trim();
    if(!msg) return;
    
    appendMessage(msg, 'user-message');
    input.value = '';
    
    // Placeholder loading
    const loadingId = 'loading-' + Date.now();
    appendMessage('<ion-icon name="sync" class="spin"></ion-icon> Đang phân tích NLP và tra cứu RAG VectorDB...', 'ai-message', loadingId);
    
    try {
        const uid = getUserId() || 15;
        const res = await fetch('/api/ai/chatbot', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ message: msg, user_id: uid })
        });
        const data = await res.json();
        
        document.getElementById(loadingId).remove();
        
        let replyHtml = data.response.replace(/\n/g, '<br/>');
        // Check if there are retrieved products to display interactive cards
        if (data.retrieved_products && data.retrieved_products.length > 0) {
            replyHtml += '<div style="margin-top: 10px;">';
            data.retrieved_products.forEach(p => {
                replyHtml += `
                    <div class="chat-product-card">
                        <b>${p.name}</b>
                        <span>Giá: $${p.price ? p.price.toFixed(2) : 'Liên hệ'}</span>
                        <button onclick="addToCart(${p.product_id}, '${p.name}', ${p.price || 0})">Thêm vào giỏ</button>
                    </div>
                `;
            });
            replyHtml += '</div>';
        }
        
        appendMessage(replyHtml, 'ai-message');
        
    } catch(err) {
        document.getElementById(loadingId).remove();
        appendMessage("Xin lỗi, hệ thống AI Gateway đang bận. Vui lòng thử lại sau.", 'ai-message');
    }
}

function appendMessage(htmlContent, className, id=null) {
    const body = document.getElementById('chat-body');
    const msgDiv = document.createElement('div');
    msgDiv.className = 'message ' + className;
    msgDiv.innerHTML = htmlContent;
    if(id) msgDiv.id = id;
    body.appendChild(msgDiv);
    body.scrollTop = body.scrollHeight;
}

// ---- AUTH SECTION ----
function showLoginModal() {
    document.getElementById('login-modal').classList.add('active');
    document.getElementById('login-error').style.display = 'none';
}

function closeLoginModal() {
    document.getElementById('login-modal').classList.remove('active');
}

async function processLogin() {
    const un = document.getElementById('login-username').value.trim();
    const pw = document.getElementById('login-password').value.trim();
    const err = document.getElementById('login-error');
    const btn = document.getElementById('submit-login-btn');
    
    if(!un || !pw) {
        err.innerText = "Vui lòng nhập Username và Password";
        err.style.display = 'block';
        return;
    }
    
    btn.innerText = "Đang đăng nhập...";
    btn.disabled = true;
    
    try {
        const res = await fetch('/api/users/auth/login', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ username: un, password: pw })
        });
        const data = await res.json();
        
        if(res.ok) {
            localStorage.setItem('ecom_token', data.access_token);
            localStorage.setItem('ecom_user', JSON.stringify(data.user));
            currentUser = data.user;
            currentToken = data.access_token;
            
            closeLoginModal();
            updateAuthUI();
            showToast(`Chào mừng ${currentUser.name}!`);
            
            // Reload recommendations based on new user
            fetchAIRecommendations();
        } else {
            err.innerText = data.detail || "Đăng nhập thất bại";
            err.style.display = 'block';
        }
    } catch(e) {
        err.innerText = "Lỗi kết nối User Service Gateway";
        err.style.display = 'block';
    } finally {
        btn.innerText = "Đăng Nhập";
        btn.disabled = false;
    }
}

function logout() {
    localStorage.removeItem('ecom_token');
    localStorage.removeItem('ecom_user');
    currentUser = null;
    currentToken = null;
    updateAuthUI();
    fetchAIRecommendations(); // fallback to generic recommendations
}

function updateAuthUI() {
    const greeting = document.getElementById('user-greeting');
    const loginBtn = document.getElementById('login-btn');
    const regBtn = document.getElementById('register-btn');
    const adminLink = document.getElementById('admin-link');
    const uName = document.getElementById('user-name');
    
    if(currentUser) {
        greeting.style.display = 'inline';
        loginBtn.style.display = 'none';
        if(regBtn) regBtn.style.display = 'none';
        uName.innerText = currentUser.name;
        if(adminLink && currentUser.role === 'admin') {
            adminLink.style.display = 'inline-block';
        } else if (adminLink) {
            adminLink.style.display = 'none';
        }
    } else {
        greeting.style.display = 'none';
        loginBtn.style.display = 'inline-block';
        if(regBtn) regBtn.style.display = 'inline-block';
        if(adminLink) adminLink.style.display = 'none';
    }
}

// REGISTER
function showRegisterModal() {
    document.getElementById('register-modal').classList.add('active');
    document.getElementById('register-error').style.display = 'none';
}
function closeRegisterModal() {
    document.getElementById('register-modal').classList.remove('active');
}

async function processRegister() {
    const name = document.getElementById('reg-name').value.trim();
    const un = document.getElementById('reg-username').value.trim();
    const pw = document.getElementById('reg-password').value.trim();
    const err = document.getElementById('register-error');
    
    if(!un || !pw || !name) {
        err.innerText = "Vui lòng nhập đủ thông tin";
        err.style.display = 'block';
        return;
    }
    
    try {
        const res = await fetch('/api/users/auth/register', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ username: un, password: pw, name: name })
        });
        const data = await res.json();
        
        if(res.ok) {
            closeRegisterModal();
            showToast("Đăng ký thành công! Hãy đăng nhập.");
            // Điền sẵn username vào login modal
            document.getElementById('login-username').value = un;
            document.getElementById('login-password').value = pw;
            setTimeout(showLoginModal, 500);
        } else {
            err.innerText = data.detail || "Đăng ký thất bại";
            err.style.display = 'block';
        }
    } catch(e) {
        err.innerText = "Lỗi Server";
        err.style.display = 'block';
    }
}

// PROFILE
async function showProfileModal() {
    if(!currentToken) return;
    document.getElementById('profile-modal').classList.add('active');
    document.getElementById('profile-msg').style.display = 'none';
    
    // Fetch latest profile
    const res = await fetch('/api/users/profile/me', {
        headers: { 'Authorization': `Bearer ${currentToken}` }
    });
    if(res.ok) {
        const data = await res.json();
        document.getElementById('prof-name').value = data.name || '';
        document.getElementById('prof-phone').value = data.phone || '';
        document.getElementById('prof-address').value = data.address || '';
    }
}
function closeProfileModal() {
    document.getElementById('profile-modal').classList.remove('active');
}

async function updateProfile() {
    const name = document.getElementById('prof-name').value.trim();
    const phone = document.getElementById('prof-phone').value.trim();
    const addr = document.getElementById('prof-address').value.trim();
    const msg = document.getElementById('profile-msg');
    
    try {
        const res = await fetch('/api/users/profile/me', {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${currentToken}`
            },
            body: JSON.stringify({ name: name, phone: phone, address: addr })
        });
        const data = await res.json();
        
        if(res.ok) {
            msg.style.color = '#22c55e';
            msg.innerText = "Cập nhật thành công!";
            msg.style.display = 'block';
            
            // Cập nhật lại local cache
            currentUser.name = data.name;
            localStorage.setItem('ecom_user', JSON.stringify(currentUser));
            updateAuthUI();
        } else {
            msg.style.color = '#ef4444';
            msg.innerText = data.detail || "Lỗi cập nhật";
            msg.style.display = 'block';
        }
    } catch(e) {
        msg.style.color = '#ef4444';
        msg.innerText = "Lỗi mạng";
        msg.style.display = 'block';
    }
}

// TOAST
function showToast(msg) {
    const toast = document.getElementById('toast');
    if(!toast) return;
    toast.innerText = msg;
    toast.classList.add('show');
    setTimeout(() => toast.classList.remove('show'), 2000);
}

// Init
window.onload = () => {
    updateAuthUI();
    updateMainBadge();
    fetchProducts();
    // Default close chat widget
    document.getElementById('chat-widget').classList.add('closed');
};
