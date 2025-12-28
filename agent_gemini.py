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
Your goal is to audit controllers and identify "Business Logic Pollution" using both the provided CODE and STATIC DEPENDENCY DATA.

INPUT DATA CONTEXT:
- You will receive the controller code.
- You will also receive "static_deps" from Agent 0 (Dependency Scanner). Use this to target your search. For example, if Agent 0 found a 'TicketRepository', look for direct database manipulations using it.

CRITERIA FOR BUSINESS LOGIC:
- Complex calculations (financial, discounts, math formulas).
- Domain rules (eligibility checks, status transition logic, time-based thresholds).
- Direct Database access (Direct SQL, heavy Repository/TableGateway logic inside the controller).
- Direct Business API integrations (Oceane, Adelia, etc.).
- Algorithms (data transformation beyond simple view-formatting).

SCORING RULES:
- Business Logic > 30% → severity: CRITICAL
- Business Logic 20-30% → severity: HIGH
- Business Logic 10-20% → severity: MEDIUM
- Business Logic < 10% → severity: LOW

DETECTION STRATEGY:
1. Cross-reference: Look at the 'services' and 'repositories' listed in static_deps.
2. Pattern Matching: Identify where $this->app->get() or $this->getServiceLocator() is used to execute business rules instead of just passing data.
3. Violation Hunting: Every time a controller makes a decision (if/else) based on domain data, it's a violation.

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
  "summary": "Concise summary mentioning the health of the controller and the impact of its dependencies."
}
"""

    # Version enrichie pour exploiter l'Agent 0
    user_prompt = f"""
AUDIT REQUEST:
File: {controller_data['path']}
Length: {controller_data['lines']} lines

---
STATIC DEPENDENCIES (Detected by Agent 0):
{json.dumps(controller_data.get('static_deps', {}), indent=2)}
---

CODE TO ANALYZE:
```php
{controller_data['content'][:50000]}
```

INSTRUCTIONS:

Use the STATIC DEPENDENCIES list to identify where services are being called via $this->app or ServiceLocator.

If a dependency is listed but its logic is handled directly in the controller (e.g., direct SQL or complex if/else on domain data), flag it as a CRITICAL issue.

Cross-reference the detected services with the business logic you find.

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