let currentUser = JSON.parse(localStorage.getItem('ecom_user')) || null;
let currentToken = localStorage.getItem('ecom_token') || null;

function getUserId() {
    return currentUser ? currentUser.id : null;
}

let cart = JSON.parse(localStorage.getItem('ecom_cart')) || [];
let products = JSON.parse(localStorage.getItem('ecom_products')) || [];

const fallbackBestSellers = [
    { id: 1, name: "MacBook Pro M3", price: 1999.0 },
    { id: 2, name: "iPhone 15 Pro", price: 999.0 },
    { id: 7, name: "iPad Air 5", price: 599.0 },
    { id: 6, name: "Logitech MX Master 3S", price: 99.0 }
];

function updateCartBadge() {
    const badge = document.getElementById('cart-badge');
    const totalQty = cart.reduce((sum, item) => sum + item.quantity, 0);
    badge.innerText = totalQty;
}

function renderCartPage() {
    const container = document.getElementById('cart-page-items');
    
    if (cart.length === 0) {
        container.innerHTML = '<p style="color:var(--text-muted); font-style:italic;">Oops, Giỏ hàng của bạn đang trống.</p><a href="index.html" class="btn-primary" style="margin-top:20px;">Đi mua sắm ngay</a>';
        document.getElementById('checkout-btn').disabled = true;
        document.getElementById('ai-cross-sell').style.display = 'none';
        updateOrderSummary();
        return;
    }

    container.innerHTML = '';
    cart.forEach((item, index) => {
        container.innerHTML += `
            <div class="cart-item-row">
                <div style="display:flex; align-items:center; gap:15px;">
                    <div style="background:rgba(0,0,0,0.3); padding:10px; border-radius:8px; font-size:1.5rem;">
                        <ion-icon name="cube-outline"></ion-icon>
                    </div>
                    <div>
                        <h4 style="font-size:1.1rem; margin-bottom:5px;">${item.name}</h4>
                        <span style="color:var(--text-muted);">Số lượng: ${item.quantity}</span>
                    </div>
                </div>
                <div style="display:flex; align-items:center; gap:30px;">
                    <b style="font-size:1.2rem; color:var(--primary)">$${(item.price * item.quantity).toFixed(2)}</b>
                    <button class="btn-remove" onclick="removeCartItem(${index})"><ion-icon name="trash"></ion-icon></button>
                </div>
            </div>
        `;
    });
    
    document.getElementById('checkout-btn').disabled = false;
    updateOrderSummary();
    fetchCartRecommendations();
}

function removeCartItem(index) {
    cart.splice(index, 1);
    localStorage.setItem('ecom_cart', JSON.stringify(cart));
    updateCartBadge();
    renderCartPage();
}

function updateOrderSummary() {
    let totalQty = 0;
    let totalPrice = 0;
    cart.forEach(item => {
        totalQty += item.quantity;
        totalPrice += (item.price * item.quantity);
    });
    
    document.getElementById('summary-qty').innerText = totalQty;
    document.getElementById('summary-subtotal').innerText = '$' + totalPrice.toFixed(2);
    document.getElementById('summary-total').innerText = '$' + totalPrice.toFixed(2);
}

