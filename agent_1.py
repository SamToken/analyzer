#!/usr/bin/env python3
import anthropic
import os
import json
from dotenv import load_dotenv

load_dotenv()

client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

def analyze_code(controller_data):
    """
    Agent 1 : Détecte business logic dans un controller
    
    Input : {
        "path": "AssistantController.php",
        "content": "<?php ...",
        "lines": 1800
    }
    
    Output : {
        "business_logic_percentage": 23,
        "severity": "HIGH",
        "issues": [...]
    }
    """
    
    system_prompt = """
Tu es un expert en analyse de code PHP legacy, spécialisé en Zend Framework 3.

Ta mission : détecter la "business logic" qui ne devrait PAS être dans un controller.

Business logic inclut :
- Calculs (prix, remises, taxes, formules)
- Règles métier (éligibilité, validation business)
- Requêtes SQL directes (sans repository)
- Appels API métier (non-logging)
- Algorithmes (scoring, matching)

Réponds UNIQUEMENT en JSON valide, structure exacte :
{
  "business_logic_percentage": <nombre 0-100>,
  "severity": "LOW|MEDIUM|HIGH|CRITICAL",
  "issues": [
    {
      "type": "calculation|sql_query|api_call|business_rule|algorithm",
      "severity": "CRITICAL|HIGH|MEDIUM|LOW",
      "line_range": "début-fin",
      "description": "description courte (max 100 chars)",
      "code_snippet": "extrait pertinent (max 200 chars)",
      "should_be_in": "NomService::methode()"
    }
  ],
  "summary": "résumé global en 1 phrase"
}

RÈGLES :
- Si > 30% business logic → severity CRITICAL
- Si 20-30% → HIGH
- Si 10-20% → MEDIUM
- Si < 10% → LOW
"""
    
    user_prompt = f"""
Analyse ce controller PHP Zend 3 :

Fichier : {controller_data['path']}
Lignes : {controller_data['lines']}

Code :
```php
{controller_data['content'][:50000]}
```

Détecte TOUTE business logic et estime le pourcentage.
"""
    
    print(f"🔍 Agent 1: Analyzing {controller_data['path']}...")
    
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4000,
        temperature=0,
        system=system_prompt,
        messages=[{
            "role": "user",
            "content": user_prompt
        }]
    )
    
    text = response.content[0].text
    
    # Clean markdown
    if "```json" in text:
        text = text.split("```json")[1].split("```")[0].strip()
    
    # Parse
    try:
        result = json.loads(text)
        
        print(f"   ✓ Business logic: {result['business_logic_percentage']}%")
        print(f"   ✓ Severity: {result['severity']}")
        print(f"   ✓ Issues found: {len(result['issues'])}")
        
        return result
    
    except json.JSONDecodeError as e:
        print(f"   ✗ JSON parse error: {e}")
        print(f"   Raw response: {text[:500]}")
        raise


# TEST avec un controller réel
if __name__ == "__main__":
    # Charger AssistantController depuis ton payload
    with open("sanitized_controllers/AssistantController.php", "r") as f:
        content = f.read()
    
    test_data = {
        "path": "AssistantController.php",
        "lines": len(content.split('\n')),
        "content": content
    }
    
    result = analyze_code(test_data)
    
    # Save result
    with open("agent1_result.json", "w") as f:
        json.dump(result, f, indent=2)
    
    print("\n✅ Agent 1 complete!")
    print(f"📄 Result saved: agent1_result.json")
