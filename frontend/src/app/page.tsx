"use client";
import { useState, useEffect } from "react";
import { fetchApi } from "@/utils/api";
import { useAuth } from "@/context/AuthContext";
import ProductCard from "@/components/ProductCard";
import Skeleton from "@/components/Skeleton";

export default function Home() {
  const { user, token } = useAuth();
  const [products, setProducts] = useState<any[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  
  // AI Recommendations states
  const [aiRecs, setAiRecs] = useState<any[]>([]);
  const [loadingRecs, setLoadingRecs] = useState(true);

  // Vouchers states
  const [vouchers, setVouchers] = useState<any[]>([]);
  const [loadingVouchers, setLoadingVouchers] = useState(true);

  const MOCK_VOUCHERS = [
    { id: 1, code: "PHUCSTORE10", description: "Giảm 10% cho toàn bộ đơn hàng", discount_type: "percentage", discount_value: 10, min_order_amount: 100000 },
    { id: 2, code: "FREESHIP", description: "Miễn phí vận chuyển tối đa 30.000đ", discount_type: "fixed", discount_value: 30000, min_order_amount: 150000 },
    { id: 3, code: "TECH500", description: "Giảm 500.000đ cho đơn hàng giá trị cao", discount_type: "fixed", discount_value: 500000, min_order_amount: 10000000 }
  ];


  // Fallback Mock Data nếu API trả về rỗng hoặc lỗi
  const MOCK_PRODUCTS = [
    { id: 1, name: "Rolex Submariner", price: 350000000, image_url: "https://images.unsplash.com/photo-1523170335258-f5ed11844a49?w=600", vendor_name: "Artisan Store 1", vendor_id: 2 },
    { id: 2, name: "Omega Speedmaster", price: 180000000, image_url: "https://images.unsplash.com/photo-1524805444758-089113d48a6d?w=600", vendor_name: "Artisan Store 1", vendor_id: 2 },
    { id: 3, name: "Patek Philippe Nautilus", price: 2500000000, image_url: "https://images.unsplash.com/photo-1548036328-c9fa89d128fa?w=600", vendor_name: "Artisan Store 2", vendor_id: 3 },
    { id: 4, name: "Hermès Birkin 25", price: 600000000, image_url: "https://images.unsplash.com/photo-1584916201218-f4242ceb4809?w=600", vendor_name: "Artisan Store 2", vendor_id: 3 },
    { id: 5, name: "Creed Aventus 100ml", price: 9500000, image_url: "https://images.unsplash.com/photo-1594035910387-fea47794261f?w=600", vendor_name: "Artisan Store 3", vendor_id: 4 },
    { id: 6, name: "Le Labo Santal 33", price: 8200000, image_url: "https://images.unsplash.com/photo-1588405748880-12d1d2a59f75?w=600", vendor_name: "Artisan Store 3", vendor_id: 4 },
    { id: 101, name: "Đắc Nhân Tâm", price: 86000, category_id: 9, category_name: "Sách", image_url: "https://images.unsplash.com/photo-1544947950-fa07a98d237f?w=600", book: { author: "Dale Carnegie", publisher: "NXB Tổng Hợp TPHCM", isbn: "9786045880753" }, stock: 120, vendor_id: 1, is_active: true, description: "Cuốn sách hay nhất mọi thời đại." },
    { id: 102, name: "MacBook Air M2", price: 27990000, category_id: 1, category_name: "Laptop", image_url: "https://images.unsplash.com/photo-1517336714731-489689fd1ca8?w=600", electronics: { brand: "Apple", warranty: 12 }, stock: 45, vendor_id: 2, is_active: true, description: "Macbook Air chip M2 cực mạnh." },
    { id: 104, name: "Áo Khoác Bomber Premium", price: 450000, category_id: 10, category_name: "Thời trang", image_url: "https://images.unsplash.com/photo-1551028719-00167b16eac5?w=600", fashion: { size: "XL", color: "Đen" }, stock: 75, vendor_id: 3, is_active: true, description: "Áo khoác bomber thiết kế hiện đại." }
  ];

  useEffect(() => {
    const loadAllData = async () => {
      setIsLoading(true);
      setLoadingRecs(true);
      let loadedProducts: any[] = [];
      
      // 1. Fetch main catalog products
      try {
        const data: any = await fetchApi("/products/", { requireAuth: false });
        loadedProducts = Array.isArray(data) ? data : data.results || [];
        setProducts(loadedProducts.length > 0 ? loadedProducts : MOCK_PRODUCTS);
      } catch (err) {
        console.error("Failed to load products, using mocks:", err);
        loadedProducts = MOCK_PRODUCTS;
        setProducts(MOCK_PRODUCTS);
      } finally {
        setIsLoading(false);
      }

      // 2. Fetch AI Recommendations (default to user_id=1 for demo if not logged in)
      try {
        const uid = user?.id || 1;
        const res: any = await fetchApi(`/ai/recommend?user_id=${uid}&limit=3`, { requireAuth: !!token });
        const recList = res.recommendations || [];
        setAiRecs(recList);

        // Fetch details for any recommended product that isn't in the loaded products list
        const missingIds = recList
          .map((r: any) => r.product_id)
          .filter((id: number) => !loadedProducts.some((p: any) => p.id === id));

        if (missingIds.length > 0) {
          const fetchedMissing = await Promise.all(
            missingIds.map(async (id: number) => {
              try {
                return await fetchApi(`/products/${id}/`, { requireAuth: false });
              } catch (e) {
                console.error(`Failed to fetch missing product ${id}:`, e);
                return null;
              }
            })
          );
          
          const validMissing = fetchedMissing.filter(p => p !== null);
          if (validMissing.length > 0) {
            setProducts(prev => {
              const existingIds = new Set(prev.map(p => p.id));
              const newProducts = validMissing.filter(p => !existingIds.has(p.id));
              return [...prev, ...newProducts];
            });
          }
        }
      } catch (err) {
        console.error("Failed to load AI recommendations:", err);
      } finally {
        setLoadingRecs(false);
      }

      // 3. Fetch active vouchers
      try {
        const data: any = await fetchApi("/vouchers/available", { requireAuth: false });
        const list = Array.isArray(data) ? data : [];
        setVouchers(list.length > 0 ? list : MOCK_VOUCHERS);
      } catch (err) {
        console.error("Failed to load vouchers, using mocks:", err);
        setVouchers(MOCK_VOUCHERS);
      } finally {
        setLoadingVouchers(false);
      }
    };
    
    loadAllData();
  }, [user, token]);

  const handleCopyVoucher = (code: string) => {
    navigator.clipboard.writeText(code);
    window.dispatchEvent(new CustomEvent("toast", { 
      detail: { type: "success", message: `Đã sao chép mã: ${code}` } 
    }));
  };

  // Map recommendation ID list to full product details + inject AI metadata
  const getAiProductDetails = (rec: any) => {
    const p = products.find((prod) => prod.id === rec.product_id) || MOCK_PRODUCTS.find((prod) => prod.id === rec.product_id);
    if (!p) return null;
    return { ...p, aiSource: rec.source, aiScore: rec.score };
  };

  return (
    <>
      <section className="hero">
        <div className="hero-content">
          <div className="ai-badge" style={{ margin: "0 auto 16px auto" }}>
            <ion-icon name="sparkles"></ion-icon> Gợi Ý Thông Minh bởi AI
          </div>
          <h1>Mua Sắm <span>Thông Minh Hơn</span></h1>
          <p>NhatVan Store mang đến trải nghiệm mua sắm được cá nhân hóa bởi AI — từ công nghệ, thời trang đến sách. Sản phẩm phù hợp nhất luôn ở đây, chờ bạn khám phá.</p>
          <button className="btn-primary" onClick={() => window.scrollTo({ top: 800, behavior: 'smooth' })}>
            Mua sắm ngay <ion-icon name="arrow-forward"></ion-icon>
          </button>
        </div>
      </section>

      {/* SECTION DANH MỤC NỔI BẬT */}
      <div className="container" style={{ marginTop: "-40px", position: "relative", zIndex: 10 }}>
        <div className="categories-grid" style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(250px, 1fr))", gap: "20px" }}>
          {[
            { icon: "laptop-outline", name: "Thiết Bị Điện Tử", desc: "Laptop, Điện thoại, Tablet, Màn hình" },
            { icon: "shirt-outline", name: "Thời Trang Hiện Đại", desc: "Quần áo, giày thể thao phong cách" },
            { icon: "book-outline", name: "Sách & Tri Thức", desc: "Sách tinh hoa khoa học & nghệ thuật sống" }
          ].map((cat, i) => (
            <div key={i} style={{ background: "rgba(255,255,255,0.03)", backdropFilter: "blur(12px)", border: "1px solid rgba(255,255,255,0.08)", padding: "24px", borderRadius: "16px", textAlign: "center", transition: "transform 0.3s" }} className="hover-lift">
              <ion-icon name={cat.icon} style={{ fontSize: "2.5rem", color: "var(--primary)", marginBottom: "12px" }}></ion-icon>
              <h3 style={{ fontSize: "1.1rem", marginBottom: "8px" }}>{cat.name}</h3>
              <p style={{ color: "var(--text-muted)", fontSize: "0.9rem", margin: 0 }}>{cat.desc}</p>
            </div>
          ))}
        </div>
      </div>

      {/* VOUCHERS SECTION */}
      <div className="container" style={{ marginTop: "40px" }}>
        <div className="section" style={{ background: "rgba(255, 255, 255, 0.01)", border: "1px solid var(--glass-border)", padding: "32px 24px", borderRadius: "24px" }}>
          <div className="section-title text-center" style={{ display: "flex", flexDirection: "column", alignItems: "center" }}>
            <div className="ai-badge" style={{ margin: "0 auto 12px auto", background: "rgba(212, 175, 55, 0.1)", color: "var(--primary)", borderColor: "var(--primary)" }}>
              <ion-icon name="ticket-outline"></ion-icon> Ưu Đãi Hôm Nay
            </div>
            <h2><ion-icon name="gift-outline" style={{ color: "var(--primary)" }}></ion-icon> Mã Giảm Giá Dành Cho Bạn</h2>
            <p>Sử dụng mã ưu đãi để tiết kiệm thêm cho mỗi đơn hàng tại NhatVan Store</p>
          </div>

          <div className="vouchers-grid">
            {loadingVouchers ? (
              Array.from({ length: 3 }).map((_, i) => (
                <div key={i} className="voucher-card" style={{ opacity: 0.5 }}>
                  <div className="voucher-left" style={{ width: "80px", height: "100px" }}><Skeleton height="100%" /></div>
                  <div className="voucher-right" style={{ flex: 1 }}><Skeleton height="20px" width="80%" /></div>
                </div>
              ))
            ) : vouchers.length === 0 ? (
              <div className="empty-state" style={{ gridColumn: "1 / -1" }}>
                <ion-icon name="ticket-outline" style={{ opacity: 0.2 }}></ion-icon>
                <p>Không có voucher nào đang hoạt động lúc này.</p>
              </div>
            ) : (
              vouchers.map((v: any) => {
                const isPercentage = v.discount_type === "percentage";
                const displayVal = isPercentage ? `${v.discount_value}%` : `${Math.round(v.discount_value / 1000)}k`;
                return (
                  <div key={v.id} className="voucher-card">
                    <div className="voucher-left">
                      <ion-icon name="ticket-outline"></ion-icon>
                      <span>{displayVal}</span>
                    </div>
                    <div className="voucher-right">
                      <div style={{ flex: 1 }}>
                        <div className="voucher-code" style={{ marginBottom: "6px" }}>{v.code}</div>
                        <p className="voucher-desc">{v.description || `Mã giảm ${isPercentage ? `${v.discount_value}%` : `${v.discount_value.toLocaleString()}đ`}`}</p>
                      </div>
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: "8px" }}>
                        <span className="voucher-min-spend">Đơn tối thiểu: {Number(v.min_order_amount).toLocaleString()}đ</span>
                        <button className="voucher-btn-copy" onClick={() => handleCopyVoucher(v.code)}>
                          Lấy mã
                        </button>
                      </div>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>
      </div>

      {/* AI RECOMMENDATIONS SECTION */}
      <div className="container" style={{ marginTop: "40px" }}>
        <div className="section" style={{ background: "rgba(212, 175, 55, 0.02)", border: "1px solid rgba(212, 175, 55, 0.12)", padding: "36px 24px", borderRadius: "24px" }}>
          <div className="section-title text-center" style={{ display: "flex", flexDirection: "column", alignItems: "center" }}>
            <div className="ai-badge" style={{ margin: "0 auto 12px auto" }}>
              <ion-icon name="sparkles"></ion-icon> AI Đề Xuất Cho Bạn
            </div>
            <h2><ion-icon name="analytics-outline" style={{ color: "var(--primary)" }}></ion-icon> Sản Phẩm Phù Hợp Với Bạn</h2>
            <p>Hệ thống AI phân tích lịch sử mua sắm và sở thích của bạn để gợi ý những sản phẩm tốt nhất.</p>
          </div>

          <div className="product-grid" style={{ marginTop: "28px" }}>
            {loadingRecs ? (
              Array.from({ length: 3 }).map((_, i) => (
                <div key={i} className="product-card" style={{ background: "rgba(255,255,255,0.02)", border: "1px solid rgba(255,255,255,0.1)" }}>
                  <Skeleton height="280px" className="mb-2" />
                  <Skeleton height="24px" width="80%" className="mb-1" />
                  <Skeleton height="16px" width="40%" className="mb-2" />
                  <Skeleton height="28px" width="60%" className="mb-2" />
                  <Skeleton height="40px" width="100%" style={{ marginTop: "auto" }} />
                </div>
              ))
            ) : aiRecs.length === 0 ? (
              <div className="empty-state" style={{ gridColumn: "1 / -1" }}>
                <ion-icon name="sparkles-outline" style={{ opacity: 0.2 }}></ion-icon>
                <p>Chưa có dữ liệu gợi ý của AI. Hãy bắt đầu xem các sản phẩm để huấn luyện AI!</p>
              </div>
            ) : (
              aiRecs.map((rec: any) => {
                const p = getAiProductDetails(rec);
                if (!p) return null;
                return <ProductCard key={p.id} product={p} />;
              })
            )}
          </div>
        </div>
      </div>

      {/* PRODUCT CATALOG (3x3 = 9 Products) */}
      <div className="container" style={{ marginTop: "20px" }}>
        <div className="section">
          <div className="section-title text-center" style={{ display: "flex", flexDirection: "column", alignItems: "center" }}>
            <h2><ion-icon name="star" style={{ color: "var(--primary)" }}></ion-icon> Sản Phẩm Nổi Bật</h2>
            <p>Những sản phẩm chất lượng, đa dạng — được cập nhật liên tục tại NhatVan Store</p>
          </div>

          <div className="product-grid">
            {isLoading
              ? Array.from({ length: 9 }).map((_, i) => (
                  <div key={i} className="product-card" style={{ background: "rgba(255,255,255,0.02)", border: "1px solid rgba(255,255,255,0.1)" }}>
                    <Skeleton height="280px" className="mb-2" />
                    <Skeleton height="24px" width="80%" className="mb-1" />
                    <Skeleton height="16px" width="40%" className="mb-2" />
                    <Skeleton height="28px" width="60%" className="mb-2" />
                    <Skeleton height="40px" width="100%" style={{ marginTop: "auto" }} />
                  </div>
                ))
              : products.map((p: any) => <ProductCard key={p.id} product={p} />)}
          </div>
          
          {!isLoading && products.length === 0 && (
            <div className="empty-state">
              <ion-icon name="cube-outline"></ion-icon>
              <h3>Chưa có sản phẩm nào</h3>
              <p>Hệ thống đang cập nhật sản phẩm mới. Vui lòng quay lại sau.</p>
            </div>
          )}
        </div>
      </div>

      {/* SECTION CAM KẾT CHẤT LƯỢNG */}
      <section style={{ padding: "80px 0", marginTop: "40px", borderTop: "1px solid rgba(255,255,255,0.05)" }}>
        <div className="container">
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(300px, 1fr))", gap: "40px", textAlign: "center" }}>
            <div>
              <ion-icon name="shield-checkmark-outline" style={{ fontSize: "3rem", color: "var(--success)", marginBottom: "16px" }}></ion-icon>
              <h3>Xác Thực Bởi AI</h3>
              <p style={{ color: "var(--text-muted)", marginTop: "10px" }}>Mọi sản phẩm đều được kiểm định bằng hệ thống nhận diện AI chống giả mạo tiên tiến nhất.</p>
            </div>
            <div>
              <ion-icon name="time-outline" style={{ fontSize: "3rem", color: "var(--primary)", marginBottom: "16px" }}></ion-icon>
              <h3>Bảo Hành Toàn Cầu 2 Năm</h3>
              <p style={{ color: "var(--text-muted)", marginTop: "10px" }}>Cam kết bảo hành chính hãng. Hỗ trợ tận tâm 24/7 ở bất kỳ đâu trên thế giới.</p>
            </div>
            <div>
              <ion-icon name="airplane-outline" style={{ fontSize: "3rem", color: "var(--warning)", marginBottom: "16px" }}></ion-icon>
              <h3>Giao Hàng Đặc Quyền</h3>
              <p style={{ color: "var(--text-muted)", marginTop: "10px" }}>Dịch vụ giao hàng VIP hỏa tốc, bảo hiểm 100% giá trị gói hàng.</p>
            </div>
          </div>
        </div>
      </section>
    </>
  );
}
