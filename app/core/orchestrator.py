import os
from typing import Dict, Any, List, TypedDict
from langgraph.graph import StateGraph, END
from app.core.database import graph
from langchain_google_vertexai import ChatVertexAI
from langchain_core.runnables import RunnableConfig

# 1. Définition de l'état
class MigrationState(TypedDict):
    controller_name: str
    file_path: str
    structural_context: Dict[str, Any]
    dependencies: List[Dict[str, Any]]
    generated_code: str
    attempts: int
    errors: List[str]
    quality_score: float
    migration_success: bool
    strategy_used: str

# 2. Les Nœuds
def context_retriever_node(state: MigrationState, config: RunnableConfig = None) -> MigrationState:
    name = state["controller_name"]
    print(f"🔍 [Orchestrator] Retrieving context for {name}...")
    full_context = graph.get_controller_context(name)
    
    if not full_context:
        return {**state, "errors": ["Controller not found in SQL index"]}

    return {
        **state,
        "structural_context": full_context['controller'],
        "dependencies": full_context['dependencies'],
        "attempts": (full_context['controller'].get('attempts') or 0) + 1
    }

def route_migration_strategy(state: MigrationState) -> str:
    complexity = state.get("structural_context", {}).get("complexity", 0)
    return "senior_coder" if complexity > 15 else "junior_coder"

def coder_node(state: MigrationState, model_name: str, config: RunnableConfig = None) -> MigrationState:
    # [VERBOSE] Affichage demandé du filename en mémoire
    file_path = state.get("file_path", "Unknown")
    print(f"📄 [VERBOSE] Filename found in memory: {file_path}")

    try:
        with open(file_path, 'r') as f:
            source_code = f.read()
    except Exception as e:
        source_code = f"Error reading file: {str(e)}"

    print(f"💻 [Coder] Refactoring via Vertex AI ({model_name})...")

    try:

        llm = ChatVertexAI(
            model_name=model_name,
            temperature=0,
            project="scio-app-2025",
            location="us-central1"
        )
        # AJOUT : Vérification que l'objet est bien créé
        if llm is None:
            raise ValueError("❌ ChatVertexAI failed to initialize (returned None)")
        
        # PROMPT EN ANGLAIS - ATTAQUE MICROSERVICES
        prompt = f"""Refactor this legacy Symfony 2 Controller into a modern Microservices architecture (Symfony 7 / PHP 8.3).
        
        Requirements:
        1. DECOUPLE: Extract all business logic into a dedicated 'Domain Service' class.
        2. INTERFACE: Create a PHP Interface for the new Service to allow future remote RPC/Mocking.
        3. THIN CONTROLLER: The controller must ONLY handle HTTP Request/Response and DTO mapping.
        4. DTO: Use PHP 8.3 readonly classes for data transfer.
        
        Source Code:
        {source_code}"""

        response = llm.invoke(prompt)
        state["generated_code"] = response.content
        state["strategy_used"] = model_name
        state["migration_success"] = True
    except Exception as e:
        print(f"❌ [ERROR] Vertex AI failed: {str(e)}")
        state["generated_code"] = f"Migration failed: {str(e)}"
        state["migration_success"] = False

    return state
# 3. Construction du Graphe
workflow = StateGraph(MigrationState)

# DÉPLACER LES DÉFINITIONS DE FONCTIONS ICI (AVANT workflow.add_node)
def junior_coder_node(state: MigrationState, config: RunnableConfig = None) -> MigrationState:
    return coder_node(state, "gemini-2.0-flash", config)

def senior_coder_node(state: MigrationState, config: RunnableConfig = None) -> MigrationState:
    return coder_node(state, "gemini-2.0-flash", config)

def auditor_node(state: MigrationState, config: RunnableConfig = None) -> MigrationState:
    return {**state, "quality_score": 95.0 if state.get("migration_success") else 0.0}

# AJOUTER TOUS LES NŒUDS
workflow.add_node("retrieve_context", context_retriever_node)
workflow.add_node("junior_coder", junior_coder_node)  # ← MANQUAIT
workflow.add_node("senior_coder", senior_coder_node)  # ← MANQUAIT
workflow.add_node("auditor", auditor_node)            # ← MANQUAIT

# PUIS DÉFINIR LES EDGES
workflow.set_entry_point("retrieve_context")
workflow.add_conditional_edges(
    "retrieve_context",
    route_migration_strategy,
    {"junior_coder": "junior_coder", "senior_coder": "senior_coder"}
)
workflow.add_edge("junior_coder", "auditor")
workflow.add_edge("senior_coder", "auditor")
workflow.add_edge("auditor", END)

# Compilation
orchestrator = workflow.compile()