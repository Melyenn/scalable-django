# High-Availability API with DB Replication & AI Summarization
## Scalable System Design & Implementation Guide

A production-ready architecture designed for **high availability**, **fault tolerance**, **scalable read/write operations**, and **AI-powered document processing**.

---

## 1. System Architecture Overview

The system is designed with a multi-layered approach to ensure zero downtime and data integrity.

![System Architecture](./architecture_diagram.jpg)

### Core Components:
| Layer | Component | Role |
|---|---|---|
| **Traffic Management** | Nginx | Reverse proxy & load balancer with passive health checks |
| **Application** | `appNodeA`, `appNodeB` | Two identical Django API nodes running Gunicorn (horizontal scaling) |
| **Data Persistence** | PostgreSQL Master (`db-master`) | Handles all `INSERT`, `UPDATE`, `DELETE` operations |
| **Data Persistence** | PostgreSQL Slave (`db-slave`) | Dedicated to `SELECT` operations (read replica) |
| **AI Processing** | OpenRouter + Gemini-2.5-Flash | PDF text extraction & Map-Reduce summarization |

---

## 2. Key Features

### 2.1 Load Balancing & Auto-Failover (Nginx)
Nginx implements **Passive Health Checks**. If a node fails, requests are automatically rerouted in real-time.

```nginx
upstream backend {
    # max_fails=1: Marks the node as "down" after a single failure.
    # fail_timeout=10s: Keeps the node in "down" status for 10 seconds before retrying.
    server appNodeA:8000 max_fails=1 fail_timeout=10s;
    server appNodeB:8000 max_fails=1 fail_timeout=10s;
}

location /api/ {
    proxy_pass http://backend;
    
    # Auto-Failover Logic:
    # If a server returns an error or timeout, Nginx tries the next healthy node.
    proxy_next_upstream error timeout http_502 http_503 http_504;
    
    # Fast Connect Timeout: 
    # Ensures the system doesn't hang if a container is unresponsive.
    proxy_connect_timeout 2s;
    proxy_read_timeout 10s;
    
    proxy_set_header Host $http_host;
    proxy_set_header X-Real-IP $remote_addr;
}
```

### 2.2 Fault-Tolerant Database Connection (Django)
Standard DB connections can hang for minutes during network partitions. Strict timeouts ensure a **fail-fast** behavior.

```python
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": "products",
        "HOST": "db-master",
        "PORT": "5432",
        "OPTIONS": { 
            "connect_timeout": 2  # Aborts connection attempt after 2 seconds
        }
    },
    "replica": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": "products",
        "HOST": "db-slave",
        "PORT": "5432",
        "OPTIONS": { 
            "connect_timeout": 2, 
            "options": "-c statement_timeout=10000"  # Aborts long queries after 10 seconds
        }
    }
}
```

### 2.3 Intelligent Read/Write Splitting (Database Router)
A custom router that separates read and write traffic at the ORM level.

```python
class ReadWriteRouter:
    def db_for_read(self, model, **hints):
        """Route all SELECT queries to the read-replica."""
        return "replica" 
        
    def db_for_write(self, model, **hints):
        """Route all INSERT/UPDATE/DELETE queries to the master."""
        return "default"
```

### 2.4 AI-Powered PDF Summarization
An automated document processing pipeline that uses a **Map-Reduce** strategy to handle large PDF files.

**How it works:**
1. **Extract** — `pypdf` extracts raw text from uploaded PDF files.
2. **Chunk (Map)** — Text is split into token-safe chunks (~3000 words each).
3. **Summarize** — Each chunk is summarized independently via Gemini-2.5-Flash through OpenRouter API.
4. **Combine (Reduce)** — Chunk summaries are merged and a final concise summary is generated.

```python
def generate_pdf_summary(pdf_path, max_words_per_chunk=3000, limit_words=150):
    text = extract_text_from_pdf(pdf_path)
    chunks = split_text_into_chunks(text, max_words=max_words_per_chunk)
    
    if len(chunks) == 1:
        return call_api_to_summary(chunks[0], is_final=True)
    
    # Map step: summarize each chunk independently
    chunk_summaries = [call_api_to_summary(c, is_final=False) for c in chunks]
    
    # Reduce step: combine and produce final summary
    combined = "\n\n".join(chunk_summaries)
    return call_api_to_summary(combined, is_final=True)
```

