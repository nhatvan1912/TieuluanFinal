"""
Script visualize_graph.py - Hỗ trợ xuất dữ liệu Neo4j Knowledge Graph thành hình ảnh (PNG)
và trang web tương tác (HTML) để đưa vào báo cáo môn học/đồ án.

Yêu cầu cài đặt thư viện hỗ trợ vẽ trước khi chạy:
    pip install networkx matplotlib pyvis neo4j python-dotenv
"""

import os
import sys
import io

# Thiết lập encoding UTF-8 cho stdout/stderr để tránh lỗi UnicodeEncodeError trên Windows
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

from dotenv import load_dotenv
from neo4j import GraphDatabase

# Load .env từ thư mục hiện tại
load_dotenv()

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "ai_service_neo4j")

print("=== Cấu hình kết nối Neo4j ===")
print(f"URI: {NEO4J_URI}")
print(f"User: {NEO4J_USER}")
print("==============================")

# Kiểm tra thư viện vẽ
libs_missing = []
try:
    import networkx as nx
except ImportError:
    libs_missing.append("networkx")
try:
    import matplotlib.pyplot as plt
except ImportError:
    libs_missing.append("matplotlib")
try:
    from pyvis.network import Network
except ImportError:
    libs_missing.append("pyvis")

if libs_missing:
    print(f"\n[!] Thiếu thư viện vẽ đồ thị: {', '.join(libs_missing)}")
    print("Vui lòng cài đặt bằng lệnh sau trước khi chạy script này:")
    print("  pip install networkx matplotlib pyvis")
    print("\nHoặc bạn có thể dùng Neo4j Browser trực quan hơn (xem hướng dẫn đi kèm).")
    sys.exit(1)

# Lấy dữ liệu từ Neo4j
def fetch_graph_data():
    query = """
    MATCH (n)
    OPTIONAL MATCH (n)-[r]->(m)
    RETURN 
        id(n) as source_id, 
        labels(n)[0] as source_label, 
        n.id as source_name, 
        n.name as source_product_name,
        type(r) as rel_type, 
        id(m) as target_id, 
        labels(m)[0] as target_label, 
        m.id as target_name,
        m.name as target_product_name,
        r.score as rel_score
    LIMIT 200
    """
    
    nodes = {}
    edges = []
    
    try:
        driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
        driver.verify_connectivity()
        
        with driver.session() as session:
            result = session.run(query)
            for record in result:
                # Xử lý node nguồn
                s_id = record["source_id"]
                if s_id is not None and s_id not in nodes:
                    lbl = record["source_label"] or "Unknown"
                    val = record["source_product_name"] or record["source_name"] or f"Node-{s_id}"
                    nodes[s_id] = {"label": lbl, "value": f"{lbl}:{val}", "name": val}
                
                # Xử lý node đích & mối quan hệ
                t_id = record["target_id"]
                rel_type = record["rel_type"]
                if t_id is not None:
                    if t_id not in nodes:
                        lbl = record["target_label"] or "Unknown"
                        val = record["target_product_name"] or record["target_name"] or f"Node-{t_id}"
                        nodes[t_id] = {"label": lbl, "value": f"{lbl}:{val}", "name": val}
                    
                    edges.append({
                        "source": s_id,
                        "target": t_id,
                        "type": rel_type,
                        "score": record["rel_score"]
                    })
        driver.close()
        return nodes, edges
    except Exception as e:
        print(f"\n[LỖI DỮ LIỆU]: Không thể kết nối hoặc truy vấn Neo4j: {e}")
        print("Đảm bảo Neo4j của bạn đang chạy và thông tin đăng nhập trong .env là chính xác.")
        sys.exit(1)

