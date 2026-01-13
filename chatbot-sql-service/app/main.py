from fastapi import FastAPI, BackgroundTasks, HTTPException, APIRouter # Ajouté APIRouter
import os
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional
from app.core.text_to_sql import TextToSQLGenerator
from app.core.bigquery_client import BigQueryClient
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

sql_generator = TextToSQLGenerator()
bq_client = BigQueryClient()


#  CRÉER L'INSTANCE FASTAPI (LIGNE MANQUANTE)
app = FastAPI(
    title="Chatbot Text-to-SQL Service",
    description="Converts natural language to BigQuery SQL",
    version="1.0.0"
)
# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["Système"])
async def root():
    return {
        "service": "chatbot-sql-service",
        "status": "online"
    }

@app.get("/health", tags=["Système"])
async def health():
    return {
        "status": "healthy",
        "service": "chatbot-text-to-sql"
    }

# --- ROUTES SYSTÈME ---
@app.get("/", tags=["Système"])
async def root():
    return {
        "status": "online", 
        "database_connected": True,
        "project": "Scio Elite"
    }

@app.get("/health", tags=["Système"])
async def health():
    return {
        "status": "healthy",
        "service": "migration-orchestrator",
        "ip": "172.17.138.11",
        "port": 8001
    }

@app.post("/hello-windows")
def hello_windows(data: dict):
    """Endpoint pour recevoir un message depuis Windows"""
    return {
        "received_from_windows": data,
        "response_from_nixos": "Hello Windows! Communication OK ✅"
    }
# Models
class QueryRequest(BaseModel):
    question: str = Field(..., description="Question en langage naturel")
    dataset: str = Field(..., description="Dataset BigQuery")
    table: Optional[str] = Field(None, description="Table spécifique (optionnel)")

#  ROUTES TEXT-TO-SQL
@app.post("/api/text-to-sql/query", tags=["Text-to-SQL"])
async def query_bigquery(request: QueryRequest):
    """Question → SQL → Exécution → Résultats"""
    try:
        sql = sql_generator.generate_sql(
            question=request.question,
            dataset=request.dataset,
            table=request.table
        )
        
        results, exec_time = bq_client.execute(sql)
        
        return {
            "question": request.question,
            "sql": sql,
            "results": results,
            "row_count": len(results),
            "execution_time_ms": exec_time
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/text-to-sql/generate", tags=["Text-to-SQL"])
async def generate_sql_only(request: QueryRequest):
    """Génère uniquement le SQL sans l'exécuter"""
    try:
        sql = sql_generator.generate_sql(
            question=request.question,
            dataset=request.dataset,
            table=request.table
        )
        return {"question": request.question, "sql": sql}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/text-to-sql/datasets", tags=["Text-to-SQL"])
async def list_datasets():
    """Liste les datasets BigQuery disponibles"""
    try:
        datasets = bq_client.list_datasets()
        return {"datasets": datasets}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