### 2.5 RESTful API (Django REST Framework)
Full CRUD operations for product management with validation and per-node response tracking.

```
POST   /api/products/              → Create a product (writes to Master)
GET    /api/products/              → List all products (reads from Slave)
GET    /api/products/<id>/         → Get product detail
PATCH  /api/products/<id>/         → Partial update a product
DELETE /api/products/<id>/         → Delete a product
```

---

## 3. Tech Stack

| Category | Technology |
|---|---|
| Language | Python 3.12 |
| Framework | Django 6.0.4, Django REST Framework 3.17.1 |
| Database | PostgreSQL (Master-Slave Replication) |
| WSGI Server | Gunicorn 25.3.0 |
| Reverse Proxy | Nginx (stable-alpine) |
| AI/LLM | Gemini-2.5-Flash via OpenRouter API |
| PDF Processing | pypdf |
| Containerization | Docker, Docker Compose |

---

## 4. Project Structure

```
scalable-django-architecture/
├── docker-compose.yml          # Multi-service orchestration
├── nginx.conf                  # Load balancer configuration
├── requirements.txt
├── .env                        # API keys (OPENROUTER_API_KEY)
└── myapp/
    ├── Dockerfile              # Python 3.12-slim based image
    ├── manage.py
    ├── myapp/
    │   ├── settings.py         # DB config, router, timeouts
    │   ├── db_router.py        # Read/Write splitting logic
    │   ├── urls.py
    │   └── wsgi.py
    └── products/
        ├── models.py           # Product model with PDF upload field
        ├── views.py            # API views (CRUD)
        ├── serializers.py      # Validation + auto PDF summarization
        ├── services.py         # AI summarization pipeline
        └── urls.py
```

---

## 5. Setup & Reproduction Guide

### Prerequisites
- Docker & Docker Compose installed
- OpenRouter API key (set in `.env`)

### Phase 1: Deployment
Deploy the entire stack with a single command:
```bash
docker compose up --build -d
```

### Phase 2: Verification of High Availability
Prove the system's resilience with a controlled failure test:
```bash
# 1. Stop Node A
docker compose stop appNodeA

# 2. Send a request — Nginx auto-routes to Node B
curl -v http://localhost:8080/api/products/

# 3. Observe: response returns successfully with "processed_by": "Node_B"
```

### Phase 3: Verification of DB Replication
```bash
# 1. Write data (goes to Master)
curl -X POST http://localhost:8080/api/products/ \
     -H "Content-Type: application/json" \
     -d '{"name": "Laptop Dell XPS", "price": 1299.99}'

# 2. Read data (served from Slave replica)
curl http://localhost:8080/api/products/

# 3. Fail-Fast test: stop the slave and verify GET fails within 2 seconds
docker compose stop db-slave
curl -w "\nTotal time: %{time_total}s\n" http://localhost:8080/api/products/
```

---

## 6. API Reference

### Create Product
```bash
curl -X POST http://localhost:8080/api/products/ \
     -H "Content-Type: application/json" \
     -d '{"name": "Laptop Dell XPS", "price": 1299.99}'
```

**Response (201 Created):**
```json
{
    "success": true,
    "data": {
        "id": 1,
        "name": "Laptop Dell XPS",
        "price": "1299.99",
        "description": null,
        "created_at": "2026-05-01T02:56:46.334751Z",
        "updated_at": "2026-05-01T02:56:46.334751Z"
    },
    "processed_by": "Node_A"
}
```

### API Endpoints Summary

| Method | Endpoint | Source DB | Purpose |
|---|---|---|---|
| `POST` | `/api/products/` | Master | Create a new product |
| `GET` | `/api/products/` | Slave | List all products (scalable reads) |
| `GET` | `/api/products/<id>/` | Slave | Get product detail |
| `PATCH` | `/api/products/<id>/` | Master | Partial update a product |
| `DELETE` | `/api/products/<id>/` | Master | Delete a product |

---

## 7. Video Demo

[▶ Watch Demo on YouTube](https://youtu.be/W0skp8x7Ssg)
