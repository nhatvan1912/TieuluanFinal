export default function Skeleton({ width = "100%", height = "20px", className = "", style = {} }: { width?: string | number, height?: string | number, className?: string, style?: any }) {
  return (
    <div 
      style={{ width, height, background: "rgba(255,255,255,0.05)", borderRadius: "8px", overflow: "hidden", position: "relative", ...style }}
      className={`skeleton-shimmer ${className}`}
    >
      <div style={{
        position: "absolute", top: 0, left: "-100%", width: "50%", height: "100%",
        background: "linear-gradient(90deg, transparent, rgba(255,255,255,0.1), transparent)",
        animation: "shimmer 1.5s infinite"
      }} />
      <style dangerouslySetInnerHTML={{__html: `
        @keyframes shimmer { 100% { left: 200%; } }
      `}} />
    </div>
  );
}
