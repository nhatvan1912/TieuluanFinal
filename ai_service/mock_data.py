import requests
import random
import time
from datetime import datetime
import sys
import io

# Thiết lập encoding UTF-8 cho stdout/stderr để tránh lỗi UnicodeEncodeError trên Windows
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# Cấu hình
API_URL = "http://localhost:8008/api/behavior"
TOTAL_RECORDS = 1000
ACTIONS = ["view", "click", "add_to_cart", "purchase"]
WEIGHTS = [0.5, 0.3, 0.15, 0.05] # view nhiều nhất, purchase bnh thường thấp nhất

print(f"Bắt đầu đẩy {TOTAL_RECORDS} dữ liệu giả lập (mock data)...")

success_count = 0

for i in range(TOTAL_RECORDS):
    # product_id < 20, user_id < 20 ngha l từ 1 đến 19
    user_id = random.randint(1, 19)
    product_id = random.randint(1, 19)
    
    # Chọn ngẫu nhiên c trọng số để data tự nhin hơn
    action = random.choices(ACTIONS, weights=WEIGHTS, k=1)[0]
    
    data = {
        "user_id": user_id,
        "product_id": product_id,
        "action": action,
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }
    
    try:
        response = requests.post(API_URL, json=data)
        if response.status_code == 200:
            success_count += 1
            if success_count % 100 == 0:
                print(f"Đã cập nhật {success_count}/{TOTAL_RECORDS} bản ghi...")
    except Exception as e:
        print(f"Lỗi khi gửi bản ghi {i}: {e}")
        
print(f"\nHoàn tất! Đã đẩy thành công {success_count}/{TOTAL_RECORDS} hành vi vào hệ thống.")
print("Bây giờ bạn có thể gọi API Train và kiểm tra Knowledge Graph.")
