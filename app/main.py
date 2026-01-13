from fastapi import FastAPI, BackgroundTasks, HTTPException, APIRouter # Ajouté APIRouter
from app.core.database import graph
from app.core.analyzer import ProjectAnalyzer
import os
# IMPORTS POUR TEXT-TO-SQL
from pydantic import BaseModel, Field
from typing import Optional
from app.core.text_to_sql import TextToSQLGenerator
from app.core.bigquery_client import BigQueryClient

# Import de l'orchestrateur (assure-toi que le chemin est correct)
try:
    from app.core.orchestrator import orchestrator
except ImportError:
    orchestrator = None
    print("⚠️ Attention: Orchestrator non trouvé, les routes de migration seront indisponibles.")

app = FastAPI(
    title="Scio Elite - Intelligence Portal",
    description="Interface de contrôle pour l'Audit et la Migration de code Legacy",
    version="1.1.0"
)

analyzer = ProjectAnalyzer()
sql_generator = TextToSQLGenerator()
bq_client = BigQueryClient()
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

# --- ROUTES ANALYSE ---
@app.post("/analyze/scan", tags=["Audit Métier"])
async def start_analysis(path: str, background_tasks: BackgroundTasks):
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Dossier introuvable")
    background_tasks.add_task(analyzer.run_full_analysis, path)
    return {"message": f"Analyse démarrée pour {path}", "check_status_at": "/analyze/report"}

@app.get("/analyze/report", tags=["Audit Métier"])
async def get_report():
    rows = graph.get_all_controllers()
    return [dict(row) for row in rows]

# --- ROUTES MIGRATION (Utilisation du Router) ---
router = APIRouter(prefix="/migrate", tags=["Migration Orchestrator"])

@router.post("/{controller_name}")
async def migrate_controller(controller_name: str):
    # 1. On vérifie l'existence
    context = graph.get_controller_context(controller_name)
    if not context:
        raise HTTPException(status_code=404, detail="Contrôleur non trouvé.")

    # 2. On prépare l'état (On convertit explicitement en dict si besoin)
    initial_state = {
        "controller_name": controller_name,
        "file_path": context['controller']['file_path'],
        "structural_context": dict(context['controller']), # Conversion forcée en dict
        "dependencies": [dict(d) for d in context['dependencies']], # Conversion forcée en dict
        "generated_code": "",
        "attempts": 0,
        "errors": [],
        "quality_score": 0.0,
        "migration_success": False
    }

    try:
        # 3. Exécution
        final_result = orchestrator.invoke(initial_state)
        
        # 4. On nettoie la réponse pour FastAPI
        return {
            "status": "success",
            "controller": final_result["controller_name"],
            "score": final_result["quality_score"],
            "code": final_result["generated_code"]
        }
    except Exception as e:
        # Affiche l'erreur réelle dans ton terminal uvicorn
        print(f"❌ Erreur Orchestrateur: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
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
# IMPORTANT : Inclure le router dans l'application principale
app.include_router(router)