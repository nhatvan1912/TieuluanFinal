"use client";
import { useState, useEffect } from "react";
import Link from "next/link";
import { useAuth } from "@/context/AuthContext";
import { useCart } from "@/context/CartContext";
import { fetchApi } from "@/utils/api";

import { usePathname } from "next/navigation";

export default function Navbar() {
  const { user, logout, token } = useAuth();
  const { items } = useCart();
  const pathname = usePathname();
  const isAdminOrVendorPage = pathname?.startsWith("/admin") || pathname?.startsWith("/system-admin");

  if (isAdminOrVendorPage) return null;
  const cartCount = items.reduce((sum, item) => sum + item.quantity, 0);

  // States for user profile modal
  const [showProfile, setShowProfile] = useState(false);
  const [profileLoading, setProfileLoading] = useState(false);
  const [profileSaving, setProfileSaving] = useState(false);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [address, setAddress] = useState("");

  // Load user profile details when modal is opened
  useEffect(() => {
    if (showProfile && token) {
      const loadProfile = async () => {
        setProfileLoading(true);
        try {
          const data: any = await fetchApi("/users/profile/me");
          setName(data.name || "");
          setEmail(data.email || "");
          setPhone(data.phone || "");
          setAddress(data.address || "");
        } catch (err: any) {
          window.dispatchEvent(new CustomEvent("toast", { 
            detail: { type: "error", message: err.message || "Không thể tải thông tin cá nhân" } 
          }));
        } finally {
          setProfileLoading(false);
        }
      };
      loadProfile();
    }
  }, [showProfile, token]);

  const handleUpdateProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setProfileSaving(true);
    try {
      await fetchApi("/users/profile/me", {
        method: "PUT",
        body: { name, phone, address }
      });
      window.dispatchEvent(new CustomEvent("toast", { 
        detail: { type: "success", message: "Cập nhật thông tin thành công!" } 
      }));
      setShowProfile(false);
    } catch (err: any) {
      window.dispatchEvent(new CustomEvent("toast", { 
        detail: { type: "error", message: err.message || "Lỗi cập nhật thông tin" } 
      }));
    } finally {
      setProfileSaving(false);
    }
  };

  return (
    <>
      <nav className="navbar glass">
        <Link href="/" className="logo" style={{ textDecoration: "none" }}>
          NhatVan Store
        </Link>
        <div className="nav-links">
          <Link href="/">Trang chủ</Link>
          <Link href="/products">Sản phẩm</Link>
          <Link href="/orders">Lịch sử</Link>
          {user?.is_vendor && <Link href="/admin">Trang quản trị</Link>}
        </div>
        <div className="nav-actions">
          {user ? (
            <div className="dropdown">
              <span className="dropdown-toggle" style={{ cursor: "pointer", display: "flex", alignItems: "center", gap: "6px" }}>
                <ion-icon name="person-circle-outline" style={{ fontSize: "1.4rem" }}></ion-icon> {user.username}
              </span>
              <div className="dropdown-menu">
                {user.role === 'admin' && <Link href="/system-admin">System Admin</Link>}
                <a href="#" onClick={(e) => { e.preventDefault(); setShowProfile(true); }}>Thông tin cá nhân</a>
                <a href="#" onClick={(e) => { e.preventDefault(); logout(); }}>Đăng xuất</a>
              </div>
            </div>
          ) : (
            <div className="nav-links">
              <Link href="/login" className="btn-secondary btn-sm">Đăng nhập</Link>
            </div>
          )}
          <Link href="/cart" className="cart-icon">
            <ion-icon name="cart"></ion-icon>
            {cartCount > 0 && <span className="badge">{cartCount}</span>}
          </Link>
        </div>
      </nav>

      {/* Profile Modal */}
      <div className={`overlay ${showProfile ? "active" : ""}`} onClick={() => setShowProfile(false)}>
        <div className="modal" onClick={(e) => e.stopPropagation()} style={{ maxWidth: "450px" }}>
          <div style={{ display: "flex", justifyContent: "between", alignItems: "center", marginBottom: "16px" }}>
            <h2 style={{ margin: 0, display: "flex", alignItems: "center", gap: "8px" }}>
              <ion-icon name="person-outline" style={{ color: "var(--primary)" }}></ion-icon> Thông tin cá nhân
            </h2>
            <button 
              onClick={() => setShowProfile(false)} 
              style={{ background: "transparent", border: "none", color: "var(--text-muted)", fontSize: "1.5rem", cursor: "pointer" }}
            >
              <ion-icon name="close"></ion-icon>
            </button>
          </div>

          {profileLoading ? (
            <div style={{ display: "flex", justifyContent: "center", padding: "40px 0" }}>
              <ion-icon name="sync" class="spin" style={{ fontSize: "2rem", color: "var(--primary)" }}></ion-icon>
            </div>
          ) : (
            <form onSubmit={handleUpdateProfile}>
              <div className="form-group">
                <label>Tên đăng nhập</label>
                <input 
                  type="text" 
                  className="form-input" 
                  value={user?.username || ""} 
                  disabled 
                  style={{ opacity: 0.6, cursor: "not-allowed" }}
                />
              </div>

              <div className="form-group">
                <label>Email</label>
                <input 
                  type="email" 
                  className="form-input" 
                  value={email} 
                  disabled 
                  style={{ opacity: 0.6, cursor: "not-allowed" }}
                />
              </div>

              <div className="form-group">
                <label>Họ và tên</label>
                <input 
                  type="text" 
                  className="form-input" 
                  placeholder="Nhập họ và tên của bạn" 
                  value={name} 
                  onChange={(e) => setName(e.target.value)}
                />
              </div>

              <div className="form-group">
                <label>Số điện thoại</label>
                <input 
                  type="text" 
                  className="form-input" 
                  placeholder="Nhập số điện thoại" 
                  value={phone} 
                  onChange={(e) => setPhone(e.target.value)}
                />
              </div>

              <div className="form-group">
                <label>Địa chỉ mặc định</label>
                <input 
                  type="text" 
                  className="form-input" 
                  placeholder="Nhập địa chỉ giao hàng mặc định" 
                  value={address} 
                  onChange={(e) => setAddress(e.target.value)}
                />
              </div>

              <div style={{ display: "flex", gap: "12px", marginTop: "24px" }}>
                <button 
                  type="button" 
                  className="btn-secondary w-100" 
                  onClick={() => setShowProfile(false)}
                >
                  Hủy
                </button>
                <button 
                  type="submit" 
                  className="btn-primary w-100" 
                  disabled={profileSaving}
                >
                  {profileSaving ? <><ion-icon name="sync" class="spin"></ion-icon> Đang lưu...</> : "Lưu thay đổi"}
                </button>
              </div>
            </form>
          )}
        </div>
      </div>
    </>
  );
}
