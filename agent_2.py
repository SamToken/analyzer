#!/usr/bin/env python3
import anthropic
import os
import json
from dotenv import load_dotenv

load_dotenv()

client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

def generate_roadmap(analysis: dict, static_deps: dict = None):
    """
    Agent 2 : Génère roadmap de refonte
    Combine l'audit métier et la réalité technique (dépendances statiques)
    """
    # 1. Préparation du contexte des dépendances
    deps_context = ""
    if static_deps:
        deps_context = f"""
EXISTING CONTEXT (Detected by Agent 0):
The following services and repositories are ALREADY available in the application.
When suggesting new services, check if these can be reused or extended:
{json.dumps(static_deps, indent=2)}
"""

    system_prompt = """
You are an expert Software Architect specializing in PHP legacy modernization.
Your mission: propose a refactoring strategy based on the provided analysis.

GOLDEN RULES:
1. REUSE: If Agent 0 detected an existing service (e.g., 'OceaneService'), do not create a new one for the same responsibility. Propose extending it instead.
2. STRANGLE PATTERN: Do not replace everything at once. Move business logic to services, then simplify the controller.
3. BUSINESS LOGIC: If business_logic_percentage > 20%, 'phase_0_required' MUST be true.

STRICT OUTPUT FORMAT:
Return ONLY a valid JSON object. Do not include any conversational text or markdown blocks.
Required keys:
- "phase_0_required": boolean
- "total_effort_weeks": integer
- "migration_priority": integer (1-5)
- "risk_level": string ("Low" | "Medium" | "High" | "Critical")
- "services_to_create": list of objects { "service_name": string, "methods": list, "action": "CREATE" | "EXTEND" }
"""
    
    # 2. Injection du contexte dans le user_prompt
    user_prompt = f"""
CONTEXT & DEPENDENCIES (Agent 0):
{deps_context}

---
BUSINESS LOGIC AUDIT (Agent 1):
{json.dumps(analysis, indent=2)}

---
Generate a pragmatic, secure, and incremental refactoring roadmap.
Leverage existing services listed above whenever possible.
Ensure the JSON response is complete and matches the requested schema.
"""
    
    print(f"🏗️  Agent  2 Architect: Generating roadmap with Thinking mode...")
    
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
