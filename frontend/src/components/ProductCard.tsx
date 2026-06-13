"use client";
import { useCart } from "@/context/CartContext";

const CATEGORY_IMAGES: Record<number, string[]> = {
  1: [ // Laptop
    "https://images.unsplash.com/photo-1496181133206-80ce9b88a853?w=500&q=80",
    "https://images.unsplash.com/photo-1541807084-5c52b6b3adef?w=500&q=80",
    "https://images.unsplash.com/photo-1525547719571-a2d4ac8945e2?w=500&q=80",
    "https://images.unsplash.com/photo-1611186871348-b1ce696e52c9?w=500&q=80",
  ],
  2: [ // Điện thoại
    "https://images.unsplash.com/photo-1511707171634-5f897ff02aa9?w=500&q=80",
    "https://images.unsplash.com/photo-1580910051074-3eb694886505?w=500&q=80",
    "https://images.unsplash.com/photo-1592750475338-74b7b21085ab?w=500&q=80",
    "https://images.unsplash.com/photo-1601784551446-20c9e07cdbdb?w=500&q=80",
  ],
  3: [ // Tai nghe
    "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=500&q=80",
    "https://images.unsplash.com/photo-1583394838336-acd977736f90?w=500&q=80",
    "https://images.unsplash.com/photo-1618366712010-f4ae9c647dcb?w=500&q=80",
    "https://images.unsplash.com/photo-1546435770-a3e426bf472b?w=500&q=80",
  ],
  4: [ // Tablet
    "https://images.unsplash.com/photo-1544244015-0df4b3ffc6b0?w=500&q=80",
    "https://images.unsplash.com/photo-1585790050230-5dd28404ccb9?w=500&q=80",
    "https://images.unsplash.com/photo-1561154464-82e9adf32764?w=500&q=80",
  ],
  5: [ // Phụ kiện
    "https://images.unsplash.com/photo-1625772452859-1c03d884dcd7?w=500&q=80",
    "https://images.unsplash.com/photo-1588872657578-7efd1f1555ed?w=500&q=80",
    "https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=500&q=80",
  ],
  6: [ // Màn hình
    "https://images.unsplash.com/photo-1527443224154-c4a3942d3acf?w=500&q=80",
    "https://images.unsplash.com/photo-1593640408182-31c228a3b4cc?w=500&q=80",
    "https://images.unsplash.com/photo-1616763355548-1b606f439f86?w=500&q=80",
  ],
  7: [ // Đồng hồ thông minh
    "https://images.unsplash.com/photo-1579586337278-3befd40fd17a?w=500&q=80",
    "https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=500&q=80",
    "https://images.unsplash.com/photo-1617043786394-f977fa12eddf?w=500&q=80",
  ],
  8: [ // Thiết bị âm thanh
    "https://images.unsplash.com/photo-1608043152269-423dbba4e7e1?w=500&q=80",
    "https://images.unsplash.com/photo-1545454675-3531b543be5d?w=500&q=80",
    "https://images.unsplash.com/photo-1558089687-f282ffcbc0d6?w=500&q=80",
  ],
  9: [ // Sách
    "https://images.unsplash.com/photo-1544947950-fa07a98d237f?w=500&q=80",
    "https://images.unsplash.com/photo-1512820790803-83ca734da794?w=500&q=80",
    "https://images.unsplash.com/photo-1495446815901-a7297e633e8d?w=500&q=80",
    "https://images.unsplash.com/photo-1524995997946-a1c2e315a42f?w=500&q=80",
  ],
  10: [ // Thời trang
    "https://images.unsplash.com/photo-1523381210434-271e8be1f52b?w=500&q=80",
    "https://images.unsplash.com/photo-1551028719-00167b16eac5?w=500&q=80",
    "https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=500&q=80",
    "https://images.unsplash.com/photo-1434389677669-e08b4cac3105?w=500&q=80",
  ],
};

const getProductImage = (product: any): string => {
  if (product.image_url) return product.image_url;
  if (product.image) return product.image;
  const catId = product.category_id || product.category?.id;
  const imgs = CATEGORY_IMAGES[catId];
  if (imgs) return imgs[product.id % imgs.length];
  return "https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=500&q=80";
};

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
          src={getProductImage(product)}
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
