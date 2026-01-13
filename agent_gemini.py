#!/usr/bin/env python3
import google.generativeai as genai
import os
import json
import chromadb # <--- NOUVEAU
from dotenv import load_dotenv

load_dotenv()
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

class CodeAuditorAgent:
    def __init__(self):
        # Connexion à la mémoire créée par l'Agent 0
        self.chroma_client = chromadb.PersistentClient(path="./chroma_db")
        self.collection = self.chroma_client.get_collection(name="code_semantics")
        
    def get_semantic_context(self, code_content: str):
        """Interroge le 'Cerveau Mathématique' pour trouver des similarités"""
        # On cherche les 2 fichiers les plus proches sémantiquement
        results = self.collection.query(
            query_texts=[code_content],
            n_results=2
        )
        return results['documents'][0] if results['documents'] else []

    def analyze_code(self, controller_data):
        # 1. RÉCUPÉRATION DU CONTEXTE GLOBAL (Non-linéarité)
        semantic_context = self.get_semantic_context(controller_data['content'])
        
        system_prompt = """
You are an elite PHP Legacy Architect. 
Your goal is to audit controllers for "Business Logic Pollution".
You have a MEMORY of the rest of the project to help you identify patterns.
"""

        # 2. ENRICHISSEMENT DU PROMPT AVEC LA MÉMOIRE
        user_prompt = f"""
AUDIT REQUEST: File {controller_data['path']}

---
GLOBAL PROJECT CONTEXT (Found in Memory):
These other files share similar logic or dependencies:
{json.dumps(semantic_context, indent=2)}
---

STATIC DEPENDENCIES (from Agent 0):
{json.dumps(controller_data.get('static_deps', {}), indent=2)}

CODE:
{controller_data['content'][:40000]}

INSTRUCTIONS:
1. Compare the current code with the GLOBAL PROJECT CONTEXT.
2. If similar files suggest a Service exists but this controller reimplements it, flag it.
3. Return the audit in JSON.
"""

        # Config Gemini
        model = genai.GenerativeModel(
            model_name="gemini-2.5-flash", # Ou pro selon ton quota
            generation_config={"temperature": 0.1, "response_mime_type": "application/json"},
            system_instruction=system_prompt
        )

        try:
            print(f"🔍 [Agent 1 + Memory] Analyzing: {controller_data['path']}")
            response = model.generate_content(user_prompt)
            return json.loads(response.text)
        except Exception as e:
            return {"error": str(e)}

# --- TEST ---

if __name__ == "__main__":
    auditor = CodeAuditorAgent()
    
    # Chemin vers ton controller de test
    file_path = "tests/mock_controllers/UserController.php"
    
    if os.path.exists(file_path):
        with open(file_path, "r") as f:
            code = f.read()
            
        test_data = {
            "path": "UserController.php",
            "content": code,
            "static_deps": {"services": ["UserService", "UserTable"]} # On simule ce que l'Agent 0 a trouvé
        }
        
        # Lancement de l'audit
        report = auditor.analyze_code(test_data)
        
        # --- LA MODIFICATION EST ICI ---
        # Sauvegarde impérative pour l'Agent 2
        with open("audit_report_gemini.json", "w", encoding="utf-8") as out:
            json.dump(report, out, indent=2, ensure_ascii=False)
            
        print("\n✅ Rapport d'audit sauvegardé dans 'audit_report_gemini.json'")
        print("🚀 Tu peux maintenant lancer l'Agent 2 (Claude).")
    else:
        print(f"⚠️ Fichier non trouvé : {file_path}")