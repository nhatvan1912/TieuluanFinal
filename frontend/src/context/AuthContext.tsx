"use client";
import React, { createContext, useContext, useState, useEffect } from "react";
import { fetchApi } from "@/utils/api";

interface User {
  id: number;
  username: string;
  email: string;
  role: string;
  is_vendor: boolean;
}

interface AuthContextType {
  user: User | null;
  token: string | null;
  login: (token: string, userData: User) => void;
  logout: () => void;
  isLoading: boolean;
}

const AuthContext = createContext<AuthContextType>({} as AuthContextType);

export const AuthProvider = ({ children }: { children: React.ReactNode }) => {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    // Khôi phục trạng thái đăng nhập từ localStorage khi load trang
    const storedToken = localStorage.getItem("token");
    const storedUser = localStorage.getItem("user");
    if (storedToken && storedUser) {
      setToken(storedToken);
      try {
        const parsedUser = JSON.parse(storedUser);
        const enrichedUser = {
          ...parsedUser,
          is_vendor: parsedUser.role === 'vendor' || parsedUser.role === 'staff' || !!parsedUser.is_vendor
        };
        setUser(enrichedUser);
      } catch (e) {
        logout();
      }
    }
    setIsLoading(false);

    // Lắng nghe sự kiện force-logout từ utils/api.ts (nếu token hết hạn)
    const handleForceLogout = () => {
      logout();
    };
    window.addEventListener("force-logout", handleForceLogout);
    return () => window.removeEventListener("force-logout", handleForceLogout);
  }, []);

  const login = (newToken: string, userData: User) => {
    const enrichedUser = {
      ...userData,
      is_vendor: userData.role === 'vendor' || userData.role === 'staff' || !!userData.is_vendor
    };
    localStorage.setItem("token", newToken);
    localStorage.setItem("user", JSON.stringify(enrichedUser));
    setToken(newToken);
    setUser(enrichedUser);
  };

  const logout = () => {
    localStorage.removeItem("token");
    localStorage.removeItem("user");
    localStorage.removeItem("local_cart");
    setToken(null);
    setUser(null);
    if (typeof window !== "undefined") {
      window.location.href = "/";
    }
  };

  return (
    <AuthContext.Provider value={{ user, token, login, logout, isLoading }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
