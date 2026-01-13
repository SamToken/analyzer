# Analyzer - AI-Powered Legacy Modernization

> Multi-architecture platform for PHP code analysis and migration using AI/ML

[![Python](https://img.shields.io/badge/python-3.11-blue)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109-green)](https://fastapi.tiangolo.com/)
[![Vertex AI](https://img.shields.io/badge/Vertex%20AI-Gemini-orange)](https://cloud.google.com/vertex-ai)

---

## 🎯 Overview

Enterprise tool for modernizing legacy Symfony/Zend applications with AI-powered analysis and intelligent data querying.

**Two architectures:**
- 🏢 **Monolithic** (`main`): Multi-agent orchestration for deep code analysis
- 🚀 **Microservices** (`feature/microservices-split`): Production-ready distributed services

---

## 🏗️ Architecture: Monolithic (main)

LangGraph-based multi-agent system:

**Agent 1: Code Auditor** (Gemini/Claude)
- Analyzes legacy PHP controllers (Zend → Symfony 7)
- Detects Business Logic Pollution
- Calculates severity + dependencies

**Agent 2: Roadmap Generator** (Claude)
- Generates phased migration roadmaps
- Effort estimation + risk assessment

**Use case:** Deep code analysis, migration planning

---

## 🚀 Architecture: Microservices (feature branch)

Two independent services with Nginx reverse proxy:

### Service 1: Text-to-SQL Chatbot (Port 8002)

Natural language → BigQuery SQL generation

**Features:**
- Response time < 3s on 100M+ rows
- Complex queries (CASE WHEN, GROUP BY, JOINs)
- Automatic validation & security checks

**Tech:** FastAPI + Vertex AI (Gemini) + BigQuery

**Endpoints:**
```
POST /api/text-to-sql/query      # Execute query
POST /api/text-to-sql/generate   # Generate SQL only
GET  /api/text-to-sql/datasets   # List datasets
```

---

### Service 2: Migration Orchestrator (Port 8001)

AI-powered Symfony migration service

**Features:**
- Controller analysis
- Business logic extraction
- Migration roadmap generation

**Tech:** FastAPI + Vertex AI (Gemini) + LangGraph

**Endpoints:**
```
POST /migrate/{controller}   # Analyze controller
GET  /health                 # Health check
```

---

### Communication
```
Legacy PHP (Windows)
    ↓ REST API
Nginx Proxy (8080)
    ├─> /api/chatbot → Text-to-SQL (8002)
    └─> /api/migration → Migration (8001)
```

---

## 🚀 Quick Start

### Monolithic
```bash
git checkout main
pip install -r requirements.txt

# Configure .env with GOOGLE_API_KEY and ANTHROPIC_API_KEY
python orchestrator.py sanitized_controllers/YourController.php
```

### Microservices
```bash
git checkout feature/microservices-split

# Docker Compose (recommended)
docker-compose up --build

# Manual
cd chatbot-sql-service && uvicorn app.main:app --port 8002
cd migration-service && uvicorn app.main:app --port 8001
```

**Test:**
```bash
curl http://localhost:8002/health
curl -X POST http://localhost:8002/api/text-to-sql/query \
  -H "Content-Type: application/json" \
  -d '{"question": "Top 5 languages?", "dataset": "bigquery-public-data.github_repos"}'
```

---

## 🛠️ Tech Stack

| Component | Monolithic | Microservices |
|-----------|------------|---------------|
| **AI/ML** | Gemini + Claude (Anthropic) | Vertex AI (Gemini) |
| **Framework** | LangGraph | FastAPI |
| **Data** | N/A | BigQuery |
| **Deploy** | Single process | Docker Compose |

---

## 🎓 Key Learnings

- Multi-agent orchestration (LangGraph)
- Monolith → Microservices patterns
- Natural language → SQL generation
- Legacy modernization (Strangler Fig)
- Production AI/ML services