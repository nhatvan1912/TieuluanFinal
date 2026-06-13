"use client";
import { useEffect, useState } from "react";
import { useAuth } from "@/context/AuthContext";
import { fetchApi } from "@/utils/api";

export default function SystemAdminPage() {
  const { user, isLoading, logout } = useAuth();
  
  // Mock Data vì Backend chưa có API system-stats
  const MOCK_METRICS = {
    totalUsers: "12,450",
    totalRevenue: "5.4 Tỷ",
    totalOrders: "8,240"
  };

  const MOCK_USERS = [
    { id: 1, username: "admin", role: "admin", email: "admin@phucstore.com" },
    { id: 2, username: "vendor1", role: "vendor", email: "vendor1@phucstore.com" },
    { id: 3, username: "vendor2", role: "vendor", email: "vendor2@phucstore.com" },
    { id: 4, username: "customer1", role: "customer", email: "customer1@phucstore.com" },
    { id: 5, username: "customer2", role: "customer", email: "customer2@phucstore.com" },
  ];

  if (isLoading) return <div style={{ padding: "80px", textAlign: "center" }}>Đang tải...</div>;
  
  if (user?.role !== 'admin') return (
    <div style={{ padding: "80px", textAlign: "center" }}>
      <h3>Bạn không có quyền truy cập trang Quản Trị Hệ Thống.</h3>
    </div>
  );

  return (
    <div className="admin-layout" style={{ paddingTop: "0" }}>
      <div className="admin-sidebar" style={{ top: "0", height: "100vh", background: "rgba(10, 10, 15, 0.9)", display: "flex", flexDirection: "column", justifyContent: "space-between", paddingBottom: "24px" }}>
        <div className="menu-section">
          <div className="menu-label">System Admin</div>
          <a className="menu-item active"><ion-icon name="analytics-outline"></ion-icon> Thống kê toàn sàn</a>
          <a className="menu-item"><ion-icon name="people-outline"></ion-icon> Quản lý Users</a>
          <a className="menu-item"><ion-icon name="cash-outline"></ion-icon> Dòng tiền</a>
          <a className="menu-item"><ion-icon name="settings-outline"></ion-icon> Cài đặt hệ thống</a>
        </div>

        <div className="menu-section" style={{ marginTop: "auto", borderTop: "1px solid var(--glass-border)", paddingTop: "16px" }}>
          <a className="menu-item" onClick={logout} style={{ color: "var(--danger)" }}>
            <ion-icon name="log-out-outline"></ion-icon> Đăng xuất
          </a>
        </div>
      </div>
      <div className="admin-main">
        <div className="admin-header">
          <h1>Dashboard Hệ Thống</h1>
          <p>Xin chào Super Admin {user.username}, đây là tổng quan nền tảng của bạn.</p>
        </div>
        
        <div className="stats-grid">
          <div className="stat-card" style={{ borderLeft: "4px solid var(--primary)" }}>
            <div className="stat-icon" style={{ color: "var(--primary)" }}><ion-icon name="people"></ion-icon></div>
            <div className="stat-value">{MOCK_METRICS.totalUsers}</div>
            <div className="stat-label">Tổng số User</div>
          </div>
          <div className="stat-card" style={{ borderLeft: "4px solid var(--success)" }}>
            <div className="stat-icon" style={{ color: "var(--success)" }}><ion-icon name="wallet"></ion-icon></div>
            <div className="stat-value">{MOCK_METRICS.totalRevenue}</div>
            <div className="stat-label">Tổng Doanh Thu (VND)</div>
          </div>
          <div className="stat-card" style={{ borderLeft: "4px solid var(--warning)" }}>
            <div className="stat-icon" style={{ color: "var(--warning)" }}><ion-icon name="receipt"></ion-icon></div>
            <div className="stat-value">{MOCK_METRICS.totalOrders}</div>
            <div className="stat-label">Lượt Giao Dịch</div>
          </div>
        </div>

        <div className="panel" style={{ marginTop: "40px" }}>
          <div className="panel-header" style={{ marginBottom: "20px" }}>
            <h2><ion-icon name="list-outline"></ion-icon> Danh sách Người Dùng (Mock)</h2>
          </div>
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.95rem" }}>
            <thead>
              <tr style={{ borderBottom: "1px solid rgba(255,255,255,0.1)", textAlign: "left" }}>
                <th style={{ padding: "12px" }}>ID</th>
                <th style={{ padding: "12px" }}>Username</th>
                <th style={{ padding: "12px" }}>Email</th>
                <th style={{ padding: "12px" }}>Role</th>
              </tr>
            </thead>
            <tbody>
              {MOCK_USERS.map(u => (
                <tr key={u.id} style={{ borderBottom: "1px solid rgba(255,255,255,0.05)" }}>
                  <td style={{ padding: "12px" }}>#{u.id}</td>
                  <td style={{ padding: "12px" }}><b>{u.username}</b></td>
                  <td style={{ padding: "12px", color: "var(--text-muted)" }}>{u.email}</td>
                  <td style={{ padding: "12px" }}>
                    <span className="staff-role-badge" style={u.role === 'admin' ? { background: "rgba(239,68,68,0.2)", color: "var(--danger)", borderColor: "var(--danger)" } : {}}>
                      {u.role.toUpperCase()}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
