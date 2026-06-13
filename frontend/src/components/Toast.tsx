"use client";
import { useEffect, useState } from "react";

export default function Toast() {
  const [toast, setToast] = useState<{ type: string; message: string; visible: boolean }>({ type: "", message: "", visible: false });

  useEffect(() => {
    const handleToast = (e: any) => {
      setToast({ type: e.detail.type, message: e.detail.message, visible: true });
      setTimeout(() => setToast(prev => ({ ...prev, visible: false })), 3000);
    };
    window.addEventListener("toast", handleToast);
    return () => window.removeEventListener("toast", handleToast);
  }, []);

  return (
    <div className={`toast ${toast.type} ${toast.visible ? "show" : ""}`}>
      {toast.message}
    </div>
  );
}
