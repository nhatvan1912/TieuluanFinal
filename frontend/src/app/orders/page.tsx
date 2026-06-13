"use client";
import { useState, useEffect } from "react";
import { fetchApi } from "@/utils/api";
import { useAuth } from "@/context/AuthContext";
import Skeleton from "@/components/Skeleton";

export default function OrdersPage() {
  const { token, isLoading } = useAuth();
  const [orders, setOrders] = useState<any[]>([]);
  const [loadingOrders, setLoadingOrders] = useState(true);

  const fetchOrders = async () => {
    if (!token) return;
    try {
      const data: any = await fetchApi("/orders/");
      setOrders(Array.isArray(data) ? data : data.results || []);
    } catch (err) {
      console.error(err);
    } finally {
      setLoadingOrders(false);
    }
  };

  useEffect(() => {
    if (!isLoading && token) {
      fetchOrders();
    } else if (!isLoading && !token) {
      setLoadingOrders(false);
    }
  }, [isLoading, token]);

  // SAGA Polling: Cập nhật orders mỗi 5s nếu có đơn đang PENDING
  useEffect(() => {
    const hasPending = orders.some(o => o.status === "PENDING" || o.status === "PAID_AND_PROCESSING");
    if (!hasPending) return;

    const interval = setInterval(() => {
      fetchOrders();
    }, 5000);
    return () => clearInterval(interval);
  }, [orders]);

  if (isLoading || loadingOrders) return (
    <div className="orders-container">
      <Skeleton height="150px" className="mb-2" />
      <Skeleton height="150px" />
    </div>
  );

  if (!token) return (
    <div className="orders-container text-center">
      <h3>Vui lòng đăng nhập để xem đơn hàng</h3>
    </div>
  );

  return (
    <div className="orders-container">
      <div className="section-title">
        <h2><ion-icon name="list-outline"></ion-icon> Lịch sử đơn hàng</h2>
        <p>Saga Polling sẽ tự động làm mới trạng thái mỗi 5 giây nếu đơn hàng đang xử lý.</p>
      </div>

      {orders.length === 0 ? (
        <div className="empty-state">
          <ion-icon name="receipt-outline"></ion-icon>
          <h3>Chưa có đơn hàng nào</h3>
          <p>Bạn chưa thực hiện giao dịch nào.</p>
        </div>
      ) : (
        orders.map((order) => (
          <div key={order.id} className="order-card">
            <div className="order-card-header">
              <h3>Đơn hàng #{order.id}</h3>
              <span className={`staff-role-badge`} style={order.status === 'PAYMENT_FAILED' ? { background: 'rgba(239,68,68,0.2)', color: 'var(--danger)', borderColor: 'var(--danger)' } : {}}>
                {order.status}
              </span>
            </div>
            <div className="order-details">
              <p>Ngày tạo: {new Date(order.created_at).toLocaleString('vi-VN')}</p>
              <p>Địa chỉ: {order.shipping_address}</p>
              <p>Tổng tiền: <b>{Number(order.final_price).toLocaleString()}đ</b></p>
            </div>
            <ul className="order-items">
              {order.items?.map((item: any) => (
                <li key={item.id}>
                  {item.product_name} - {item.quantity} x {Number(item.price).toLocaleString()}đ
                </li>
              ))}
            </ul>
          </div>
        ))
      )}
    </div>
  );
}
