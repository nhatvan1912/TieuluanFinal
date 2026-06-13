"use client";
import { useCart } from "@/context/CartContext";

const VENDOR_NAMES: Record<number, string> = {
  1: "ASUS Official Store",
  2: "Sony Premium Center",
  3: "Coolmate Menswear",
  4: "Fahasa Bookstore",
  5: "Shop ABC Official"
};

const getVendorName = (id: number) => {
  return VENDOR_NAMES[id] || `Gian hàng #${id}`;
};

export default function ProductCard({ product }: { product: any }) {
  const { addToCart } = useCart();

  const price = Number(product.price);
  const originalPrice = price * 1.25; // Displays 20% discount
  const vendorName = product.vendor_name || getVendorName(product.vendor_id);

  return (
    <div className="product-card">
      {product.aiSource && (
        <div className="ai-badge" style={{ position: "absolute", top: "12px", right: "12px", zIndex: 5, margin: 0 }}>
          <ion-icon name="sparkles"></ion-icon> {product.aiSource.toUpperCase()} ({Math.round((product.aiScore || 0) * 100)}%)
        </div>
      )}
      <div className="product-img">
        <img 
          src={product.image_url || product.image || "https://images.unsplash.com/photo-1523275335684-37898b6baf30?auto=format&fit=crop&w=500&q=60"} 
          alt={product.name} 
        />
      </div>
      <div className="product-info">
        <h3>{product.name}</h3>
        <span className="vendor-name" style={{ display: "flex", alignItems: "center", gap: "4px" }}>
          <ion-icon name="storefront-outline"></ion-icon> {vendorName}
        </span>
        {product.book && (
          <div style={{ fontSize: "0.8rem", color: "var(--text-muted)", marginTop: "4px" }}>
            Tác giả: <span style={{ color: "var(--primary)", fontWeight: 500 }}>{product.book.author}</span>
          </div>
        )}
        {product.fashion && (
          <div style={{ fontSize: "0.8rem", color: "var(--text-muted)", marginTop: "4px" }}>
            Màu: <span style={{ color: "var(--primary)", fontWeight: 500 }}>{product.fashion.color}</span> | Size: <span style={{ color: "var(--primary)", fontWeight: 500 }}>{product.fashion.size}</span>
          </div>
        )}
        {product.electronics && (
          <div style={{ fontSize: "0.8rem", color: "var(--text-muted)", marginTop: "4px" }}>
            Thương hiệu: <span style={{ color: "var(--primary)", fontWeight: 500 }}>{product.electronics.brand}</span>
          </div>
        )}
        <div className="price" style={{ display: "flex", alignItems: "baseline", flexWrap: "wrap" }}>
          <span>{price.toLocaleString()}đ</span>
          <span className="price-original">{Math.round(originalPrice).toLocaleString()}đ</span>
          <span className="discount-tag">-20%</span>
        </div>
        <div className="stock">Kho: {product.stock} | Đã bán: {product.sold || 0}</div>
      </div>
      <button 
        className="btn-primary"
        onClick={() => addToCart({
          product_id: product.id,
          product_name: product.name,
          price: product.price,
          vendor_id: product.vendor_id,
          quantity: 1
        })}
      >
        <ion-icon name="cart"></ion-icon> Thêm vào giỏ
      </button>
    </div>
  );
}