def draw_static_graph(nodes, edges, output_png="knowledge_graph.png"):
    print("\n1. Đang tạo sơ đồ đồ thị tĩnh (PNG)...")
    G = nx.DiGraph()
    
    # Thêm nodes
    for node_id, data in nodes.items():
        G.add_node(node_id, label=data["label"], name=data["name"])
        
    # Thêm edges
    for edge in edges:
        G.add_edge(edge["source"], edge["target"], type=edge["type"])
        
    # Thiết lập kích thước ảnh lớn để nhìn rõ hơn
    plt.figure(figsize=(14, 10))
    
    # Phân loại màu sắc
    color_map = []
    for node in G.nodes():
        lbl = G.nodes[node]['label']
        if lbl == 'User':
            color_map.append('#2979FF') # Xanh dương cho User
        elif lbl == 'Product':
            color_map.append('#00E676') # Xanh lá cho Product
        else:
            color_map.append('#FF9100') # Cam cho các node khác
            
    # Tính toán layout (Spring layout giúp các node phân bố đều)
    pos = nx.spring_layout(G, k=0.35, iterations=50, seed=42)
    
    # Vẽ các nodes
    nx.draw_networkx_nodes(G, pos, node_color=color_map, node_size=1000, alpha=0.9)
    
    # Vẽ các nhãn của nodes
    labels = nx.get_node_attributes(G, 'name')
    # Thêm tiền tố loại node để phân biệt rõ trong báo cáo
    for nid in labels:
        lbl_type = G.nodes[nid]['label']
        labels[nid] = f"{lbl_type}\n({labels[nid]})"
    
    nx.draw_networkx_labels(G, pos, labels=labels, font_size=8, font_family='sans-serif', font_weight='bold')
    
    # Vẽ các edges theo các kiểu đường khác nhau tùy thuộc vào loại relationship
    edge_types = set([e['type'] for e in edges])
    colors = ['#29B6F6', '#FF7043', '#AB47BC', '#26A69A'] # Màu cho VIEW, BUY, CART, SIMILAR
    edge_color_dict = {}
    for i, t in enumerate(edge_types):
        edge_color_dict[t] = colors[i % len(colors)]
        
    for etype in edge_types:
        edgelist = [(e['source'], e['target']) for e in edges if e['type'] == etype]
        color = edge_color_dict.get(etype, '#9E9E9E')
        nx.draw_networkx_edges(
            G, pos, 
            edgelist=edgelist, 
            edge_color=color, 
            arrowsize=12, 
            width=1.5, 
            label=etype,
            connectionstyle="arc3,rad=0.1" # Vẽ đường cong nhẹ tránh đè nhau
        )
        
    # Tạo chú thích (Legend)
    from matplotlib.lines import Line2D
    legend_elements = [
        Line2D([0], [0], marker='o', color='w', markerfacecolor='#2979FF', markersize=12, label='Node: User'),
        Line2D([0], [0], marker='o', color='w', markerfacecolor='#00E676', markersize=12, label='Node: Product'),
    ]
    for etype, color in edge_color_dict.items():
        legend_elements.append(Line2D([0], [0], color=color, lw=2, label=f"Relation: {etype}"))
        
    plt.legend(handles=legend_elements, loc='upper right', frameon=True, shadow=True, facecolor='#F5F5F5')
    plt.title("E-Commerce Knowledge Graph Visualization (Neo4j)", fontsize=14, fontweight='bold', pad=20)
    plt.axis('off')
    plt.tight_layout()
    plt.savefig(output_png, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"[OK] Đã lưu sơ đồ đồ thị tĩnh tại: {os.path.abspath(output_png)}")

def draw_interactive_graph(nodes, edges, output_html="knowledge_graph.html"):
    print("\n2. Đang tạo đồ thị tương tác HTML (Pyvis)...")
    
    # Khởi tạo đồ thị Pyvis, chế độ dark mode cho hiện đại
    net = Network(height="750px", width="100%", bgcolor="#222222", font_color="white", directed=True)
    
    # Thiết lập tùy chọn lực vật lý để các node bay nhảy mượt mà
    net.barnes_hut()
    
    # Thêm nodes với tùy chỉnh chi tiết màu sắc, tooltip hover
    for node_id, data in nodes.items():
        lbl = data["label"]
        name = data["name"]
        
        if lbl == 'User':
            color = '#2979FF'
            shape = 'dot'
        elif lbl == 'Product':
            color = '#00E676'
            shape = 'square'
        else:
            color = '#FF9100'
            shape = 'triangle'
            
        title_hover = f"<b>Loại:</b> {lbl}<br><b>ID/Tên:</b> {name}"
        net.add_node(node_id, label=f"{lbl}: {name}", title=title_hover, color=color, shape=shape, size=20)
        
    # Thêm edges
    edge_colors = {
        'BUY': '#FF7043',
        'VIEW': '#29B6F6',
        'ADD_TO_CART': '#AB47BC',
        'SIMILAR': '#FFEB3B'
    }
    
    for edge in edges:
        etype = edge["type"]
        color = edge_colors.get(etype, '#9E9E9E')
        title_hover = f"Mối quan hệ: {etype}"
        if edge["score"] is not None:
            title_hover += f"<br>Score: {edge['score']}"
            
        net.add_edge(edge["source"], edge["target"], label=etype, color=color, title=title_hover, width=2)
        
    # Lưu file html
    net.write_html(output_html)
    print(f"[OK] Đã lưu đồ thị tương tác HTML tại: {os.path.abspath(output_html)}")
    print("Mẹo: Hãy nhấp đúp vào file HTML này để mở trên trình duyệt, kéo thả và zoom thoải mái!")

if __name__ == "__main__":
    print("Bắt đầu truy vấn dữ liệu từ cơ sở dữ liệu Neo4j...")
    nodes, edges = fetch_graph_data()
    print(f"-> Đã tải thành công {len(nodes)} nodes và {len(edges)} edges.")
    
    if len(nodes) == 0:
        print("\n[!] Cảnh báo: Cơ sở dữ liệu trống hoặc không có mối quan hệ nào!")
        print("Hãy chạy api behavior (hoặc chạy python mock_data.py) để nạp dữ liệu hành vi trước khi vẽ.")
        sys.exit(0)
        
    draw_static_graph(nodes, edges)
    draw_interactive_graph(nodes, edges)
    print("\n=== HOÀN TẤT VẼ ĐỒ THỊ ===")
    print("Báo cáo của bạn có thể sử dụng:")
    print("  1. File hình ảnh tĩnh 'knowledge_graph.png' (chèn trực tiếp vào Word/Slide).")
    print("  2. File tương tác 'knowledge_graph.html' (dùng trình chiếu trực tiếp bằng trình duyệt khi bảo vệ).")
