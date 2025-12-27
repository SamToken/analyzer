#!/usr/bin/env python3
import anthropic
import os
import json
from dotenv import load_dotenv

load_dotenv()

client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

def generate_roadmap(analysis):
    """
    Agent 2 : Génère roadmap de refonte
    
    Input : output de Agent 1
    Output : roadmap structurée
    """
    
    system_prompt = """
Tu es un architecte logiciel expert en modernisation de code legacy PHP.

Ta mission : proposer une stratégie de refonte basée sur l'analyse reçue.

RÈGLES CRITIQUES :
- Si business_logic_percentage > 20% : Phase 0 OBLIGATOIRE (extraire business logic avant refactor UI)
- Approche incrémentale (strangler pattern, pas big bang)
- Estimation réaliste (developer avec tests)
- Prioriser sécurité (pas casser production)

Réponds UNIQUEMENT en JSON :
{
  "phase_0_required": true|false,
  "reasoning": "pourquoi Phase 0 nécessaire (3-4 phrases)",
  "total_effort_weeks": <nombre>,
  "risk_level": "LOW|MEDIUM|HIGH|CRITICAL",
  "phases": [
    {
      "phase": 0,
      "name": "Business Logic Extraction",
      "mandatory": true,
      "duration_weeks": <nombre>,
      "priority": "BLOCKING",
      "tasks": ["task 1", "task 2", ...],
      "deliverables": ["deliverable 1", ...]
    },
    {
      "phase": 1,
      "name": "Presentation Refactoring",
      "duration_weeks": <nombre>,
      "tasks": [...],
      "deliverables": [...]
    }
  ],
  "services_to_create": [
    {
      "service_name": "ServiceName",
      "methods": ["method1()", "method2()"],
      "extracts_from_lines": "début-fin"
    }
  ],
  "quick_wins": ["quick win 1", "quick win 2"],
  "critical_warnings": ["warning 1", ...]
}
"""
    
    user_prompt = f"""
Voici l'analyse d'un controller PHP legacy :

{json.dumps(analysis, indent=2)}

Génère une roadmap de refonte pragmatique, sécurisée, et incrémentale.
"""
    
    print(f"🏗️  Agent 2: Generating roadmap...")
    
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=16000,
        temperature=1,
        system=system_prompt,
        messages=[{
            "role": "user",
            "content": user_prompt
        }],
        # Deep reasoning
        thinking={
            "type": "enabled",
            "budget_tokens": 10000
        }
    )
    
    # Extraire le text block (pas thinking block)
    text = None
    for block in response.content:
        if block.type == "text":
            text = block.text
            break

    if not text:
        raise ValueError("No text block found in response")

    if "```json" in text:
        text = text.split("```json")[1].split("```")[0].strip()
    
    try:
        result = json.loads(text)
        
        print(f"   ✓ Phase 0 required: {result['phase_0_required']}")
        print(f"   ✓ Total effort: {result['total_effort_weeks']} weeks")
        print(f"   ✓ Risk level: {result['risk_level']}")
        print(f"   ✓ Services to create: {len(result.get('services_to_create', []))}")
        
        return result
    
    except json.JSONDecodeError as e:
        print(f"   ✗ JSON parse error: {e}")
        print(f"   Raw response: {text[:500]}")
        raise


# TEST avec résultat Agent 1
if __name__ == "__main__":
    # Charger résultat Agent 1
    with open("agent1_result.json", "r") as f:
        analysis = json.load(f)
    
    result = generate_roadmap(analysis)
    
    # Save result
    with open("agent2_result.json", "w") as f:
        json.dump(result, f, indent=2)
    
    print("\n✅ Agent 2 complete!")
    print(f"📄 Result saved: agent2_result.json")
