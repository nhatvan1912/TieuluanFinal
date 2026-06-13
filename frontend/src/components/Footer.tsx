"use client";
import { usePathname } from "next/navigation";

export default function Footer() {
  const pathname = usePathname();
  const isAdminOrVendorPage = pathname?.startsWith("/admin") || pathname?.startsWith("/system-admin");

  if (isAdminOrVendorPage) return null;

  return (
    <footer className="site-footer">
      <div className="footer-grid">
        <div className="footer-col">
          <h4>Về Phúc Store</h4>
          <p>Nơi cung cấp các sản phẩm cao cấp với chất lượng được bảo chứng bởi AI và hệ thống quản lý chuẩn quốc tế.</p>
        </div>
        <div className="footer-col">
          <h4>Dịch vụ</h4>
          <a href="#">Xác thực sản phẩm</a>
          <a href="#">Chính sách bảo hành</a>
        </div>
        <div className="footer-col">
          <h4>Liên hệ</h4>
          <a href="#">Hỗ trợ 24/7</a>
          <a href="#">Hệ thống cửa hàng</a>
        </div>
      </div>
      <div className="footer-bottom">
        &copy; 2026 Phúc Store. All rights reserved.
      </div>
    </footer>
  );
}
