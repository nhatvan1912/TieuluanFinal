"use client";
import { useState, useEffect } from "react";
import { fetchApi } from "@/utils/api";
import ProductCard from "@/components/ProductCard";
import Skeleton from "@/components/Skeleton";

export default function ProductsPage() {
  const [products, setProducts] = useState<any[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [selectedCategory, setSelectedCategory] = useState<"all" | "books" | "electronics" | "fashion">("all");
  const [searchTerm, setSearchTerm] = useState("");

  const MOCK_PRODUCTS = [
    { 
      id: 101, 
      name: "Đắc Nhân Tâm", 
      price: 86000, 
      category_id: 9, 
      category_name: "Sách", 
      image_url: "https://images.unsplash.com/photo-1544947950-fa07a98d237f?w=600",
      book: { author: "Dale Carnegie", publisher: "NXB Tổng Hợp TPHCM", isbn: "9786045880753" },
      stock: 120, 
      vendor_id: 1, 
      is_active: true,
      description: "Cuốn sách hay nhất mọi thời đại đưa ra những lời khuyên làm thay đổi cuộc đời."
    },
    { 
      id: 102, 
      name: "MacBook Air M2", 
      price: 27990000, 
      category_id: 1, 
      category_name: "Laptop", 
      image_url: "https://images.unsplash.com/photo-1517336714731-489689fd1ca8?w=600",
      electronics: { brand: "Apple", warranty: 12 },
      stock: 45, 
      vendor_id: 2, 
      is_active: true,
      description: "Apple MacBook Air với chip M2 cực mạnh và tiết kiệm điện."
    },
    { 
      id: 103, 
      name: "iPhone 15 Pro Max", 
      price: 34990000, 
      category_id: 2, 
      category_name: "Điện thoại", 
      image_url: "https://images.unsplash.com/photo-1510557880182-3d4d3cba35a5?w=600",
      electronics: { brand: "Apple", warranty: 12 },
      stock: 60, 
      vendor_id: 2, 
      is_active: true,
      description: "Điện thoại Apple iPhone 15 Pro Max, khung viền Titanium."
    },
    { 
      id: 104, 
      name: "Áo Khoác Bomber Premium", 
      price: 450000, 
      category_id: 10, 
      category_name: "Thời trang", 
      image_url: "https://images.unsplash.com/photo-1551028719-00167b16eac5?w=600",
      fashion: { size: "XL", color: "Đen" },
      stock: 75, 
      vendor_id: 3, 
      is_active: true,
      description: "Áo khoác bomber thiết kế hiện đại, chất liệu gió dày dặn."
    },
    { 
      id: 105, 
      name: "Giày Sneaker Streetwear", 
      price: 1200000, 
      category_id: 10, 
      category_name: "Thời trang", 
      image_url: "https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=600",
      fashion: { size: "42", color: "Đỏ Trắng" },
      stock: 30, 
      vendor_id: 3, 
      is_active: true,
      description: "Giày sneaker phong cách đường phố năng động."
    },
    {
      id: 106,
      name: "Tai nghe Sony WH-1000XM5",
      price: 7490000,
      category_id: 3,
      category_name: "Tai nghe",
      image_url: "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=600",
      electronics: { brand: "Sony", warranty: 12 },
      stock: 50,
      vendor_id: 2,
      is_active: true,
      description: "Tai nghe chụp tai chống ồn chủ động không dây đỉnh cao."
    }
  ];

  useEffect(() => {
    const loadProducts = async () => {
      try {
        const data: any = await fetchApi("/products/", { requireAuth: false });
        const productList = Array.isArray(data) ? data : data.results || [];
        setProducts(productList.length > 0 ? productList : MOCK_PRODUCTS);
      } catch (err) {
        console.error("Failed to load products, using mocks", err);
        setProducts(MOCK_PRODUCTS);
      } finally {
        setIsLoading(false);
      }
    };
    loadProducts();
  }, []);

  const matchesCategory = (p: any) => {
    if (selectedCategory === "all") return true;

    const catName = (p.category_name || p.category?.name || "").toLowerCase();
    const catId = Number(p.category_id);

    if (selectedCategory === "books") {
      return catId === 9 || catName.includes("sách") || catName.includes("book") || !!p.book;
    }
    if (selectedCategory === "fashion") {
      return catId === 10 || catName.includes("thời trang") || catName.includes("fashion") || !!p.fashion;
    }
    if (selectedCategory === "electronics") {
      // Any ID between 1 and 8 or matches electronics subfields, or isn't book/fashion
      return (
        (catId >= 1 && catId <= 8) || 
        catName.includes("laptop") || 
        catName.includes("điện thoại") || 
        catName.includes("tai nghe") || 
        catName.includes("tablet") || 
        catName.includes("phụ kiện") || 
        catName.includes("màn hình") || 
        catName.includes("đồng hồ") || 
        catName.includes("âm thanh") || 
        !!p.electronics ||
        (!p.book && !p.fashion && catId !== 9 && catId !== 10)
      );
    }
    return true;
  };

  const matchesSearch = (p: any) => {
    if (!searchTerm.trim()) return true;
    const term = searchTerm.toLowerCase();
    return (
      (p.name || "").toLowerCase().includes(term) ||
      (p.description || "").toLowerCase().includes(term)
    );
  };

  const filteredProducts = products.filter(p => matchesCategory(p) && matchesSearch(p));

  return (
    <div className="products-container">
      <div className="section-title">
        <h2>
          <ion-icon name="grid-outline" style={{ color: "var(--primary)" }}></ion-icon> Bộ sưu tập sản phẩm
        </h2>
        <p>Tìm kiếm và lọc các sản phẩm chất lượng cao của chúng tôi</p>
      </div>

      <div className="products-layout">
        {/* Sidebar */}
        <aside className="products-sidebar">
          {/* Search box section */}
          <div className="sidebar-section">
            <h3>
              <ion-icon name="search-outline"></ion-icon> Tìm kiếm
            </h3>
            <div className="form-group" style={{ marginBottom: 0 }}>
              <input
                type="text"
                className="form-input"
                placeholder="Nhập tên sản phẩm..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
              />
            </div>
          </div>

          {/* Categories choices section */}
          <div className="sidebar-section">
            <h3>
              <ion-icon name="filter-outline"></ion-icon> Danh mục
            </h3>
            <div className="sidebar-list">
              <button
                className={`sidebar-btn ${selectedCategory === "all" ? "active" : ""}`}
                onClick={() => setSelectedCategory("all")}
              >
                <ion-icon name="apps-outline"></ion-icon> Tất cả
              </button>
              <button
                className={`sidebar-btn ${selectedCategory === "books" ? "active" : ""}`}
                onClick={() => setSelectedCategory("books")}
              >
                <ion-icon name="book-outline"></ion-icon> Sách
              </button>
              <button
                className={`sidebar-btn ${selectedCategory === "electronics" ? "active" : ""}`}
                onClick={() => setSelectedCategory("electronics")}
              >
                <ion-icon name="laptop-outline"></ion-icon> Thiết bị điện tử
              </button>
              <button
                className={`sidebar-btn ${selectedCategory === "fashion" ? "active" : ""}`}
                onClick={() => setSelectedCategory("fashion")}
              >
                <ion-icon name="shirt-outline"></ion-icon> Fashion
              </button>
            </div>
          </div>
        </aside>

        {/* Products Grid */}
        <main className="products-content">
          {isLoading ? (
            <div className="product-grid">
              {Array.from({ length: 6 }).map((_, i) => (
                <div key={i} className="product-card" style={{ background: "rgba(255,255,255,0.02)", border: "1px solid rgba(255,255,255,0.1)" }}>
                  <Skeleton height="280px" className="mb-2" />
                  <Skeleton height="24px" width="80%" className="mb-1" />
                  <Skeleton height="16px" width="40%" className="mb-2" />
                  <Skeleton height="28px" width="60%" className="mb-2" />
                  <Skeleton height="40px" width="100%" style={{ marginTop: "auto" }} />
                </div>
              ))}
            </div>
          ) : filteredProducts.length === 0 ? (
            <div className="empty-state" style={{ background: "var(--bg-card)", border: "1px solid var(--glass-border)", borderRadius: "16px" }}>
              <ion-icon name="cube-outline"></ion-icon>
              <h3>Không tìm thấy sản phẩm nào</h3>
              <p>Thử điều chỉnh danh mục bộ lọc hoặc từ khóa tìm kiếm của bạn.</p>
            </div>
          ) : (
            <div className="product-grid">
              {filteredProducts.map(p => (
                <ProductCard key={p.id} product={p} />
              ))}
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
