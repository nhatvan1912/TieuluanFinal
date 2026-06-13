"use client";
import { useEffect, useState } from "react";
import { useAuth } from "@/context/AuthContext";
import { fetchApi } from "@/utils/api";

interface Category {
  id: number;
  name: string;
}

export default function AdminPage() {
  const { user, isLoading: authLoading, token, logout } = useAuth();

  // Navigation state
  const [activeTab, setActiveTab] = useState("overview");

  // Data states
  const [stats, setStats] = useState<any>(null);
  const [products, setProducts] = useState<any[]>([]);
  const [vouchers, setVouchers] = useState<any[]>([]);
  const [orders, setOrders] = useState<any[]>([]);
  const [shipments, setShipments] = useState<any[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [loadingData, setLoadingData] = useState(false);

  // Modals & Details states
  const [showProductModal, setShowProductModal] = useState(false);
  const [editingProduct, setEditingProduct] = useState<any>(null);
  const [showVoucherModal, setShowVoucherModal] = useState(false);
  const [editingVoucher, setEditingVoucher] = useState<any>(null);
  const [selectedOrder, setSelectedOrder] = useState<any>(null);

  // Form states for Product
  const [productForm, setProductForm] = useState({
    name: "",
    description: "",
    price: "",
    stock: "",
    category_id: "",
    image: "",
    // Category-specific fields
    author: "",
    publisher: "",
    isbn: "",
    brand: "",
    warranty: "",
    size: "",
    color: ""
  });

  // Form states for Voucher
  const [voucherForm, setVoucherForm] = useState({
    code: "",
    description: "",
    discount_type: "percentage",
    discount_value: "",
    min_order_amount: "",
    max_discount: "",
    usage_limit: "100",
    max_per_user: "1",
    valid_from: "",
    valid_to: "",
    is_active: true
  });

  // Simulation loading
  const [simulatingOrderId, setSimulatingOrderId] = useState<number | null>(null);

  // Load all dashboard data
  const loadDashboardData = async () => {
    if (!user?.is_vendor || !token) return;
    setLoadingData(true);
    try {
      // 1. Fetch Stats
      const statsData = await fetchApi("/orders/stats");
      setStats(statsData);

      // 2. Fetch Products
      const productsData: any = await fetchApi(`/products/?vendor_id=${user.id}`, { requireAuth: false });
      setProducts(Array.isArray(productsData) ? productsData : (productsData.results || []));

      // 3. Fetch Vouchers
      const vouchersData: any = await fetchApi("/vouchers/");
      setVouchers(Array.isArray(vouchersData) ? vouchersData : []);

      // 4. Fetch Sub-Orders
      const ordersData: any = await fetchApi("/orders/?show_subs=true");
      setOrders(Array.isArray(ordersData) ? ordersData : []);

      // 5. Fetch Shipments
      const shipmentsData: any = await fetchApi(`/shipping/?vendor_id=${user.id}`);
      setShipments(Array.isArray(shipmentsData) ? shipmentsData : []);

      // 6. Fetch Categories for forms
      const categoriesData: any = await fetchApi("/products/categories", { requireAuth: false });
      setCategories(Array.isArray(categoriesData) ? categoriesData : []);
    } catch (err: any) {
      console.error("Lỗi khi tải dữ liệu dashboard:", err);
      window.dispatchEvent(new CustomEvent("toast", {
        detail: { type: "error", message: err.message || "Lỗi tải thông tin bán hàng" }
      }));
    } finally {
      setLoadingData(false);
    }
  };

  useEffect(() => {
    if (user?.is_vendor) {
      loadDashboardData();
    }
  }, [user, token]);

  if (authLoading) return <div style={{ padding: "80px", textAlign: "center" }}>Đang tải thông tin...</div>;

  if (!user?.is_vendor) return (
    <div style={{ padding: "80px", textAlign: "center" }}>
      <h3>Bạn không có quyền truy cập trang này. Chỉ dành cho người bán (Artisan/Vendor).</h3>
    </div>
  );

  // --- Product CRUD Actions ---
  const handleOpenProductCreate = () => {
    setEditingProduct(null);
    setProductForm({
      name: "",
      description: "",
      price: "",
      stock: "",
      category_id: categories[0]?.id ? String(categories[0].id) : "",
      image: "",
      author: "",
      publisher: "",
      isbn: "",
      brand: "",
      warranty: "",
      size: "",
      color: ""
    });
    setShowProductModal(true);
  };

  const handleOpenProductEdit = (p: any) => {
    setEditingProduct(p);
    setProductForm({
      name: p.name,
      description: p.description || "",
      price: String(p.price),
      stock: String(p.stock),
      category_id: String(p.category?.id || p.category_id || ""),
      image: p.image_url || p.image || "",
      author: p.book?.author || "",
      publisher: p.book?.publisher || "",
      isbn: p.book?.isbn || "",
      brand: p.electronics?.brand || "",
      warranty: String(p.electronics?.warranty || ""),
      size: p.fashion?.size || "",
      color: p.fashion?.color || ""
    });
    setShowProductModal(true);
  };

  const handleSaveProduct = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const payload: any = {
        name: productForm.name,
        description: productForm.description,
        price: Number(productForm.price),
        stock: Number(productForm.stock),
        category_id: Number(productForm.category_id),
        vendor_id: user.id,
        image: productForm.image
      };

      // Get category name to include category-specific details
      const selectedCat = categories.find(c => c.id === Number(productForm.category_id));
      const catName = selectedCat?.name.toLowerCase() || "";

      if (catName === "book") {
        payload.author = productForm.author;
        payload.publisher = productForm.publisher;
        payload.isbn = productForm.isbn;
      } else if (catName === "electronics") {
        payload.brand = productForm.brand;
        payload.warranty = Number(productForm.warranty) || 0;
      } else if (catName === "fashion") {
        payload.size = productForm.size;
        payload.color = productForm.color;
      }

      if (editingProduct) {
        await fetchApi(`/products/${editingProduct.id}/`, {
          method: "PUT",
          body: payload
        });
        window.dispatchEvent(new CustomEvent("toast", { detail: { type: "success", message: "Cập nhật sản phẩm thành công" } }));
      } else {
        await fetchApi("/products/", {
          method: "POST",
          body: payload
        });
        window.dispatchEvent(new CustomEvent("toast", { detail: { type: "success", message: "Thêm sản phẩm thành công" } }));
      }
      setShowProductModal(false);
      loadDashboardData();
    } catch (err: any) {
      window.dispatchEvent(new CustomEvent("toast", { detail: { type: "error", message: err.message || "Lỗi lưu sản phẩm" } }));
    }
  };

  const handleDeleteProduct = async (productId: number) => {
    if (!confirm("Bạn có chắc chắn muốn ngừng kích hoạt sản phẩm này?")) return;
    try {
      await fetchApi(`/products/${productId}/`, {
        method: "DELETE"
      });
      window.dispatchEvent(new CustomEvent("toast", { detail: { type: "success", message: "Đã ẩn sản phẩm" } }));
      loadDashboardData();
    } catch (err: any) {
      window.dispatchEvent(new CustomEvent("toast", { detail: { type: "error", message: err.message || "Lỗi xóa sản phẩm" } }));
    }
  };

  // --- Voucher CRUD Actions ---
  const handleOpenVoucherCreate = () => {
    setEditingVoucher(null);
    setVoucherForm({
      code: "",
      description: "",
      discount_type: "percentage",
      discount_value: "",
      min_order_amount: "0",
      max_discount: "",
      usage_limit: "100",
      max_per_user: "1",
      valid_from: new Date().toISOString().substring(0, 16),
      valid_to: new Date(Date.now() + 7 * 24 * 3600 * 1000).toISOString().substring(0, 16),
      is_active: true
    });
    setShowVoucherModal(true);
  };

  const handleOpenVoucherEdit = (v: any) => {
    setEditingVoucher(v);
    setVoucherForm({
      code: v.code,
      description: v.description || "",
      discount_type: v.discount_type,
      discount_value: String(v.discount_value),
      min_order_amount: String(v.min_order_amount),
      max_discount: v.max_discount ? String(v.max_discount) : "",
      usage_limit: String(v.usage_limit),
      max_per_user: String(v.max_per_user),
      valid_from: new Date(v.valid_from).toISOString().substring(0, 16),
      valid_to: new Date(v.valid_to).toISOString().substring(0, 16),
      is_active: v.is_active
    });
    setShowVoucherModal(true);
  };

  const handleSaveVoucher = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const payload: any = {
        code: voucherForm.code.toUpperCase().trim(),
        description: voucherForm.description,
        discount_type: voucherForm.discount_type,
        discount_value: Number(voucherForm.discount_value),
        min_order_amount: Number(voucherForm.min_order_amount),
        max_discount: voucherForm.max_discount ? Number(voucherForm.max_discount) : null,
        usage_limit: Number(voucherForm.usage_limit),
        max_per_user: Number(voucherForm.max_per_user),
        valid_from: new Date(voucherForm.valid_from).toISOString(),
        valid_to: new Date(voucherForm.valid_to).toISOString(),
        is_active: voucherForm.is_active,
        vendor_id: user.id
      };

      if (editingVoucher) {
        await fetchApi(`/vouchers/${editingVoucher.id}/`, {
          method: "PUT",
          body: payload
        });
        window.dispatchEvent(new CustomEvent("toast", { detail: { type: "success", message: "Cập nhật voucher thành công" } }));
      } else {
        await fetchApi("/vouchers/create", {
          method: "POST",
          body: payload
        });
        window.dispatchEvent(new CustomEvent("toast", { detail: { type: "success", message: "Tạo voucher mới thành công" } }));
      }
      setShowVoucherModal(false);
      loadDashboardData();
    } catch (err: any) {
      window.dispatchEvent(new CustomEvent("toast", { detail: { type: "error", message: err.message || "Lỗi lưu voucher" } }));
    }
  };

  const handleDeleteVoucher = async (voucherId: number) => {
    if (!confirm("Bạn có muốn vô hiệu hóa voucher này?")) return;
    try {
      await fetchApi(`/vouchers/${voucherId}/`, {
        method: "DELETE"
      });
      window.dispatchEvent(new CustomEvent("toast", { detail: { type: "success", message: "Đã vô hiệu hóa voucher" } }));
      loadDashboardData();
    } catch (err: any) {
      window.dispatchEvent(new CustomEvent("toast", { detail: { type: "error", message: err.message || "Lỗi xóa voucher" } }));
    }
  };

  // --- Order Actions ---
  const handleUpdateOrderStatus = async (orderId: number, statusStr: string) => {
    try {
      await fetchApi(`/orders/${orderId}/status`, {
        method: "PUT",
        body: { status: statusStr }
      });
      window.dispatchEvent(new CustomEvent("toast", { detail: { type: "success", message: "Đã cập nhật trạng thái đơn hàng" } }));
      if (selectedOrder && selectedOrder.id === orderId) {
        const updatedOrder = await fetchApi(`/orders/${orderId}/`);
        setSelectedOrder(updatedOrder);
      }
      loadDashboardData();
    } catch (err: any) {
      window.dispatchEvent(new CustomEvent("toast", { detail: { type: "error", message: err.message || "Lỗi cập nhật đơn hàng" } }));
    }
  };

  // --- Shipping Simulation Actions ---
  const handleSimulateShipping = async (orderId: number) => {
    setSimulatingOrderId(orderId);
    try {
      const res: any = await fetchApi("/shipping/webhook/simulate", {
        method: "POST",
        body: { order_id: orderId }
      });
      window.dispatchEvent(new CustomEvent("toast", {
        detail: {
          type: "success",
          message: res.message || "Mô phỏng giao hàng hoàn tất thành công!"
        }
      }));
      loadDashboardData();
      if (selectedOrder && selectedOrder.id === orderId) {
        const updatedOrder = await fetchApi(`/orders/${orderId}/`);
        setSelectedOrder(updatedOrder);
      }
    } catch (err: any) {
      window.dispatchEvent(new CustomEvent("toast", {
        detail: { type: "error", message: err.message || "Lỗi mô phỏng giao hàng" }
      }));
    } finally {
      setSimulatingOrderId(null);
    }
  };

  // --- Compile Customer List ---
  const getCustomerList = () => {
    // Group orders by user_id to extract customers
    const customersMap = new Map<number, any>();
    
    // Some static customer mapping just for nicer demo names (fallback to ID)
    const mockNames: Record<number, {name: string, email: string, phone: string}> = {
      1: { name: "Super Admin", email: "admin@phucstore.com", phone: "0988888888" },
      2: { name: "Vendor 1", email: "vendor1@phucstore.com", phone: "0977777777" },
      4: { name: "Khách Hàng Nguyễn Văn A", email: "nguyenvana@gmail.com", phone: "0912345678" },
      5: { name: "Khách Hàng Trần Thị B", email: "tranthib@gmail.com", phone: "0987654321" },
    };

    orders.forEach(o => {
      const uid = o.user_id;
      const amount = o.final_price;
      const orderDate = new Date(o.created_at);

      if (!customersMap.has(uid)) {
        const mockProfile = mockNames[uid] || { 
          name: `Khách Hàng #${uid}`, 
          email: `user${uid}@phucstore.com`, 
          phone: `09${Math.floor(10000000 + Math.random() * 90000000)}` 
        };
        customersMap.set(uid, {
          id: uid,
          ...mockProfile,
          totalOrders: 1,
          totalSpent: amount,
          lastOrderDate: orderDate,
          shippingAddress: o.shipping_address
        });
      } else {
        const existing = customersMap.get(uid);
        existing.totalOrders += 1;
        existing.totalSpent += amount;
        if (orderDate > existing.lastOrderDate) {
          existing.lastOrderDate = orderDate;
          existing.shippingAddress = o.shipping_address;
        }
      }
    });

    return Array.from(customersMap.values());
  };

  const customers = getCustomerList();

  // --- Compile SVG Revenue Chart Data ---
  const renderRevenueChart = () => {
    // Generate daily revenue for the last 7 days
    const days = [];
    const dateLabels = [];
    const salesData = [];
    const now = new Date();

    for (let i = 6; i >= 0; i--) {
      const d = new Date(now);
      d.setDate(now.getDate() - i);
      const dateStr = d.toISOString().split("T")[0]; // YYYY-MM-DD
      days.push(dateStr);
      dateLabels.push(d.toLocaleDateString("vi-VN", { weekday: "short", day: "numeric" }));
    }

    // Accumulate sales per day
    const dailyMap = new Map<string, number>();
    days.forEach(day => dailyMap.set(day, 0));

    orders.forEach(o => {
      if (o.status !== "CANCELLED" && o.status !== "PAYMENT_FAILED") {
        const orderDay = o.created_at.split("T")[0];
        if (dailyMap.has(orderDay)) {
          dailyMap.set(orderDay, dailyMap.get(orderDay)! + o.final_price);
        }
      }
    });

    days.forEach(day => {
      salesData.push(dailyMap.get(day) || 0);
    });

    const maxSale = Math.max(...salesData, 1000000); // minimum scale ceiling at 1M
    const chartHeight = 220;
    const chartWidth = 600;
    const padding = 40;

    // Map points to SVG coordinates
    const points = salesData.map((val, idx) => {
      const x = padding + (idx * (chartWidth - 2 * padding)) / 6;
      const y = chartHeight - padding - (val * (chartHeight - 2 * padding)) / maxSale;
      return { x, y, value: val, label: dateLabels[idx] };
    });

    // Create SVG Path strings
    let linePath = "";
    let areaPath = "";
    if (points.length > 0) {
      linePath = `M ${points[0].x} ${points[0].y} ` + points.slice(1).map(p => `L ${p.x} ${p.y}`).join(" ");
      areaPath = `${linePath} L ${points[points.length - 1].x} ${chartHeight - padding} L ${points[0].x} ${chartHeight - padding} Z`;
    }

    return (
      <div className="panel" style={{ marginTop: "24px" }}>
        <div className="panel-header">
          <h2><ion-icon name="trending-up-outline" style={{ color: "var(--primary)" }}></ion-icon> Biểu Đồ Doanh Thu Tuần</h2>
          <span style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}>Doanh số thực tế dựa trên đơn hàng hoàn tất</span>
        </div>
        <div style={{ display: "flex", justifyContent: "center", position: "relative" }}>
          <svg viewBox={`0 0 ${chartWidth} ${chartHeight}`} width="100%" height={chartHeight} style={{ overflow: "visible" }}>
            <defs>
              <linearGradient id="chart-grad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="var(--primary)" stopOpacity="0.35"/>
                <stop offset="100%" stopColor="var(--primary)" stopOpacity="0.0"/>
              </linearGradient>
            </defs>
            
            {/* Gridlines */}
            <line x1={padding} y1={padding} x2={chartWidth - padding} y2={padding} stroke="rgba(255,255,255,0.05)" strokeDasharray="3"/>
            <line x1={padding} y1={(chartHeight) / 2} x2={chartWidth - padding} y2={(chartHeight) / 2} stroke="rgba(255,255,255,0.05)" strokeDasharray="3"/>
            <line x1={padding} y1={chartHeight - padding} x2={chartWidth - padding} y2={chartHeight - padding} stroke="rgba(255,255,255,0.1)"/>

            {/* Area under the line */}
            {areaPath && <path d={areaPath} fill="url(#chart-grad)" />}

            {/* Line plot */}
            {linePath && <path d={linePath} fill="none" stroke="var(--primary)" strokeWidth="3" strokeLinecap="round" />}

            {/* Points & Hover overlays */}
            {points.map((p, idx) => (
              <g key={idx} className="chart-dot" style={{ cursor: "pointer" }}>
                <circle cx={p.x} cy={p.y} r="6" fill="#000" stroke="var(--primary)" strokeWidth="2.5" />
                <text x={p.x} y={chartHeight - 12} textAnchor="middle" fill="var(--text-muted)" fontSize="9">
                  {p.label}
                </text>
                {/* Simple HTML title fallback for tooltips */}
                <title>{`${p.label}: ${p.value.toLocaleString("vi-VN")}đ`}</title>
              </g>
            ))}
          </svg>
        </div>
      </div>
    );
  };

  // Safe checks for category-specific fields visibility
  const getProductCategoryName = () => {
    const selectedCat = categories.find(c => c.id === Number(productForm.category_id));
    return selectedCat?.name.toLowerCase() || "";
  };

  const catNameForm = getProductCategoryName();

  return (
    <div className="admin-layout" style={{ paddingTop: "0" }}>
      {/* Sidebar */}
      <div className="admin-sidebar" style={{ top: "0", height: "100vh", background: "rgba(10, 10, 15, 0.95)", display: "flex", flexDirection: "column", justifyContent: "space-between", paddingBottom: "24px" }}>
        <div className="menu-section">
          <div className="menu-label">Cửa hàng của tôi</div>
          <a className={`menu-item ${activeTab === 'overview' ? 'active' : ''}`} onClick={() => setActiveTab('overview')}>
            <ion-icon name="grid-outline"></ion-icon> Tổng quan & Doanh thu
          </a>
          <a className={`menu-item ${activeTab === 'products' ? 'active' : ''}`} onClick={() => setActiveTab('products')}>
            <ion-icon name="cube-outline"></ion-icon> Quản lý Sản phẩm
          </a>
          <a className={`menu-item ${activeTab === 'orders' ? 'active' : ''}`} onClick={() => setActiveTab('orders')}>
            <ion-icon name="receipt-outline"></ion-icon> Quản lý Đơn hàng
          </a>
          <a className={`menu-item ${activeTab === 'shipping' ? 'active' : ''}`} onClick={() => setActiveTab('shipping')}>
            <ion-icon name="bus-outline"></ion-icon> Giám sát Vận chuyển
          </a>
          <a className={`menu-item ${activeTab === 'vouchers' ? 'active' : ''}`} onClick={() => setActiveTab('vouchers')}>
            <ion-icon name="ticket-outline"></ion-icon> Mã giảm giá (Voucher)
          </a>
          <a className={`menu-item ${activeTab === 'customers' ? 'active' : ''}`} onClick={() => setActiveTab('customers')}>
            <ion-icon name="people-outline"></ion-icon> Quản lý Khách hàng
          </a>
        </div>

        <div className="menu-section" style={{ marginTop: "auto", borderTop: "1px solid var(--glass-border)", paddingTop: "16px" }}>
          <a className="menu-item" onClick={logout} style={{ color: "var(--danger)" }}>
            <ion-icon name="log-out-outline"></ion-icon> Đăng xuất
          </a>
        </div>
      </div>

      {/* Main Content Area */}
      <div className="admin-main">
        <div className="admin-header" style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <div>
            <h1>Dashboard Cửa Hàng</h1>
            <p>Xin chào <b>{user.username}</b>. Bạn đang quản trị gian hàng với vai trò Người bán.</p>
          </div>
          <button className="btn-secondary btn-sm" onClick={loadDashboardData} disabled={loadingData}>
            <ion-icon name="refresh" class={loadingData ? "spin" : ""}></ion-icon> Làm mới dữ liệu
          </button>
        </div>

        {loadingData && (
          <div style={{ display: "flex", justifyContent: "center", padding: "40px 0" }}>
            <ion-icon name="sync" class="spin" style={{ fontSize: "2rem", color: "var(--primary)" }}></ion-icon>
            <span style={{ marginLeft: "10px", color: "var(--text-muted)" }}>Đang cập nhật dữ liệu...</span>
          </div>
        )}

        {/* TAB 1: OVERVIEW */}
        <div className={`tab-content ${activeTab === 'overview' ? 'active' : ''}`}>
          <div className="stats-grid">
            <div className="stat-card" style={{ borderLeft: "4px solid var(--primary)" }}>
              <div className="stat-icon" style={{ color: "var(--primary)" }}><ion-icon name="wallet"></ion-icon></div>
              <div className="stat-value">{(stats?.total_revenue || 0).toLocaleString("vi-VN")}đ</div>
              <div className="stat-label">Doanh thu tích lũy</div>
            </div>
            <div className="stat-card" style={{ borderLeft: "4px solid var(--success)" }}>
              <div className="stat-icon" style={{ color: "var(--success)" }}><ion-icon name="receipt"></ion-icon></div>
              <div className="stat-value">{stats?.total_orders || 0}</div>
              <div className="stat-label">Tổng số Đơn hàng</div>
            </div>
            <div className="stat-card" style={{ borderLeft: "4px solid var(--info)" }}>
              <div className="stat-icon" style={{ color: "var(--info)" }}><ion-icon name="cube"></ion-icon></div>
              <div className="stat-value">{products.length}</div>
              <div className="stat-label">Sản phẩm đăng bán</div>
            </div>
            <div className="stat-card" style={{ borderLeft: "4px solid var(--warning)" }}>
              <div className="stat-icon" style={{ color: "var(--warning)" }}><ion-icon name="alert-circle"></ion-icon></div>
              <div className="stat-value">{products.filter(p => p.stock <= 5).length}</div>
              <div className="stat-label">Sản phẩm sắp hết hàng (≤ 5)</div>
            </div>
          </div>

          {renderRevenueChart()}

          {/* Recents Orders Panel */}
          <div className="panel" style={{ marginTop: "24px" }}>
            <div className="panel-header">
              <h2><ion-icon name="time-outline" style={{ color: "var(--primary)" }}></ion-icon> Đơn hàng mới nhận</h2>
            </div>
            {orders.length === 0 ? (
              <div className="empty-state">
                <ion-icon name="receipt-outline"></ion-icon>
                <p>Chưa có đơn hàng nào</p>
              </div>
            ) : (
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Mã Đơn</th>
                    <th>Ngày đặt</th>
                    <th>Địa chỉ giao hàng</th>
                    <th>Tổng tiền</th>
                    <th>Trạng thái</th>
                    <th>Hành động</th>
                  </tr>
                </thead>
                <tbody>
                  {orders.slice(0, 5).map(o => (
                    <tr key={o.id}>
                      <td style={{ color: "var(--primary)", fontWeight: "600" }}>#SUB-{o.id}</td>
                      <td>{new Date(o.created_at).toLocaleDateString("vi-VN")}</td>
                      <td style={{ maxWidth: "250px", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                        {o.shipping_address || "Chưa cung cấp"}
                      </td>
                      <td><b>{o.final_price.toLocaleString("vi-VN")}đ</b></td>
                      <td>
                        <span className="staff-role-badge" style={
                          o.status === "DELIVERED" || o.status === "COMPLETED" ? { background: "rgba(34,197,94,0.15)", color: "var(--success)", borderColor: "var(--success)" } :
                          o.status === "CANCELLED" || o.status === "PAYMENT_FAILED" ? { background: "rgba(239,68,68,0.15)", color: "var(--danger)", borderColor: "var(--danger)" } :
                          { background: "rgba(245,158,11,0.15)", color: "var(--warning)", borderColor: "var(--warning)" }
                        }>
                          {o.status}
                        </span>
                      </td>
                      <td>
                        <button className="btn-secondary btn-sm" onClick={() => { setSelectedOrder(o); }}>Xem chi tiết</button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>

        {/* TAB 2: PRODUCTS */}
        <div className={`tab-content ${activeTab === 'products' ? 'active' : ''}`}>
          <div className="panel">
            <div className="panel-header">
              <h2>Danh sách Sản Phẩm ({products.length})</h2>
              <button className="btn-primary btn-sm" onClick={handleOpenProductCreate}>
                <ion-icon name="add-circle"></ion-icon> Thêm sản phẩm mới
              </button>
            </div>
            {products.length === 0 ? (
              <div className="empty-state">
                <ion-icon name="cube-outline"></ion-icon>
                <p>Bạn chưa đăng bán sản phẩm nào. Nhấp vào "Thêm sản phẩm mới" để bắt đầu.</p>
              </div>
            ) : (
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Ảnh</th>
                    <th>Tên sản phẩm</th>
                    <th>Danh mục</th>
                    <th>Giá bán</th>
                    <th>Tồn kho</th>
                    <th>Hành động</th>
                  </tr>
                </thead>
                <tbody>
                  {products.map(p => (
                    <tr key={p.id}>
                      <td>
                        <div style={{ width: "45px", height: "45px", borderRadius: "8px", overflow: "hidden", border: "1px solid var(--glass-border)", background: "#111" }}>
                          {p.image_url || p.image ? (
                            <img src={p.image_url || p.image} alt={p.name} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
                          ) : (
                            <div style={{ display: "flex", alignItems: "center", justifyContent: "center", height: "100%" }}><ion-icon name="image-outline"></ion-icon></div>
                          )}
                        </div>
                      </td>
                      <td>
                        <div>
                          <b style={{ color: "#fff" }}>{p.name}</b>
                          {p.book && <p style={{ fontSize: "0.75rem", color: "var(--primary)" }}>Tác giả: {p.book.author}</p>}
                          {p.electronics && <p style={{ fontSize: "0.75rem", color: "var(--primary)" }}>Thương hiệu: {p.electronics.brand}</p>}
                          {p.fashion && <p style={{ fontSize: "0.75rem", color: "var(--primary)" }}>Size: {p.fashion.size} - Màu: {p.fashion.color}</p>}
                        </div>
                      </td>
                      <td>{p.category?.name || "Khác"}</td>
                      <td style={{ color: "var(--primary)", fontWeight: "600" }}>{Number(p.price).toLocaleString("vi-VN")}đ</td>
                      <td>
                        <span style={p.stock <= 5 ? { color: "var(--danger)", fontWeight: "bold" } : {}}>
                          {p.stock} sản phẩm
                        </span>
                      </td>
                      <td>
                        <div style={{ display: "flex", gap: "8px" }}>
                          <button className="btn-secondary btn-sm" onClick={() => handleOpenProductEdit(p)}>
                            <ion-icon name="create-outline"></ion-icon> Sửa
                          </button>
                          <button className="btn-danger btn-sm" onClick={() => handleDeleteProduct(p.id)}>
                            <ion-icon name="trash-outline"></ion-icon> Ngừng bán
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>

        {/* TAB 3: ORDERS */}
        <div className={`tab-content ${activeTab === 'orders' ? 'active' : ''}`}>
          <div className="panel">
            <div className="panel-header">
              <h2>Quản lý Đơn Đặt Hàng ({orders.length})</h2>
            </div>
            {orders.length === 0 ? (
              <div className="empty-state">
                <ion-icon name="receipt-outline"></ion-icon>
                <p>Gian hàng của bạn chưa nhận được đơn đặt hàng nào.</p>
              </div>
            ) : (
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Mã Đơn</th>
                    <th>Khách Hàng (ID)</th>
                    <th>Ngày đặt</th>
                    <th>Thanh toán</th>
                    <th>Doanh thu nhận</th>
                    <th>Trạng thái</th>
                    <th>Hành động</th>
                  </tr>
                </thead>
                <tbody>
                  {orders.map(o => (
                    <tr key={o.id}>
                      <td style={{ color: "var(--primary)", fontWeight: "600" }}>#SUB-{o.id}</td>
                      <td>User #{o.user_id}</td>
                      <td>{new Date(o.created_at).toLocaleDateString("vi-VN")}</td>
                      <td>{o.payment_method}</td>
                      <td><b>{o.final_price.toLocaleString("vi-VN")}đ</b></td>
                      <td>
                        <span className="staff-role-badge" style={
                          o.status === "DELIVERED" || o.status === "COMPLETED" ? { background: "rgba(34,197,94,0.15)", color: "var(--success)", borderColor: "var(--success)" } :
                          o.status === "CANCELLED" || o.status === "PAYMENT_FAILED" ? { background: "rgba(239,68,68,0.15)", color: "var(--danger)", borderColor: "var(--danger)" } :
                          { background: "rgba(245,158,11,0.15)", color: "var(--warning)", borderColor: "var(--warning)" }
                        }>
                          {o.status}
                        </span>
                      </td>
                      <td>
                        <div style={{ display: "flex", gap: "6px" }}>
                          <button className="btn-secondary btn-sm" onClick={() => setSelectedOrder(o)}>Xem</button>
                          {o.status === "PENDING" && (
                            <button className="btn-primary btn-sm" onClick={() => handleUpdateOrderStatus(o.id, "CONFIRMED")}>Xác nhận</button>
                          )}
                          {o.status === "CONFIRMED" && (
                            <button className="btn-primary btn-sm" onClick={() => handleUpdateOrderStatus(o.id, "PAID_AND_PROCESSING")}>Xử lý giao</button>
                          )}
                          {o.status === "SHIPPING" && (
                            <button className="btn-primary btn-sm" onClick={() => handleUpdateOrderStatus(o.id, "DELIVERED")}>Hoàn thành</button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>

        {/* TAB 4: SHIPPING */}
        <div className={`tab-content ${activeTab === 'shipping' ? 'active' : ''}`}>
          <div className="panel">
            <div className="panel-header">
              <h2>Mô phỏng & Giám sát Vận Chuyển</h2>
              <span style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}>Trình quản lý giao nhận qua đối tác 3PL</span>
            </div>
            {shipments.length === 0 ? (
              <div className="empty-state">
                <ion-icon name="bus-outline"></ion-icon>
                <p>Chưa có đơn vận chuyển nào cần xử lý hoặc theo dõi.</p>
              </div>
            ) : (
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Mã Vận Đơn</th>
                    <th>Mã Đơn hàng</th>
                    <th>Đối tác ship</th>
                    <th>Phí ship</th>
                    <th>Hẹn giao</th>
                    <th>Trạng thái giao</th>
                    <th>Hành động (Mô phỏng)</th>
                  </tr>
                </thead>
                <tbody>
                  {shipments.map(s => (
                    <tr key={s.id}>
                      <td style={{ fontFamily: "monospace", color: "var(--primary)" }}>{s.tracking_number}</td>
                      <td style={{ color: "var(--text-secondary)" }}>#SUB-{s.order_id}</td>
                      <td>GHN / GHTK (Simulated)</td>
                      <td>{Number(s.shipping_fee).toLocaleString("vi-VN")}đ</td>
                      <td>{new Date(s.estimated_delivery).toLocaleDateString("vi-VN")}</td>
                      <td>
                        <span className="staff-role-badge" style={
                          s.status === "Delivered" ? { background: "rgba(34,197,94,0.15)", color: "var(--success)", borderColor: "var(--success)" } :
                          s.status === "Processing" ? { background: "rgba(59,130,246,0.15)", color: "var(--info)", borderColor: "var(--info)" } :
                          { background: "rgba(245,158,11,0.15)", color: "var(--warning)", borderColor: "var(--warning)" }
                        }>
                          {s.status === 'Processing' ? 'Đang chuẩn bị' :
                           s.status === 'Picked_up' ? 'Đã lấy hàng' :
                           s.status === 'In_transit' ? 'Đang vận chuyển' : 'Đã giao hàng'}
                        </span>
                      </td>
                      <td>
                        {s.status !== "Delivered" ? (
                          <button 
                            className="btn-primary btn-sm" 
                            disabled={simulatingOrderId === s.order_id}
                            onClick={() => handleSimulateShipping(s.order_id)}
                          >
                            {simulatingOrderId === s.order_id ? (
                              <><ion-icon name="sync" class="spin"></ion-icon> Đang mô phỏng...</>
                            ) : (
                              <><ion-icon name="play-outline"></ion-icon> Tiến hành giao</>
                            )}
                          </button>
                        ) : (
                          <span style={{ color: "var(--success)", fontSize: "0.8rem" }}>
                            <ion-icon name="checkmark-done-circle" style={{ verticalAlign: "middle" }}></ion-icon> Thành công
                          </span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>

        {/* TAB 5: VOUCHERS */}
        <div className={`tab-content ${activeTab === 'vouchers' ? 'active' : ''}`}>
          <div className="panel">
            <div className="panel-header">
              <h2>Mã Khuyến Mãi Của Tôi ({vouchers.length})</h2>
              <button className="btn-primary btn-sm" onClick={handleOpenVoucherCreate}>
                <ion-icon name="ticket-outline"></ion-icon> Tạo voucher mới
              </button>
            </div>
            {vouchers.length === 0 ? (
              <div className="empty-state">
                <ion-icon name="ticket-outline"></ion-icon>
                <p>Cửa hàng của bạn chưa tạo mã giảm giá nào. Nhấp vào "Tạo voucher mới" để thu hút khách hàng.</p>
              </div>
            ) : (
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Mã code</th>
                    <th>Chi tiết giảm giá</th>
                    <th>Đơn tối thiểu</th>
                    <th>Giới hạn/Đã dùng</th>
                    <th>Thời hạn</th>
                    <th>Trạng thái</th>
                    <th>Hành động</th>
                  </tr>
                </thead>
                <tbody>
                  {vouchers.map(v => (
                    <tr key={v.id}>
                      <td>
                        <span className="voucher-code">{v.code}</span>
                      </td>
                      <td>
                        <b>{v.discount_type === 'percentage' ? `Giảm ${v.discount_value}%` : `Giảm ${Number(v.discount_value).toLocaleString("vi-VN")}đ`}</b>
                        {v.max_discount && <p style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>Tối đa: {Number(v.max_discount).toLocaleString("vi-VN")}đ</p>}
                      </td>
                      <td>{Number(v.min_order_amount).toLocaleString("vi-VN")}đ</td>
                      <td>
                        <span>{v.used_count} / {v.usage_limit} lượt</span>
                      </td>
                      <td style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>
                        {new Date(v.valid_from).toLocaleDateString("vi-VN")} - {new Date(v.valid_to).toLocaleDateString("vi-VN")}
                      </td>
                      <td>
                        <span className="staff-role-badge" style={
                          v.is_active && v.is_valid ? { background: "rgba(34,197,94,0.15)", color: "var(--success)", borderColor: "var(--success)" } :
                          { background: "rgba(239,68,68,0.15)", color: "var(--danger)", borderColor: "var(--danger)" }
                        }>
                          {v.is_active && v.is_valid ? "Đang chạy" : "Vô hiệu"}
                        </span>
                      </td>
                      <td>
                        <div style={{ display: "flex", gap: "8px" }}>
                          <button className="btn-secondary btn-sm" onClick={() => handleOpenVoucherEdit(v)}>Sửa</button>
                          <button className="btn-danger btn-sm" onClick={() => handleDeleteVoucher(v.id)}>Vô hiệu</button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>

        {/* TAB 6: CUSTOMERS */}
        <div className={`tab-content ${activeTab === 'customers' ? 'active' : ''}`}>
          <div className="panel">
            <div className="panel-header">
              <h2>Khách hàng thân thiết ({customers.length})</h2>
            </div>
            {customers.length === 0 ? (
              <div className="empty-state">
                <ion-icon name="people-outline"></ion-icon>
                <p>Cửa hàng chưa có khách hàng giao dịch.</p>
              </div>
            ) : (
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Khách Hàng</th>
                    <th>Email liên hệ</th>
                    <th>Số điện thoại</th>
                    <th>Số đơn mua</th>
                    <th>Tổng chi tiêu</th>
                    <th>Hành động</th>
                  </tr>
                </thead>
                <tbody>
                  {customers.map(c => (
                    <tr key={c.id}>
                      <td>
                        <b>{c.name}</b>
                        <p style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>ID người dùng: #{c.id}</p>
                      </td>
                      <td>{c.email}</td>
                      <td>{c.phone}</td>
                      <td>{c.totalOrders} đơn hàng</td>
                      <td style={{ color: "var(--primary)", fontWeight: "600" }}>{c.totalSpent.toLocaleString("vi-VN")}đ</td>
                      <td>
                        <button className="btn-primary btn-sm" onClick={() => {
                          window.dispatchEvent(new CustomEvent("toast", {
                            detail: { type: "success", message: `Đã gửi mã giảm giá đặc biệt tới email ${c.email}!` }
                          }));
                        }}>
                          Gửi ưu đãi
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>
      </div>

      {/* MODAL 1: ADD/EDIT PRODUCT */}
      <div className={`overlay ${showProductModal ? "active" : ""}`} onClick={() => setShowProductModal(false)}>
        <div className="modal" onClick={(e) => e.stopPropagation()} style={{ maxWidth: "550px", overflowY: "auto", maxHeight: "90vh" }}>
          <h2>{editingProduct ? "Chỉnh sửa sản phẩm" : "Thêm sản phẩm mới"}</h2>
          <form onSubmit={handleSaveProduct}>
            <div className="form-group">
              <label>Tên sản phẩm</label>
              <input type="text" className="form-input" required value={productForm.name} onChange={e => setProductForm({...productForm, name: e.target.value})} placeholder="Ví dụ: Nước hoa cao cấp" />
            </div>

            <div className="form-group">
              <label>Mô tả sản phẩm</label>
              <textarea className="form-input" style={{ minHeight: "80px", fontFamily: "inherit" }} value={productForm.description} onChange={e => setProductForm({...productForm, description: e.target.value})} placeholder="Thông tin chi tiết về sản phẩm..." />
            </div>

            <div style={{ display: "flex", gap: "12px" }}>
              <div className="form-group" style={{ flex: 1 }}>
                <label>Giá bán (VNĐ)</label>
                <input type="number" className="form-input" required min="0" value={productForm.price} onChange={e => setProductForm({...productForm, price: e.target.value})} placeholder="Giá bán..." />
              </div>
              <div className="form-group" style={{ flex: 1 }}>
                <label>Số lượng tồn kho</label>
                <input type="number" className="form-input" required min="0" value={productForm.stock} onChange={e => setProductForm({...productForm, stock: e.target.value})} placeholder="Tồn kho..." />
              </div>
            </div>

            <div className="form-group">
              <label>Đường dẫn hình ảnh (URL)</label>
              <input type="text" className="form-input" value={productForm.image} onChange={e => setProductForm({...productForm, image: e.target.value})} placeholder="Nhập đường dẫn ảnh sản phẩm..." />
            </div>

            <div className="form-group">
              <label>Danh mục sản phẩm</label>
              <select className="form-input" value={productForm.category_id} onChange={e => setProductForm({...productForm, category_id: e.target.value})}>
                {categories.map(c => (
                  <option key={c.id} value={c.id}>{c.name}</option>
                ))}
              </select>
            </div>

            {/* Category-Specific Form Fields */}
            {catNameForm === "book" && (
              <div className="order-details" style={{ padding: "16px", marginBottom: "16px" }}>
                <h4 style={{ fontSize: "0.8rem", color: "var(--primary)", textTransform: "uppercase", marginBottom: "12px" }}>Thông tin Sách (Book Domain)</h4>
                <div className="form-group">
                  <label>Tác giả</label>
                  <input type="text" className="form-input" required value={productForm.author} onChange={e => setProductForm({...productForm, author: e.target.value})} placeholder="Tên tác giả..." />
                </div>
                <div style={{ display: "flex", gap: "12px" }}>
                  <div className="form-group" style={{ flex: 1 }}>
                    <label>Nhà xuất bản</label>
                    <input type="text" className="form-input" value={productForm.publisher} onChange={e => setProductForm({...productForm, publisher: e.target.value})} placeholder="NXB..." />
                  </div>
                  <div className="form-group" style={{ flex: 1 }}>
                    <label>Mã ISBN</label>
                    <input type="text" className="form-input" value={productForm.isbn} onChange={e => setProductForm({...productForm, isbn: e.target.value})} placeholder="Mã ISBN..." />
                  </div>
                </div>
              </div>
            )}

            {catNameForm === "electronics" && (
              <div className="order-details" style={{ padding: "16px", marginBottom: "16px" }}>
                <h4 style={{ fontSize: "0.8rem", color: "var(--primary)", textTransform: "uppercase", marginBottom: "12px" }}>Thông tin Điện Tử (Electronics Domain)</h4>
                <div style={{ display: "flex", gap: "12px" }}>
                  <div className="form-group" style={{ flex: 1 }}>
                    <label>Thương hiệu</label>
                    <input type="text" className="form-input" required value={productForm.brand} onChange={e => setProductForm({...productForm, brand: e.target.value})} placeholder="Ví dụ: Sony, Apple..." />
                  </div>
                  <div className="form-group" style={{ flex: 1 }}>
                    <label>Bảo hành (Tháng)</label>
                    <input type="number" className="form-input" min="0" value={productForm.warranty} onChange={e => setProductForm({...productForm, warranty: e.target.value})} placeholder="Thời gian..." />
                  </div>
                </div>
              </div>
            )}

            {catNameForm === "fashion" && (
              <div className="order-details" style={{ padding: "16px", marginBottom: "16px" }}>
                <h4 style={{ fontSize: "0.8rem", color: "var(--primary)", textTransform: "uppercase", marginBottom: "12px" }}>Thông tin Thời Trang (Fashion Domain)</h4>
                <div style={{ display: "flex", gap: "12px" }}>
                  <div className="form-group" style={{ flex: 1 }}>
                    <label>Kích cỡ (Size)</label>
                    <input type="text" className="form-input" required value={productForm.size} onChange={e => setProductForm({...productForm, size: e.target.value})} placeholder="Ví dụ: S, M, L, XL..." />
                  </div>
                  <div className="form-group" style={{ flex: 1 }}>
                    <label>Màu sắc</label>
                    <input type="text" className="form-input" required value={productForm.color} onChange={e => setProductForm({...productForm, color: e.target.value})} placeholder="Màu sắc..." />
                  </div>
                </div>
              </div>
            )}

            <div style={{ display: "flex", gap: "12px", marginTop: "24px" }}>
              <button type="button" className="btn-secondary w-100" onClick={() => setShowProductModal(false)}>Hủy</button>
              <button type="submit" className="btn-primary w-100">Lưu sản phẩm</button>
            </div>
          </form>
        </div>
      </div>

      {/* MODAL 2: ADD/EDIT VOUCHER */}
      <div className={`overlay ${showVoucherModal ? "active" : ""}`} onClick={() => setShowVoucherModal(false)}>
        <div className="modal" onClick={(e) => e.stopPropagation()} style={{ maxWidth: "500px", overflowY: "auto", maxHeight: "90vh" }}>
          <h2>{editingVoucher ? "Chỉnh sửa mã voucher" : "Tạo voucher mới"}</h2>
          <form onSubmit={handleSaveVoucher}>
            <div className="form-group">
              <label>Mã Voucher (Code)</label>
              <input type="text" className="form-input" required value={voucherForm.code} onChange={e => setVoucherForm({...voucherForm, code: e.target.value})} placeholder="Ví dụ: ARTISAN50K" style={{ textTransform: "uppercase" }} disabled={!!editingVoucher} />
            </div>

            <div className="form-group">
              <label>Mô tả ưu đãi</label>
              <input type="text" className="form-input" value={voucherForm.description} onChange={e => setVoucherForm({...voucherForm, description: e.target.value})} placeholder="Mô tả cho người mua hàng..." />
            </div>

            <div style={{ display: "flex", gap: "12px" }}>
              <div className="form-group" style={{ flex: 1 }}>
                <label>Loại giảm giá</label>
                <select className="form-input" value={voucherForm.discount_type} onChange={e => setVoucherForm({...voucherForm, discount_type: e.target.value})}>
                  <option value="percentage">Giảm theo %</option>
                  <option value="fixed">Giảm số tiền cố định</option>
                </select>
              </div>
              <div className="form-group" style={{ flex: 1 }}>
                <label>Giá trị giảm</label>
                <input type="number" className="form-input" required min="1" value={voucherForm.discount_value} onChange={e => setVoucherForm({...voucherForm, discount_value: e.target.value})} placeholder="Ví dụ: 10 (%) hoặc 50000 (đ)..." />
              </div>
            </div>

            <div style={{ display: "flex", gap: "12px" }}>
              <div className="form-group" style={{ flex: 1 }}>
                <label>Đơn tối thiểu (VNĐ)</label>
                <input type="number" className="form-input" min="0" value={voucherForm.min_order_amount} onChange={e => setVoucherForm({...voucherForm, min_order_amount: e.target.value})} placeholder="Đơn hàng tối thiểu..." />
              </div>
              <div className="form-group" style={{ flex: 1 }}>
                <label>Mức giảm tối đa (Cho %)</label>
                <input type="number" className="form-input" min="0" value={voucherForm.max_discount} onChange={e => setVoucherForm({...voucherForm, max_discount: e.target.value})} placeholder="Để trống nếu không giới hạn..." />
              </div>
            </div>

            <div style={{ display: "flex", gap: "12px" }}>
              <div className="form-group" style={{ flex: 1 }}>
                <label>Giới hạn sử dụng</label>
                <input type="number" className="form-input" required min="1" value={voucherForm.usage_limit} onChange={e => setVoucherForm({...voucherForm, usage_limit: e.target.value})} />
              </div>
              <div className="form-group" style={{ flex: 1 }}>
                <label>Số lần mỗi user</label>
                <input type="number" className="form-input" required min="1" value={voucherForm.max_per_user} onChange={e => setVoucherForm({...voucherForm, max_per_user: e.target.value})} />
              </div>
            </div>

            <div className="form-group">
              <label>Ngày bắt đầu</label>
              <input type="datetime-local" className="form-input" required value={voucherForm.valid_from} onChange={e => setVoucherForm({...voucherForm, valid_from: e.target.value})} />
            </div>

            <div className="form-group">
              <label>Ngày hết hạn</label>
              <input type="datetime-local" className="form-input" required value={voucherForm.valid_to} onChange={e => setVoucherForm({...voucherForm, valid_to: e.target.value})} />
            </div>

            <div className="form-group" style={{ display: "flex", alignItems: "center", gap: "10px", marginTop: "12px" }}>
              <input type="checkbox" id="v_active" checked={voucherForm.is_active} onChange={e => setVoucherForm({...voucherForm, is_active: e.target.checked})} style={{ width: "18px", height: "18px", accentColor: "var(--primary)" }} />
              <label htmlFor="v_active" style={{ margin: 0, cursor: "pointer" }}>Kích hoạt voucher ngay lập tức</label>
            </div>

            <div style={{ display: "flex", gap: "12px", marginTop: "24px" }}>
              <button type="button" className="btn-secondary w-100" onClick={() => setShowVoucherModal(false)}>Hủy</button>
              <button type="submit" className="btn-primary w-100">Lưu voucher</button>
            </div>
          </form>
        </div>
      </div>

      {/* MODAL 3: ORDER DETAIL & STATUS TIMELINE */}
      <div className={`overlay ${selectedOrder ? "active" : ""}`} onClick={() => setSelectedOrder(null)}>
        <div className="modal" onClick={(e) => e.stopPropagation()} style={{ maxWidth: "600px", overflowY: "auto", maxHeight: "90vh" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "16px" }}>
            <h2 style={{ margin: 0 }}>Chi tiết đơn hàng #SUB-{selectedOrder?.id}</h2>
            <button onClick={() => setSelectedOrder(null)} style={{ background: "transparent", border: "none", color: "var(--text-muted)", fontSize: "1.5rem", cursor: "pointer" }}>
              <ion-icon name="close"></ion-icon>
            </button>
          </div>

          {selectedOrder && (
            <div>
              <div className="order-details">
                <p><b>Khách hàng:</b> User #{selectedOrder.user_id}</p>
                <p><b>Địa chỉ nhận hàng:</b> {selectedOrder.shipping_address || "Chưa cung cấp"}</p>
                <p><b>Phương thức thanh toán:</b> {selectedOrder.payment_method}</p>
                <p><b>Ghi chú đơn hàng:</b> {selectedOrder.note || "Không có"}</p>
                <p><b>Ngày đặt hàng:</b> {new Date(selectedOrder.created_at).toLocaleString("vi-VN")}</p>
              </div>

              {/* Status Timeline Progress */}
              <div style={{ margin: "24px 0" }}>
                <h4 style={{ fontSize: "0.8rem", color: "var(--primary)", textTransform: "uppercase", marginBottom: "12px" }}>Trạng thái vận chuyển</h4>
                <div className="order-timeline">
                  <div className={`timeline-step ${
                    selectedOrder.status !== "PENDING" && selectedOrder.status !== "CANCELLED" && selectedOrder.status !== "PAYMENT_FAILED" ? "completed" :
                    selectedOrder.status === "PENDING" ? "active" : ""
                  }`}>
                    <div className="tl-dot">1</div>
                    <div className="tl-label">Chờ xác nhận</div>
                  </div>
                  <div className={`timeline-step ${
                    selectedOrder.status !== "PENDING" && selectedOrder.status !== "CONFIRMED" && selectedOrder.status !== "CANCELLED" && selectedOrder.status !== "PAYMENT_FAILED" ? "completed" :
                    selectedOrder.status === "CONFIRMED" ? "active" : ""
                  }`}>
                    <div className="tl-dot">2</div>
                    <div className="tl-label">Đã xác nhận</div>
                  </div>
                  <div className={`timeline-step ${
                    selectedOrder.status === "SHIPPING" || selectedOrder.status === "DELIVERED" || selectedOrder.status === "COMPLETED" ? "completed" :
                    selectedOrder.status === "PAID_AND_PROCESSING" ? "active" : ""
                  }`}>
                    <div className="tl-dot">3</div>
                    <div className="tl-label">Đang chuẩn bị</div>
                  </div>
                  <div className={`timeline-step ${
                    selectedOrder.status === "DELIVERED" || selectedOrder.status === "COMPLETED" ? "completed" :
                    selectedOrder.status === "SHIPPING" ? "active" : ""
                  }`}>
                    <div className="tl-dot">4</div>
                    <div className="tl-label">Đang giao</div>
                  </div>
                  <div className={`timeline-step ${selectedOrder.status === "COMPLETED" || selectedOrder.status === "DELIVERED" ? "completed" : ""}`}>
                    <div className="tl-dot">5</div>
                    <div className="tl-label">Hoàn thành</div>
                  </div>
                </div>
              </div>

              {/* Product items in this sub-order */}
              <h4 style={{ fontSize: "0.8rem", color: "var(--primary)", textTransform: "uppercase", marginBottom: "10px" }}>Danh sách sản phẩm mua</h4>
              <div className="order-details" style={{ padding: 0, overflow: "hidden" }}>
                <table className="data-table" style={{ fontSize: "0.8rem" }}>
                  <thead>
                    <tr style={{ background: "rgba(255,255,255,0.02)" }}>
                      <th style={{ padding: "8px 12px" }}>Sản phẩm</th>
                      <th style={{ padding: "8px 12px" }}>Đơn giá</th>
                      <th style={{ padding: "8px 12px" }}>SL</th>
                      <th style={{ padding: "8px 12px" }}>Thành tiền</th>
                    </tr>
                  </thead>
                  <tbody>
                    {selectedOrder.items?.map((item: any) => (
                      <tr key={item.id}>
                        <td style={{ padding: "8px 12px" }}>
                          <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                            <div style={{ width: "30px", height: "30px", borderRadius: "4px", overflow: "hidden", border: "1px solid var(--glass-border)", background: "#111", flexShrink: 0 }}>
                              {item.product_image ? (
                                <img src={item.product_image} alt={item.product_name} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
                              ) : (
                                <div style={{ display: "flex", alignItems: "center", justifyCenter: "center", height: "100%" }}><ion-icon name="cube-outline"></ion-icon></div>
                              )}
                            </div>
                            <span style={{ fontWeight: "600" }}>{item.product_name}</span>
                          </div>
                        </td>
                        <td style={{ padding: "8px 12px" }}>{Number(item.price).toLocaleString("vi-VN")}đ</td>
                        <td style={{ padding: "8px 12px" }}>x{item.quantity}</td>
                        <td style={{ padding: "8px 12px" }}><b>{(item.price * item.quantity).toLocaleString("vi-VN")}đ</b></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: "16px", padding: "0 12px" }}>
                <span>Thành tiền tổng sản phẩm:</span>
                <span style={{ fontSize: "1.2rem", fontWeight: "700", color: "var(--primary)" }}>{selectedOrder.final_price.toLocaleString("vi-VN")}đ</span>
              </div>

              {/* Status Update Actions inside details */}
              <div style={{ marginTop: "24px", borderTop: "1px solid var(--glass-border)", paddingTop: "16px", display: "flex", justifyContent: "between", alignItems: "center" }}>
                <span>Cập nhật trạng thái:</span>
                <div style={{ display: "flex", gap: "8px" }}>
                  {selectedOrder.status === "PENDING" && (
                    <>
                      <button className="btn-danger btn-sm" onClick={() => handleUpdateOrderStatus(selectedOrder.id, "CANCELLED")}>Hủy đơn</button>
                      <button className="btn-primary btn-sm" onClick={() => handleUpdateOrderStatus(selectedOrder.id, "CONFIRMED")}>Xác nhận đơn</button>
                    </>
                  )}
                  {selectedOrder.status === "CONFIRMED" && (
                    <button className="btn-primary btn-sm" onClick={() => handleUpdateOrderStatus(selectedOrder.id, "PAID_AND_PROCESSING")}>Chuẩn bị xong hàng</button>
                  )}
                  {selectedOrder.status === "PAID_AND_PROCESSING" && (
                    <button 
                      className="btn-primary btn-sm"
                      disabled={simulatingOrderId === selectedOrder.id}
                      onClick={() => handleSimulateShipping(selectedOrder.id)}
                    >
                      {simulatingOrderId === selectedOrder.id ? (
                        <><ion-icon name="sync" class="spin"></ion-icon> Đang mô phỏng giao...</>
                      ) : (
                        <><ion-icon name="bus-outline"></ion-icon> Kích hoạt Giao hàng (Mô phỏng)</>
                      )}
                    </button>
                  )}
                  {selectedOrder.status === "SHIPPING" && (
                    <button className="btn-primary btn-sm" onClick={() => handleUpdateOrderStatus(selectedOrder.id, "DELIVERED")}>Đã giao hàng thành công</button>
                  )}
                  {(selectedOrder.status === "DELIVERED" || selectedOrder.status === "COMPLETED") && (
                    <span style={{ color: "var(--success)", fontWeight: "600" }}><ion-icon name="checkmark-done"></ion-icon> Đơn hàng hoàn thành</span>
                  )}
                  {selectedOrder.status === "CANCELLED" && (
                    <span style={{ color: "var(--danger)", fontWeight: "600" }}><ion-icon name="close-circle"></ion-icon> Đơn hàng đã bị hủy</span>
                  )}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
