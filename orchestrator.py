"""
LangGraph Multi-Agent Orchestrator v2.0
Architecture: Gemini (analysis) → Claude (roadmap with thinking)
"""
import os
import sys
import json
from datetime import datetime
from typing import TypedDict, Annotated
import operator
from langgraph.graph import StateGraph, END
from dotenv import load_dotenv

# Import agents
from agent_gemini import analyze_code
from agent_2 import generate_roadmap

load_dotenv()

# ============================================================================
# 1. STATE DEFINITION
# ============================================================================

class OrchestratorState(TypedDict):
    """State partagé entre tous les agents"""
    controller_data: dict  # Input: path, content, lines
    analysis: dict         # Output Agent 1 (Gemini)
    roadmap: dict          # Output Agent 2 (Claude)
    metadata: dict         # Metadata (timestamp, version, etc.)
    error: str            # Error tracking

# ============================================================================
# 2. NODE DEFINITIONS (Agent wrappers)
# ============================================================================

def node_analyzer(state: OrchestratorState) -> dict:
    """
    Agent 1: Code Analysis (Gemini)
    Détecte business logic dans le controller
    """
    print("\n" + "="*70)
    print("🔍 Phase 1: Code Analysis (Gemini)")
    print("="*70)
    
    try:
        result = analyze_code(state["controller_data"])
        
        # Check for errors
        if result.get('severity') == 'ERROR':
            return {
                "analysis": result,
                "error": "Analysis failed"
            }
        
        return {"analysis": result}
    
    except Exception as e:
        print(f"❌ Agent 1 Error: {str(e)}")
        return {
            "analysis": {
                "business_logic_percentage": 0,
                "severity": "ERROR",
                "issues": [],
                "summary": f"Technical error: {str(e)}"
            },
            "error": str(e)
        }

def node_roadmap(state: OrchestratorState) -> dict:
    """
    Agent 2: Roadmap Generation (Claude + Thinking)
    Génère stratégie de refonte basée sur l'analyse
    """
    print("\n" + "="*70)
    print("🏗️  Phase 2: Roadmap Generation (Claude + Extended Thinking)")
    print("="*70)
    
    # Skip si analyse a échoué
    if state.get("error"):
        print("⚠️  Skipping roadmap generation due to analysis error")
        return {
            "roadmap": {
                "phase_0_required": False,
                "error": "Skipped due to analysis failure"
            }
        }
    
    try:
        result = generate_roadmap(state["analysis"])
        return {"roadmap": result}
    
    except Exception as e:
        print(f"❌ Agent 2 Error: {str(e)}")
        return {
            "roadmap": {
                "phase_0_required": False,
                "error": str(e)
            },
            "error": str(e)
        }

def node_finalize(state: OrchestratorState) -> dict:
    """
    Finalizer: Ajoute metadata et prépare output
    """
    metadata = {
        "analyzed_at": datetime.now().isoformat(),
        "orchestrator_version": "2.0.0-langgraph",
        "agents": {
            "analysis": "Gemini 2.0 Flash",
            "roadmap": "Claude Sonnet 4.5 (Extended Thinking)"
        },
        "status": "error" if state.get("error") else "success"
    }
    
    return {"metadata": metadata}

# ============================================================================
# 3. CONDITIONAL ROUTING
# ============================================================================

def should_continue_to_roadmap(state: OrchestratorState) -> str:
    """
    Décide si on continue vers roadmap ou si on arrête
    """
    if state.get("error"):
        print("🛑 Error detected, skipping to finalize")
        return "finalize"
    
    return "architect"

# ============================================================================
# 4. GRAPH CONSTRUCTION
# ============================================================================

def build_graph():
    """Construit le graph LangGraph"""
    
    workflow = StateGraph(OrchestratorState)
    
    # Add nodes
    workflow.add_node("auditor", node_analyzer)
    workflow.add_node("architect", node_roadmap)
    workflow.add_node("finalize", node_finalize)
    
    # Define edges
    workflow.set_entry_point("auditor")
    
    # Conditional routing après analyzer
    workflow.add_conditional_edges(
        "auditor",
        should_continue_to_roadmap,
        {
            "architect": "architect",
            "finalize": "finalize"
        }
    )
    
    workflow.add_edge("architect", "finalize")
    workflow.add_edge("finalize", END)
    
    return workflow.compile()

# ============================================================================
# 5. MAIN EXECUTION
# ============================================================================

def run_orchestrator(controller_file: str):
    """
    Lance l'orchestration complète
    """
    print(f"\n{'='*70}")
    print(f"🤖 LANGGRAPH MULTI-AGENT ORCHESTRATOR v2.0")
    print(f"{'='*70}")
    print(f"Architecture: Gemini (analysis) → Claude (roadmap)")
    print(f"{'='*70}\n")
    
    # Load controller
    print(f"📂 Loading: {controller_file}")
    try:
        with open(controller_file, 'r', encoding='utf-8') as f:
            content = f.read()
    except FileNotFoundError:
        print(f"❌ File not found: {controller_file}")
        sys.exit(1)
    
    controller_data = {
        "path": controller_file,
        "content": content,
        "lines": len(content.split('\n'))
    }
    
    print(f"   Lines: {controller_data['lines']}\n")
    
    # Build graph
    app = build_graph()
    
    # Initial state
    initial_state = {
        "controller_data": controller_data,
        "analysis": {},
        "roadmap": {},
        "metadata": {},
        "error": ""
    }
    
    # Execute graph
    print("🚀 Starting orchestration...\n")
    final_state = app.invoke(initial_state)
    
    # Save output
    output_file = "orchestrator_langgraph_output.json"
    
    result = {
        "metadata": final_state["metadata"],
        "file": controller_file,
        "analysis": final_state["analysis"],
        "roadmap": final_state["roadmap"]
    }
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    
    # Summary
    print(f"\n{'='*70}")
    print(f"✅ ORCHESTRATION COMPLETE")
    print(f"{'='*70}")
    
    if final_state.get("error"):
        print(f"\n⚠️  Status: ERROR")
        print(f"   Error: {final_state['error']}")
    else:
        print(f"\n📊 SUMMARY:")
        print(f"   🤖 Agent 1 (Gemini):")
        print(f"      Business Logic: {final_state['analysis']['business_logic_percentage']}%")
        print(f"      Severity: {final_state['analysis']['severity']}")
        print(f"      Issues: {len(final_state['analysis']['issues'])}")
        
        print(f"\n   🧠 Agent 2 (Claude):")
        print(f"      Phase 0 Required: {final_state['roadmap']['phase_0_required']}")
        print(f"      Total Effort: {final_state['roadmap']['total_effort_weeks']} weeks")
        print(f"      Services to Create: {len(final_state['roadmap'].get('services_to_create', []))}")
    
    print(f"\n📄 Full report saved: {output_file}\n")
    
    return final_state

# ============================================================================
# 6. CLI
# ============================================================================

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python orchestrator.py <controller_file>")
        print("Example: python orchestrator.py sanitized_controllers/AssistantController.php")
        sys.exit(1)
    
    controller_file = sys.argv[1]
    run_orchestrator(controller_file)
# ============================================================================