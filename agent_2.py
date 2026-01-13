#!/usr/bin/env python3
import anthropic
import os
import json
from dotenv import load_dotenv

load_dotenv()

# Utilisation de Claude 3.5 Sonnet avec Thinking Mode
client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

def generate_roadmap(analysis: dict, memory_context: list = None):
    """
    Agent 2 : L'Architecte (Version Symfony 7 Expert)
    Combine l'audit de l'Agent 1 et les patterns sémantiques de ChromaDB
    """
    
    # 1. Préparation du contexte sémantique (ce que Chroma a trouvé)
    memory_info = ""
    if memory_context:
        memory_info = f"""
SEMANTIC CONTEXT FROM PROJECT MEMORY (ChromaDB):
Agent 0 & 1 found similar patterns in these files:
{json.dumps(memory_context, indent=2)}
Use this to see if we can unify logic into a single Symfony Service.
"""

    system_prompt = """
You are a Lead Software Architect. Your goal is to convert a Zend Framework 3 legacy audit into a modern Symfony 7 Migration Roadmap.

STRATEGIC INSTRUCTIONS:
1. SYMFONY 7 STANDARDS: Always suggest PHP 8.3+ features (Attributes, Constructor Promotion, Strict Types).
2. REPOSITORY PATTERN: If Agent 1 detected direct SQL or DB access, your roadmap MUST include the creation of a Doctrine Repository.
3. CONTEXTUAL AWARENESS: Look at the 'SEMANTIC CONTEXT'. If multiple controllers do the same thing, suggest ONE shared Service/Trait.
4. THINKING PROCESS: Analyze dependencies first, then determine the migration order (foundation services first).

STRICT OUTPUT FORMAT:
Return ONLY a valid JSON object.
{
  "phase_0_required": boolean,
  "total_effort_weeks": integer,
  "migration_priority": 1-5,
  "risk_level": "Low|Medium|High|Critical",
  "symfony_architecture": {
      "new_services": [
          {
              "class_name": "string",
              "action": "CREATE|EXTEND",
              "responsibilities": ["list of tasks"],
              "dependencies": ["what it needs"]
          }
      ],
      "repository_needed": boolean
  },
  "step_by_step_plan": ["Step 1...", "Step 2..."],
  "architect_notes": "Technical advice for the developer"
}
"""

    user_prompt = f"""
{memory_info}

---
BUSINESS LOGIC AUDIT (Agent 1 Findings):
{json.dumps(analysis, indent=2)}
---

Generate the Symfony 7 migration strategy. 
Focus on decoupling the logic found in the audit and moving it to the 'symfony_architecture' section.
"""

    print(f"🏗️  Agent 2 Architect: Reasoning with Claude 3.5 Sonnet...")

    try:
        response = client.messages.create(
            model="claude-sonnet-4-20250514", # Version stable supportant le code complexe
            max_tokens=4000,
            temperature=0, # On veut de la précision technique, pas de créativité
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}]
        )

        # Extraction propre du JSON
        text = response.content[0].text
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0].strip()
        
        result = json.loads(text)
        
        print(f"   ✅ Roadmap Generated: Priority {result['migration_priority']} | Risk: {result['risk_level']}")
        return result

    except Exception as e:
        print(f"   ❌ Agent 2 Error: {str(e)}")
        return {"error": "Failed to generate roadmap"}

if __name__ == "__main__":
    # Test avec le rapport de ProductController que tu viens de générer
    try:
        with open("audit_report_gemini.json", "r") as f:
            analysis_data = json.load(f)
        
        # On passe aussi le contexte que tu as vu dans ton test (Product et Report)
        mock_memory = ["ProductController.php", "ReportController.php"]
        
        roadmap = generate_roadmap(analysis_data, mock_memory)
        
        with open("final_migration_roadmap.json", "w") as out:
            json.dump(roadmap, out, indent=2)
            
        print("\n✨ La Roadmap Symfony 7 est prête dans 'final_migration_roadmap.json' !")
    except FileNotFoundError:
        print("⚠️  Lance d'abord l'Agent 1 pour générer 'audit_report_gemini.json'")