// Fetch cross-sell directly from AI with Fast Timeout
async function fetchCartRecommendations() {
    const aiSection = document.getElementById('ai-cross-sell');
    const aiList = document.getElementById('cart-ai-list');
    
    aiSection.style.display = 'block';
    
    // Add AbortController for super fast timeout (600ms limits)
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 600);
    
    let renderList = [];
    let isFallback = false;
    
    try {
        const uid = getUserId() || 15;
        const res = await fetch(`/api/ai/recommend?user_id=${uid}&limit=4`, { signal: controller.signal });
        clearTimeout(timeoutId);
        
        if(res.ok) {
            const data = await res.json();
            let recs = data.recommendations || [];
            if(recs.length > 0) {
                renderList = recs.map(r => {
                    const realP = products.find(p => p.id === r.product_id);
                    return {
                        id: r.product_id,
                        name: realP ? realP.name : "Sản phẩm công nghệ #" + r.product_id,
                        price: realP ? realP.price : (r.product_id * 5) + 30.0,
                        tag: "🚀 AI Đề xuất"
                    };
                });
            } else {
                isFallback = true;
            }
        } else {
            isFallback = true;
        }
    } catch(err) {
        // If timeout or network error, immediately switch to fallback
        clearTimeout(timeoutId);
        isFallback = true;
    }
    
    if (isFallback) {
        // Render Best Sellers instantly if AI fails or takes too long
        renderList = fallbackBestSellers.map(p => ({
            ...p,
            tag: "🔥 Bán chạy nhất"
        }));
    }
    
    aiList.innerHTML = '';
    renderList.slice(0,4).forEach(item => {
        aiList.innerHTML += `
            <div class="product-card">
                <div class="ai-badge">${item.tag}</div>
                <div class="product-info" style="margin-top:10px;">
                    <h3>${item.name}</h3>
                    <div class="price">$${item.price.toFixed(2)}</div>
                </div>
                <button class="btn-primary" onclick="addCrossSellToCart(${item.id}, '${item.name}', ${item.price})">
                    <ion-icon name="add-circle"></ion-icon> Thêm vào giỏ
                </button>
            </div>
        `;
    });
}

function addCrossSellToCart(id, name, price) {
    const existing = cart.find(x => x.product_id === id);
    if(existing) {
        existing.quantity += 1;
    } else {
        cart.push({ product_id: id, name, price, quantity: 1 });
    }
    localStorage.setItem('ecom_cart', JSON.stringify(cart));
    updateCartBadge();
    renderCartPage();
    showToast("Added to Cart!");
    
    const uid = getUserId();
    if(uid) {
        fetch('/api/ai/behavior', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${currentToken}`
            },
            body: JSON.stringify({ user_id: uid, product_id: id, action: 'add_to_cart' })
        }).catch(e => {});
    }
}

async function processCheckout() {
    if(cart.length === 0) return;
    
    const btn = document.getElementById('checkout-btn');
    btn.innerHTML = '<ion-icon name="sync" class="spin"></ion-icon> Processing...';
    btn.disabled = true;
    
    try {
        const payload = {
            user_id: getUserId() || 15,
            items: cart.map(i => ({ product_id: i.product_id, quantity: i.quantity, price: i.price }))
        };
        
        const res = await fetch('/api/orders/create', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': currentToken ? `Bearer ${currentToken}` : ''
            },
            body: JSON.stringify(payload)
        });
        
        const data = await res.json();
        
        if(res.ok) {
            document.getElementById('placed-order-id').innerText = data.order_id;
            document.getElementById('placed-order-total').innerText = document.getElementById('summary-total').innerText;
            document.getElementById('overlay').classList.add('active');
            
            // Xóa cart
            cart = [];
            localStorage.setItem('ecom_cart', JSON.stringify([]));
            updateCartBadge();
            renderCartPage();
        } else {
            alert("Checkout Failed: " + JSON.stringify(data));
        }
    } catch(err) {
        alert("System error. Cannot reach Gateway.");
    } finally {
        btn.innerHTML = '<ion-icon name="card-outline"></ion-icon> Secure Checkout';
        btn.disabled = false;
    }
}

function completeAndReturn() {
    window.location.href = 'index.html';
}

function showToast(msg) {
    const toast = document.getElementById('toast');
    toast.innerText = msg;
    toast.classList.add('show');
    setTimeout(() => toast.classList.remove('show'), 2000);
}

function updateAuthUI() {
    const greeting = document.getElementById('user-greeting');
    const uName = document.getElementById('user-name');
    if(currentUser && greeting) {
        greeting.style.display = 'inline';
        uName.innerText = currentUser.name;
    }
}

window.onload = () => {
    updateAuthUI();
    updateCartBadge();
    renderCartPage();
};
