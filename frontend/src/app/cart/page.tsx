"use client";
import { useState, useEffect } from "react";
import { useCart } from "@/context/CartContext";
import { useAuth } from "@/context/AuthContext";
import { fetchApi } from "@/utils/api";

export default function CartPage() {
  const { items, removeFromCart, updateQuantity, clearCart, isLoadingCart } = useCart();
  const { user, token } = useAuth();
  const [shippingAddress, setShippingAddress] = useState("");
  const [isCheckingOut, setIsCheckingOut] = useState(false);

  // Voucher integration states
  const [availableVouchers, setAvailableVouchers] = useState<any[]>([]);
  const [voucherCode, setVoucherCode] = useState("");
  const [appliedVouchers, setAppliedVouchers] = useState<any[]>([]);
  const [discountAmount, setDiscountAmount] = useState(0);
  const [isApplyingVoucher, setIsApplyingVoucher] = useState(false);

  const MOCK_VOUCHERS = [
    { id: 1, code: "PHUCSTORE10", description: "Giảm 10% cho toàn bộ đơn hàng", discount_type: "percentage", discount_value: 10, min_order_amount: 100000, vendor_id: null },
    { id: 2, code: "FREESHIP", description: "Miễn phí vận chuyển tối đa 30.000đ", discount_type: "fixed", discount_value: 30000, min_order_amount: 150000, vendor_id: null },
    { id: 3, code: "TECH500", description: "Giảm 500.000đ cho đơn hàng giá trị cao", discount_type: "fixed", discount_value: 500000, min_order_amount: 10000000, vendor_id: null }
  ];

  const total = items.reduce((sum, item) => sum + Number(item.price) * item.quantity, 0);

  // Load user profile address & available vouchers when page mounts/token changes
  useEffect(() => {
    if (token) {
      const fetchProfileAddress = async () => {
        try {
          const profile: any = await fetchApi("/users/profile/me");
          if (profile && profile.address) {
            setShippingAddress(profile.address);
          }
        } catch (err) {
          console.error("Failed to load user profile address for auto-fill:", err);
        }
      };

      const fetchVouchers = async () => {
        try {
          const data: any = await fetchApi("/vouchers/available", { requireAuth: false });
          setAvailableVouchers(Array.isArray(data) ? data : []);
        } catch (err) {
          console.error("Failed to fetch available vouchers, using mocks:", err);
          setAvailableVouchers(MOCK_VOUCHERS);
        }
      };

      fetchProfileAddress();
      fetchVouchers();
    } else {
      setAvailableVouchers(MOCK_VOUCHERS);
    }
  }, [token]);

  // Recalculate or validate voucher discount when cart items or total changes
  useEffect(() => {
    if (appliedVouchers.length > 0) {
      const codes = appliedVouchers.map(v => v.code);
      const reValidate = async () => {
        try {
          const data: any = await fetchApi("/vouchers/apply-multiple", {
            method: "POST",
            body: {
              codes,
              order_total: total,
              items: items.map(item => ({
                product_id: item.product_id,
                vendor_id: item.vendor_id || null,
                price: Number(item.price),
                quantity: item.quantity
              }))
            }
          });
          if (data.valid) {
            setAppliedVouchers(data.vouchers || []);
            setDiscountAmount(data.total_discount || 0);
          }
        } catch (e) {
          setAppliedVouchers([]);
          setDiscountAmount(0);
          window.dispatchEvent(new CustomEvent("toast", { 
            detail: { type: "warning", message: "Thay đổi giỏ hàng dẫn đến một số voucher không khả dụng và bị hủy áp dụng!" } 
          }));
        }
      };
      reValidate();
    }
  }, [total, items]);

  const checkAndApplyVouchers = async (codes: string[]) => {
    if (codes.length === 0) {
      setAppliedVouchers([]);
      setDiscountAmount(0);
      return;
    }
    setIsApplyingVoucher(true);
    try {
      const data: any = await fetchApi("/vouchers/apply-multiple", {
        method: "POST",
        body: {
          codes,
          order_total: total,
          items: items.map(item => ({
            product_id: item.product_id,
            vendor_id: item.vendor_id || null,
            price: Number(item.price),
            quantity: item.quantity
          }))
        }
      });
      if (data.valid) {
        setAppliedVouchers(data.vouchers || []);
        setDiscountAmount(data.total_discount || 0);
        window.dispatchEvent(new CustomEvent("toast", { 
          detail: { type: "success", message: "Áp dụng và tính toán lại voucher thành công!" } 
        }));
      }
    } catch (err: any) {
      window.dispatchEvent(new CustomEvent("toast", { 
        detail: { type: "error", message: err.message || "Voucher không hợp lệ hoặc không đủ điều kiện" } 
      }));
    } finally {
      setIsApplyingVoucher(false);
    }
  };

  const handleApplyVoucher = async () => {
    const codeToApply = voucherCode.trim().toUpperCase();
    if (!codeToApply) return;

    if (appliedVouchers.some(v => v.code === codeToApply)) {
      window.dispatchEvent(new CustomEvent("toast", { 
        detail: { type: "warning", message: "Mã giảm giá này đã được áp dụng rồi!" } 
      }));
      return;
    }

    const matchedVoucher = availableVouchers.find(v => v.code === codeToApply);
    let nextCodes: string[] = [];

    if (matchedVoucher) {
      if (matchedVoucher.vendor_id === null || matchedVoucher.vendor_id === undefined) {
        const otherCodes = appliedVouchers.filter(v => v.vendor_id !== null && v.vendor_id !== undefined).map(v => v.code);
        nextCodes = [...otherCodes, codeToApply];
      } else {
        const otherCodes = appliedVouchers.filter(v => v.vendor_id !== matchedVoucher.vendor_id).map(v => v.code);
        nextCodes = [...otherCodes, codeToApply];
      }
    } else {
      nextCodes = [...appliedVouchers.map(v => v.code), codeToApply];
    }

    await checkAndApplyVouchers(nextCodes);
    setVoucherCode("");
  };

  const handleRemoveVoucherCode = async (code: string) => {
    const nextCodes = appliedVouchers.filter(v => v.code !== code).map(v => v.code);
    await checkAndApplyVouchers(nextCodes);
  };

  const handleToggleVoucher = async (v: any) => {
    const isApplied = appliedVouchers.some(av => av.code === v.code);
    if (isApplied) {
      await handleRemoveVoucherCode(v.code);
    } else {
      let nextCodes: string[] = [];
      if (v.vendor_id === null || v.vendor_id === undefined) {
        const otherCodes = appliedVouchers.filter(av => av.vendor_id !== null && av.vendor_id !== undefined).map(av => av.code);
        nextCodes = [...otherCodes, v.code];
      } else {
        const otherCodes = appliedVouchers.filter(av => av.vendor_id !== v.vendor_id).map(av => av.code);
        nextCodes = [...otherCodes, v.code];
      }
      await checkAndApplyVouchers(nextCodes);
    }
  };

  const handleCheckout = async () => {
    if (!token) {
      window.dispatchEvent(new CustomEvent("toast", { detail: { type: "error", message: "Vui lòng đăng nhập để thanh toán" } }));
      return;
    }
    if (!shippingAddress.trim()) {
      window.dispatchEvent(new CustomEvent("toast", { detail: { type: "error", message: "Vui lòng nhập địa chỉ giao hàng" } }));
      return;
    }
    if (items.length === 0) return;

    setIsCheckingOut(true);
    try {
      await fetchApi("/orders/create", {
        method: "POST",
        body: { 
          user_id: user?.id,
          shipping_address: shippingAddress,
          voucher_codes: appliedVouchers.map(v => v.code),
          items: items.map(item => ({
            product_id: item.product_id,
            quantity: item.quantity,
            price: Number(item.price),
            product_name: item.product_name,
            vendor_id: item.vendor_id || null
          }))
        }
      });
      window.dispatchEvent(new CustomEvent("toast", { detail: { type: "success", message: "Đặt hàng thành công!" } }));
      clearCart();
      window.location.href = "/orders";
    } catch (err: any) {
      window.dispatchEvent(new CustomEvent("toast", { detail: { type: "error", message: err.message || "Lỗi thanh toán" } }));
    } finally {
      setIsCheckingOut(false);
    }
  };

  const vouchersList = availableVouchers.length > 0 ? availableVouchers : MOCK_VOUCHERS;

  return (
    <div className="cart-page">
      <div className="section-title">
        <h2><ion-icon name="cart-outline"></ion-icon> Giỏ hàng của bạn</h2>
      </div>

      {isLoadingCart ? (
        <div style={{ textAlign: "center", padding: "40px" }}><ion-icon name="sync" class="spin" style={{ fontSize: "2rem", color: "var(--primary)" }}></ion-icon></div>
      ) : items.length === 0 ? (
        <div className="empty-state">
          <ion-icon name="cart-outline"></ion-icon>
          <h3>Giỏ hàng trống</h3>
          <p>Hãy khám phá thêm các sản phẩm tuyệt vời của chúng tôi.</p>
        </div>
      ) : (
        <>
          <div className="cart-items">
            {items.map(item => (
              <div key={item.product_id} className="cart-item">
                <div className="cart-item-details">
                  <h4>{item.product_name}</h4>
                  <p>Đơn giá: {Number(item.price).toLocaleString()}đ</p>
                </div>
                <div className="cart-item-actions">
                  <div className="qty-stepper">
                    <button onClick={() => updateQuantity(item.product_id, Math.max(1, item.quantity - 1))}>-</button>
                    <span className="qty-value">{item.quantity}</span>
                    <button onClick={() => updateQuantity(item.product_id, item.quantity + 1)}>+</button>
                  </div>
                  <div className="cart-item-price">
                    {(Number(item.price) * item.quantity).toLocaleString()}đ
                  </div>
                  <button className="btn-icon-only" style={{ color: "var(--danger)" }} onClick={() => removeFromCart(item.product_id)}>
                    <ion-icon name="trash"></ion-icon>
                  </button>
                </div>
              </div>
            ))}
          </div>

          <div className="cart-summary">
            {/* Shipping Address */}
            <div className="form-group">
              <label>Địa chỉ giao hàng</label>
              <input 
                type="text" 
                className="form-input" 
                placeholder="Nhập địa chỉ của bạn" 
                value={shippingAddress}
                onChange={e => setShippingAddress(e.target.value)}
              />
            </div>

            {/* Voucher Section */}
            <div className="form-group" style={{ borderTop: "1px solid var(--glass-border)", paddingTop: "16px", marginTop: "16px" }}>
              <label style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <span>Mã giảm giá (Voucher)</span>
              </label>
              
              <div style={{ display: "flex", gap: "8px", marginTop: "6px" }}>
                <input 
                  type="text" 
                  className="form-input" 
                  placeholder="Nhập voucher..." 
                  value={voucherCode}
                  onChange={e => setVoucherCode(e.target.value.toUpperCase())}
                  style={{ textTransform: "uppercase" }}
                />
                <button 
                  type="button" 
                  className="btn-secondary" 
                  onClick={handleApplyVoucher}
                  disabled={isApplyingVoucher || !voucherCode.trim()}
                  style={{ padding: "10px 14px", height: "40px" }}
                >
                  {isApplyingVoucher ? <ion-icon name="sync" class="spin" style={{ color: "var(--primary)" }}></ion-icon> : "Áp dụng"}
                </button>
              </div>

              {/* Applied Vouchers list */}
              {appliedVouchers.length > 0 && (
                <div style={{ display: "flex", flexWrap: "wrap", gap: "8px", marginTop: "10px" }}>
                  {appliedVouchers.map((v: any) => (
                    <div 
                      key={v.code} 
                      style={{ 
                        display: "flex", 
                        alignItems: "center", 
                        gap: "6px", 
                        padding: "6px 12px", 
                        background: "rgba(34, 197, 94, 0.1)", 
                        border: "1px solid var(--success)", 
                        borderRadius: "20px",
                        fontSize: "0.8rem",
                        color: "var(--success)",
                        fontWeight: 500
                      }}
                    >
                      <span>{v.code} ({v.vendor_id ? `Shop` : "Sàn"}: -{Number(v.discount_amount).toLocaleString()}đ)</span>
                      <button 
                        type="button" 
                        onClick={() => handleRemoveVoucherCode(v.code)}
                        style={{ border: "none", background: "none", cursor: "pointer", color: "var(--success)", display: "flex", alignItems: "center", padding: 0 }}
                      >
                        <ion-icon name="close-circle" style={{ fontSize: "1rem" }}></ion-icon>
                      </button>
                    </div>
                  ))}
                </div>
              )}

              {/* Quick voucher selector */}
              {vouchersList.length > 0 && (
                <div style={{ marginTop: "16px" }}>
                  <span style={{ fontSize: "0.8rem", fontWeight: 600, color: "var(--text-secondary)", display: "block", marginBottom: "8px" }}>
                    Voucher khả dụng:
                  </span>
                  
                  {/* Admin Vouchers */}
                  {vouchersList.some((v: any) => v.vendor_id === null || v.vendor_id === undefined) && (
                    <div style={{ marginBottom: "12px" }}>
                      <span style={{ fontSize: "0.75rem", color: "var(--text-muted)", display: "block", marginBottom: "6px" }}>Voucher Hệ Thống (Sàn):</span>
                      <div style={{ display: "flex", flexWrap: "wrap", gap: "8px" }}>
                        {vouchersList.filter((v: any) => v.vendor_id === null || v.vendor_id === undefined).map((v: any) => {
                          const isApplied = appliedVouchers.some(av => av.code === v.code);
                          const isDisabled = total < v.min_order_amount;
                          return (
                            <button
                              key={v.id}
                              type="button"
                              className={`category-pill ${isApplied ? "active" : ""}`}
                              onClick={() => handleToggleVoucher(v)}
                              disabled={isDisabled}
                              style={{
                                padding: "6px 14px",
                                fontSize: "0.75rem",
                                cursor: isDisabled ? "not-allowed" : "pointer",
                                opacity: isDisabled ? 0.35 : 1,
                              }}
                              title={isDisabled ? `Đơn tối thiểu ${Number(v.min_order_amount).toLocaleString()}đ` : v.description}
                            >
                              {v.code} {isApplied && "✓"}
                            </button>
                          );
                        })}
                      </div>
                    </div>
                  )}

                  {/* Vendor Vouchers */}
                  {vouchersList.some((v: any) => v.vendor_id !== null && v.vendor_id !== undefined) && (
                    <div>
                      <span style={{ fontSize: "0.75rem", color: "var(--text-muted)", display: "block", marginBottom: "6px" }}>Voucher các Cửa Hàng:</span>
                      <div style={{ display: "flex", flexWrap: "wrap", gap: "8px" }}>
                        {vouchersList.filter((v: any) => v.vendor_id !== null && v.vendor_id !== undefined).map((v: any) => {
                          const isApplied = appliedVouchers.some(av => av.code === v.code);
                          // Check vendor subtotal
                          const vendorSubtotal = items
                            .filter(item => item.vendor_id === v.vendor_id)
                            .reduce((sum, item) => sum + Number(item.price) * item.quantity, 0);
                          const isDisabled = vendorSubtotal < v.min_order_amount || vendorSubtotal === 0;
                          
                          const VENDOR_NAMES: Record<number, string> = {
                            1: "ASUS Official Store",
                            2: "Sony Premium Center",
                            3: "Coolmate Menswear",
                            4: "Fahasa Bookstore",
                            5: "Shop ABC Official"
                          };
                          const vName = VENDOR_NAMES[v.vendor_id] || `Shop #${v.vendor_id}`;

                          return (
                            <button
                              key={v.id}
                              type="button"
                              className={`category-pill ${isApplied ? "active" : ""}`}
                              onClick={() => handleToggleVoucher(v)}
                              disabled={isDisabled}
                              style={{
                                padding: "6px 14px",
                                fontSize: "0.75rem",
                                cursor: isDisabled ? "not-allowed" : "pointer",
                                opacity: isDisabled ? 0.35 : 1,
                              }}
                              title={isDisabled ? `Đơn hàng của ${vName} tối thiểu ${Number(v.min_order_amount).toLocaleString()}đ` : `${v.description} (${vName})`}
                            >
                              {v.code} ({vName}) {isApplied && "✓"}
                            </button>
                          );
                        })}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* Price Calculations */}
            <div style={{ borderTop: "1px solid var(--glass-border)", paddingTop: "16px", marginTop: "16px" }}>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.95rem", color: "var(--text-secondary)", marginBottom: "8px" }}>
                <span>Giá tạm tính:</span>
                <span>{total.toLocaleString()}đ</span>
              </div>
              {discountAmount > 0 && (
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.95rem", color: "var(--text-secondary)", marginBottom: "8px" }}>
                  <span>Khuyến mãi giảm giá:</span>
                  <span style={{ color: "var(--danger)" }}>-{discountAmount.toLocaleString()}đ</span>
                </div>
              )}
              <div className="total" style={{ borderTop: "none", paddingTop: 0, marginTop: "8px" }}>
                <span>Tổng cộng:</span>
                <b>{(total - discountAmount).toLocaleString()}đ</b>
              </div>
            </div>

            <button className="btn-primary w-100" onClick={handleCheckout} disabled={isCheckingOut}>
              {isCheckingOut ? <><ion-icon name="sync" class="spin"></ion-icon> Đang xử lý...</> : "Thanh Toán Ngay"}
            </button>
          </div>
        </>
      )}
    </div>
  );
}
