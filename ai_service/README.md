# AI Service - Ecom Final

AI-powered product recommendation and chatbot service for the **ecom-final** microservice platform.

## 📋 Overview

This service implements **Chapter 3: AI Service cho tư vấn sản phẩm** with:

| Feature | Section | Technology |
|---------|---------|------------|
| **LSTM Model** | 3.4 | PyTorch - Dự đoán sản phẩm từ chuỗi hành vi |
| **Knowledge Graph** | 3.5 | Neo4j - Quan hệ sản phẩm (BUY, VIEW, SIMILAR) |
| **RAG Pipeline** | 3.6 | FAISS + Sentence Transformers |
| **Hybrid Model** | 3.7 | `final_score = w1*lstm + w2*graph + w3*rag` |
| **Recommendation API** | 3.8.1 | `GET /api/recommend?user_id=1` |
| **Chatbot API** | 3.8.2 | `POST /api/chatbot` |

## 🚀 Quick Start

### Local Development (without Docker)

```bash
# 1. Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the service
uvicorn app.main:app --reload --host 0.0.0.0 --port 8008
```

### Docker

```bash
# With Neo4j
docker-compose up -d

# Without Neo4j (LSTM + FAISS only)
docker build -t ai-service .
docker run -p 8008:8008 ai-service
```

## 📖 API Documentation

Once running, visit:
- **Swagger UI**: http://localhost:8008/docs
- **ReDoc**: http://localhost:8008/redoc

### Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Health check |
| `GET` | `/api/recommend?user_id=1` | Product recommendations |
| `POST` | `/api/chatbot` | AI chatbot consultation |
| `POST` | `/api/behavior` | Record user behavior |
| `GET` | `/api/behavior/history/{user_id}` | User behavior history |

### Example Requests

**Recommendation:**
```bash
curl http://localhost:8008/api/recommend?user_id=1&limit=5
```

**Chatbot:**
```bash
curl -X POST http://localhost:8008/api/chatbot \
  -H "Content-Type: application/json" \
  -d '{"message": "tôi cần laptop giá rẻ"}'
```

**Record Behavior:**
```bash
curl -X POST http://localhost:8008/api/behavior \
  -H "Content-Type: application/json" \
  -d '{"user_id": 1, "product_id": 101, "action": "view"}'
```

## 🔗 Integration with ecom-final

### Nginx Gateway Configuration
```nginx
location /ai/ {
    proxy_pass http://ai-service:8008/api/;
}
```

### Docker Compose (ecom-final)
Add to `infrastructure/docker-compose.yml`:
```yaml
ai-service:
  build: ../ai-service
  ports:
    - "8008:8008"
  networks:
    - ecom-network
```

## 📁 Project Structure

```
ai-service/
├── app/
│   ├── main.py              # FastAPI entry point
│   ├── config.py             # Environment configuration
│   ├── api/
│   │   ├── dependencies.py   # JWT auth & shared deps
│   │   └── routes/
│   │       ├── health.py     # Health check
│   │       ├── recommend.py  # Recommendation API
│   │       ├── chatbot.py    # Chatbot API
│   │       └── behavior.py   # Behavior tracking
│   ├── models/
│   │   ├── lstm_model.py     # PyTorch LSTM model
│   │   ├── graph_model.py    # Neo4j Cypher queries
│   │   └── schemas.py        # Pydantic schemas
│   ├── services/
│   │   ├── lstm_service.py   # LSTM inference
│   │   ├── graph_service.py  # Neo4j operations
│   │   ├── vector_service.py # FAISS vector search
│   │   ├── recommendation.py # Hybrid recommendation
│   │   ├── chatbot.py        # RAG chatbot
│   │   └── behavior.py       # Behavior tracking
│   ├── core/
│   │   ├── database.py       # DB connections
│   │   └── events.py         # Startup/shutdown
│   └── data/
│       └── sample_products.json
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── .env
```

## ✅ Checklist (Section 3.11)

- [x] Có pipeline AI rõ ràng
- [x] Có model (LSTM)
- [x] Có Graph và RAG
- [x] Có API hoạt động
