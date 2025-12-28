#!/usr/bin/env python3
import google.generativeai as genai
import os
import json
from dotenv import load_dotenv

# Charge les variables d'environnement (GOOGLE_API_KEY)
load_dotenv()

# Configuration du SDK Google AI
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

def analyze_code(controller_data):
    """
    Agent 1: Code Auditor
    Role: Analyzes legacy Zend controllers to detect misplaced business logic.
    Input: dict {path, content, lines}
    Output: dict {business_logic_percentage, severity, issues, summary}
    """
    
    # System prompt in English for maximum technical accuracy
    system_prompt = """
You are an elite PHP Legacy Architect, expert in Zend Framework 3 and Symfony 7 migrations.
Your goal is to audit controllers and identify "Business Logic Pollution".

CRITERIA FOR BUSINESS LOGIC:
- Complex calculations (financial, discounts, math formulas).
- Domain rules (eligibility checks, status transition logic).
- Direct Database access (SQL queries or heavy TableGateway logic).
- Direct Business API integrations.
- Algorithms (data transformation beyond simple view-formatting).

SCORING RULES:
- Business Logic > 30% → severity: CRITICAL
- Business Logic 20-30% → severity: HIGH
- Business Logic 10-20% → severity: MEDIUM
- Business Logic < 10% → severity: LOW

RESPONSE FORMAT:
You must return ONLY a valid JSON object.
{
  "business_logic_percentage": <int>,
  "severity": "LOW|MEDIUM|HIGH|CRITICAL",
  "issues": [
    {
      "type": "calculation|sql_query|api_call|business_rule|algorithm",
      "severity": "CRITICAL|HIGH|MEDIUM|LOW",
      "line_range": "start_line-end_line",
      "description": "Clear explanation of the violation",
      "code_snippet": "The relevant code snippet (max 200 chars)",
      "should_be_in": "SuggestedServiceName::suggestedMethodName()"
    }
  ],
  "summary": "A concise executive summary of the controller's health"
}
"""

    user_prompt = f"""
AUDIT REQUEST:
File: {controller_data['path']}
Length: {controller_data['lines']} lines

CODE TO ANALYZE:
```php
{controller_data['content'][:50000]}
```

Perform a thorough audit and return the JSON report.
"""

    print(f"🔍 [Agent 1 - Gemini] Starting audit for: {controller_data['path']}")

    # Initialize Gemini with JSON mode
    model = genai.GenerativeModel(
        model_name="gemini-2.5-pro",  # CORRIGÉ: modèle disponible
        generation_config={
            "temperature": 0.1,
            "response_mime_type": "application/json"
        },
        system_instruction=system_prompt
    )

    try:
        # Generate analysis
        response = model.generate_content(user_prompt)
        
        # Parse result
        result = json.loads(response.text)
        
        # Log summary for console
        print(f"   ✅ Audit complete.")
        print(f"   📊 Findings: {result['business_logic_percentage']}% logic pollution | {len(result['issues'])} issues found.")
        
        return result

    except Exception as e:
        print(f"   ❌ Agent 1 Error: {str(e)}")
        # Graceful degradation for the Orchestrator
        return {
            "business_logic_percentage": 0,
            "severity": "ERROR",
            "issues": [],
            "summary": f"Technical error during analysis: {str(e)}"
        }


# Test local si exécuté directement
if __name__ == "__main__":
    test_path = "sanitized_controllers/AssistantController.php"
    
    if os.path.exists(test_path):
        with open(test_path, "r", encoding="utf-8") as f:
            code = f.read()
        
        test_payload = {
            "path": "AssistantController.php",
            "lines": len(code.split('\n')),
            "content": code
        }
        
        # Run agent
        audit_result = analyze_code(test_payload)
        
        # Save for inspection
        with open("audit_report_gemini.json", "w", encoding="utf-8") as out:
            json.dump(audit_result, out, indent=2, ensure_ascii=False)
            
        print(f"\n📄 Report saved to audit_report_gemini.json")
    else:
        print(f"⚠️ Test file {test_path} not found. Skip test.")