"use client";
import React, { createContext, useContext, useState, useEffect } from "react";
import { fetchApi } from "@/utils/api";
import { useAuth } from "./AuthContext";

export interface CartItem {
  id?: number;
  product_id: number;
  product_name: string;
  price: string | number;
  quantity: number;
  vendor_id?: number;
}

interface CartContextType {
  items: CartItem[];
  addToCart: (item: CartItem) => Promise<void>;
  removeFromCart: (productId: number) => Promise<void>;
  updateQuantity: (productId: number, quantity: number) => Promise<void>;
  clearCart: () => void;
  fetchCart: () => Promise<void>;
  isLoadingCart: boolean;
}

const CartContext = createContext<CartContextType>({} as CartContextType);

export const CartProvider = ({ children }: { children: React.ReactNode }) => {
  const { user, token } = useAuth();
  const [items, setItems] = useState<CartItem[]>([]);
  const [isLoadingCart, setIsLoadingCart] = useState(false);

  // Lấy giỏ hàng từ server nếu đã đăng nhập
  const fetchCart = async () => {
    if (user && (user.is_vendor || user.role === "vendor" || user.role === "admin")) {
      setItems([]);
      return;
    }
    if (!token || !user) {
      // Nếu chưa đăng nhập, lấy từ localStorage
      const localCart = localStorage.getItem("local_cart");
      if (localCart) {
        try {
          setItems(JSON.parse(localCart));
        } catch (e) {
          console.error("Lỗi parse local_cart", e);
          localStorage.removeItem("local_cart");
          setItems([]);
        }
      } else {
        setItems([]);
      }
      return;
    }

    setIsLoadingCart(true);
    try {
      const data: any = await fetchApi(`/cart/?user_id=${user.id}`);
      const cartItems = data.items || [];
      
      if (cartItems.length > 0) {
        // Lấy thông tin sản phẩm để ghép vào (tên, giá)
        const productsData: any = await fetchApi("/products/", { requireAuth: false });
        const products = Array.isArray(productsData) ? productsData : (productsData.results || []);
        
        const enrichedItems = cartItems.map((item: any) => {
          const product = products.find((p: any) => p.id === item.product_id);
          return {
            ...item,
            product_name: product ? product.name : "Sản phẩm không rõ",
            price: item.price !== undefined && item.price !== null && Number(item.price) > 0 ? item.price : (product ? product.price : 0),
            image: product ? product.image_url : ""
          };
        });
        setItems(enrichedItems);
      } else {
        setItems([]);
      }
    } catch (error: any) {
      if (error?.message?.includes("404")) {
        setItems([]);
      } else {
        console.error("Lỗi lấy giỏ hàng", error);
      }
    } finally {
      setIsLoadingCart(false);
    }
  };

  useEffect(() => {
    fetchCart();
  }, [token, user]);

  const addToCart = async (item: CartItem) => {
    if (user && (user.is_vendor || user.role === "vendor" || user.role === "admin")) {
      return;
    }
    if (token && user) {
      try {
        await fetchApi("/cart/add", {
          method: "POST",
          body: { 
            user_id: user.id,
            product_id: item.product_id, 
            quantity: item.quantity,
            vendor_id: item.vendor_id || null,
            price: Number(item.price)
          }
        });
        await fetchCart();
        window.dispatchEvent(new CustomEvent("toast", { detail: { type: "success", message: "Đã thêm vào giỏ hàng" } }));
      } catch (error) {
        console.error(error);
      }
    } else {
      // Offline mode
      const newItems = [...items];
      const existing = newItems.find((i) => i.product_id === item.product_id);
      if (existing) {
        existing.quantity += item.quantity;
      } else {
        newItems.push(item);
      }
      setItems(newItems);
      localStorage.setItem("local_cart", JSON.stringify(newItems));
      window.dispatchEvent(new CustomEvent("toast", { detail: { type: "success", message: "Đã thêm vào giỏ hàng (Offline)" } }));
    }
  };

  const removeFromCart = async (productId: number) => {
    if (user && (user.is_vendor || user.role === "vendor" || user.role === "admin")) {
      return;
    }
    if (token && user) {
      try {
        await fetchApi(`/cart/update`, {
          method: "PUT",
          body: { 
            user_id: user.id,
            product_id: productId, 
            quantity: 0 
          }
        });
        await fetchCart();
      } catch (error) {
        console.error(error);
      }
    } else {
      const newItems = items.filter((i) => i.product_id !== productId);
      setItems(newItems);
      localStorage.setItem("local_cart", JSON.stringify(newItems));
    }
  };

  const updateQuantity = async (productId: number, quantity: number) => {
    if (user && (user.is_vendor || user.role === "vendor" || user.role === "admin")) {
      return;
    }
    if (token && user) {
      try {
        await fetchApi(`/cart/update`, {
          method: "PUT",
          body: { 
            user_id: user.id,
            product_id: productId, 
            quantity 
          }
        });
        await fetchCart();
      } catch (error) {
        console.error(error);
      }
    } else {
      const newItems = items.map(i => i.product_id === productId ? { ...i, quantity } : i);
      setItems(newItems);
      localStorage.setItem("local_cart", JSON.stringify(newItems));
    }
  }

  const clearCart = () => {
    setItems([]);
    if (user && (user.is_vendor || user.role === "vendor" || user.role === "admin")) {
      return;
    }
    if (!token) {
      localStorage.removeItem("local_cart");
    } else if (user) {
      fetchApi(`/cart/clear?user_id=${user.id}`, { method: "DELETE" }).catch(console.error);
    }
  };

  return (
    <CartContext.Provider value={{ items, addToCart, removeFromCart, updateQuantity, clearCart, fetchCart, isLoadingCart }}>
      {children}
    </CartContext.Provider>
  );
};

export const useCart = () => useContext(CartContext);
