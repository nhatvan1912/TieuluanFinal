"use client";
import { useState } from "react";
import { fetchApi } from "@/utils/api";
import { useAuth } from "@/context/AuthContext";

export default function LoginPage() {
  const { login } = useAuth();
  const [isLogin, setIsLogin] = useState(true);
  const [formData, setFormData] = useState({ username: "", password: "", email: "" });
  const [loading, setLoading] = useState(false);

  console.log("LoginPage render: isLogin =", isLogin, "loading =", loading);

  const doSubmit = async () => {
    console.log("doSubmit clicked! formData =", formData);
    setLoading(true);
    try {
      if (isLogin) {
        const res: any = await fetchApi("/users/auth/login", {
          method: "POST",
          body: { username: formData.username, password: formData.password },
          requireAuth: false
        });
        login(res.access_token, res.user);
        if (res.user.role === 'vendor' || res.user.is_vendor) {
          window.location.href = "/admin";
        } else if (res.user.role === 'admin') {
          window.location.href = "/system-admin";
        } else {
          window.location.href = "/";
        }
      } else {
        const res: any = await fetchApi("/users/auth/register", {
          method: "POST",
          body: formData,
          requireAuth: false
        });
        window.dispatchEvent(new CustomEvent("toast", { detail: { type: "success", message: "Đăng ký thành công! Vui lòng đăng nhập." } }));
        setIsLogin(true);
      }
    } catch (err: any) {
      window.dispatchEvent(new CustomEvent("toast", { detail: { type: "error", message: err.message || "Đã xảy ra lỗi" } }));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ display: "flex", justifyContent: "center", paddingTop: "60px" }}>
      <div className="modal" style={{ width: "100%", maxWidth: "400px" }}>
        <h2>{isLogin ? "Đăng Nhập" : "Đăng Ký"}</h2>
        <p style={{ color: "var(--text-muted)", marginBottom: "20px" }}>
          {isLogin ? "Đăng nhập để xem giỏ hàng và đơn hàng." : "Tạo tài khoản mới."}
        </p>
        <div className="form-wrapper" onKeyDown={(e) => { if (e.key === 'Enter') doSubmit(); }}>
          <div className="form-group">
            <label>Tên đăng nhập</label>
            <input 
              type="text" 
              className="form-input" 
              value={formData.username} 
              onChange={e => setFormData({...formData, username: e.target.value})} 
              required 
            />
          </div>
          {!isLogin && (
            <div className="form-group">
              <label>Email</label>
              <input 
                type="email" 
                className="form-input" 
                value={formData.email} 
                onChange={e => setFormData({...formData, email: e.target.value})} 
                required 
              />
            </div>
          )}
          <div className="form-group">
            <label>Mật khẩu</label>
            <input 
              type="password" 
              className="form-input" 
              value={formData.password} 
              onChange={e => setFormData({...formData, password: e.target.value})} 
              required 
            />
          </div>
          <button type="button" onClick={doSubmit} className="btn-primary w-100" disabled={loading}>
            {loading ? <ion-icon name="sync" class="spin"></ion-icon> : (isLogin ? "Đăng Nhập" : "Đăng Ký")}
          </button>
        </div>
        <div style={{ textAlign: "center", marginTop: "16px" }}>
          <a href="#" style={{ color: "var(--primary)", fontSize: "0.9rem" }} onClick={(e) => { e.preventDefault(); setIsLogin(!isLogin); }}>
            {isLogin ? "Chưa có tài khoản? Đăng ký ngay" : "Đã có tài khoản? Đăng nhập"}
          </a>
        </div>
      </div>
    </div>
  );
}
