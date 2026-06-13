let currentUser = JSON.parse(localStorage.getItem('ecom_user')) || null;
let currentToken = localStorage.getItem('ecom_token') || null;

window.onload = () => {
    if (!currentUser || currentUser.role !== 'admin') {
        alert("Chỉ Admin mới có quyền truy cập trang này!");
        window.location.href = 'index.html';
        return;
    }
    document.getElementById('admin-greeting').innerText = `Hello, ${currentUser.name} (Admin)`;
    fetchAdminProducts();
};

function toggleCategoryFields() {
    const cat = document.getElementById('prod-category').value;
    document.getElementById('fields-book').style.display = (cat === '1') ? 'block' : 'none';
    document.getElementById('fields-electronics').style.display = (cat === '2') ? 'block' : 'none';
    document.getElementById('fields-fashion').style.display = (cat === '3') ? 'block' : 'none';
}

async function fetchAdminProducts() {
    try {
        const res = await fetch('/api/products/');
        if (res.ok) {
            const data = await res.json();
            renderAdminProducts(data);
        }
    } catch (e) {
        console.error("Failed to load products");
    }
}

function renderAdminProducts(products) {
    const tbody = document.getElementById('admin-product-list');
    tbody.innerHTML = '';
    products.forEach(p => {
        const tr = document.createElement('tr');
        tr.style.borderBottom = '1px solid rgba(255,255,255,0.1)';
        
        let imgHtml = p.image ? `<img src="${p.image}" style="width:50px; height:50px; object-fit:cover; border-radius:8px;">` : 'No Image';
        
        tr.innerHTML = `
            <td style="padding: 10px;">${imgHtml}</td>
            <td style="padding: 10px;">${p.name}</td>
            <td style="padding: 10px;">${p.stock}</td>
            <td style="padding: 10px; color:var(--primary); font-weight:bold;">$${p.price}</td>
            <td style="padding: 10px;">
                <button onclick="deleteProduct(${p.id})" style="background:#ef4444; color:white; border:none; padding:5px 10px; border-radius:5px; cursor:pointer;">
                    <ion-icon name="trash"></ion-icon> Xóa
                </button>
            </td>
        `;
        tbody.appendChild(tr);
    });
}

async function addProduct() {
    const name = document.getElementById('prod-name').value.trim();
    const price = parseFloat(document.getElementById('prod-price').value);
    const stock = parseInt(document.getElementById('prod-stock').value);
    const category_id = parseInt(document.getElementById('prod-category').value);
    let image = document.getElementById('prod-image').value.trim();
    const msg = document.getElementById('admin-msg');

    if (!name || isNaN(price) || isNaN(stock)) {
        msg.innerText = "Vui lòng nhập tên, giá và số lượng hợp lệ";
        msg.style.color = "#ef4444";
        msg.style.display = "block";
        return;
    }

    if (!image) {
        image = "https://images.unsplash.com/photo-1505740420928-5e560c06d30e"; 
    }

    const payload = {
        name: name,
        price: price,
        stock: stock,
        category_id: category_id,
        image: image
    };

    if(category_id === 1) {
        payload.author = document.getElementById('book-author').value;
        payload.publisher = document.getElementById('book-publisher').value;
        payload.isbn = document.getElementById('book-isbn').value;
    } else if(category_id === 2) {
        payload.brand = document.getElementById('elec-brand').value;
        payload.warranty = parseInt(document.getElementById('elec-warranty').value) || 0;
    } else if(category_id === 3) {
        payload.size = document.getElementById('fash-size').value;
        payload.color = document.getElementById('fash-color').value;
    }

    try {
        const res = await fetch('/api/products/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${currentToken}`
            },
            body: JSON.stringify(payload)
        });

        if (res.ok) {
            msg.innerText = "Thêm sản phẩm thành công!";
            msg.style.color = "#22c55e";
            msg.style.display = "block";
            
            // Clear form
            document.getElementById('prod-name').value = '';
            document.getElementById('prod-price').value = '';
            document.getElementById('prod-stock').value = '';
            document.getElementById('prod-image').value = '';
            
            // Reload list
            fetchAdminProducts();
        } else {
            msg.innerText = "Lỗi khi thêm sản phẩm";
            msg.style.color = "#ef4444";
            msg.style.display = "block";
        }
    } catch(e) {
        msg.innerText = "Lỗi kết nối";
        msg.style.color = "#ef4444";
        msg.style.display = "block";
    }
}

async function deleteProduct(id) {
    if (!confirm("Bạn có chắc chắn muốn xóa sản phẩm này?")) return;

    try {
        const res = await fetch(`/api/products/${id}/`, {
            method: 'DELETE',
            headers: {
                'Authorization': `Bearer ${currentToken}`
            }
        });

        if (res.ok) {
            alert("Xóa thành công!");
            fetchAdminProducts(); // Reload danh sách
        } else {
            alert("Lỗi khi xóa sản phẩm");
        }
    } catch (e) {
        alert("Lỗi kết nối");
    }
}
