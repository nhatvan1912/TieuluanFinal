"use client";
import { useState } from "react";
import { fetchApi } from "@/utils/api";
import { usePathname } from "next/navigation";

export default function ChatWidget() {
  const pathname = usePathname();
  const isAdminOrVendorPage = pathname?.startsWith("/admin") || pathname?.startsWith("/system-admin");

  if (isAdminOrVendorPage) return null;

  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<{role: string, content: string}[]>([{ role: "ai", content: "Xin chào! Tôi có thể giúp gì cho bạn hôm nay?" }]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);

  const sendMessage = async () => {
    if (!input.trim()) return;
    const userMsg = input.trim();
    setInput("");
    setMessages(prev => [...prev, { role: "user", content: userMsg }]);
    setIsLoading(true);

    try {
      const res: any = await fetchApi("/ai/chatbot", {
        method: "POST",
        body: { message: userMsg },
        requireAuth: false
      });
      setMessages(prev => [...prev, { role: "ai", content: res.response || "Xin lỗi, tôi không hiểu." }]);
    } catch (err) {
      setMessages(prev => [...prev, { role: "ai", content: "Lỗi kết nối. Vui lòng thử lại sau." }]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className={`chat-widget ${!isOpen ? "closed" : ""}`}>
      <div className="chat-header" onClick={() => setIsOpen(!isOpen)}>
        <div style={{ display: "flex", alignItems: "center" }}>
          <ion-icon name="chatbubbles-outline"></ion-icon>
          <span style={{ marginLeft: "8px" }}>Trợ lý AI</span>
        </div>
        <ion-icon name={isOpen ? "chevron-down-outline" : "chevron-up-outline"}></ion-icon>
      </div>
      {isOpen && (
        <>
          <div className="chat-body">
            {messages.map((m, i) => (
              <div key={i} className={`message ${m.role === "ai" ? "ai-message" : "user-message"}`}>
                {m.content}
              </div>
            ))}
            {isLoading && <div className="message ai-message"><ion-icon name="sync" class="spin"></ion-icon> ...</div>}
          </div>
          <div className="chat-footer">
            <input 
              value={input} 
              onChange={e => setInput(e.target.value)} 
              onKeyDown={e => e.key === "Enter" && sendMessage()} 
              placeholder="Nhập tin nhắn..." 
            />
            <button onClick={sendMessage}><ion-icon name="send"></ion-icon></button>
          </div>
        </>
      )}
    </div>
  );
}
