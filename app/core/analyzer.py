import os
from .database import graph  # On importe l'instance créée dans database.py

class BusinessLogicDetector:
    @staticmethod
    def analyze_code(code: str) -> dict:
        # Ton moteur de score
        score = code.count('if') * 2 + code.count('for') * 3
        patterns = []
        if 'price' in code.lower() or 'prix' in code.lower(): patterns.append('BILLING')
        if 'SoapClient' in code: patterns.append('LEGACY_SOAP')
        
        difficulty = "EASY"
        if score > 20: difficulty = "HARD"
        if "SoapClient" in code: difficulty = "CRITICAL"
        
        return {
            "complexity": score,
            "patterns": patterns,
            "difficulty": difficulty
        }

class ProjectAnalyzer:
    def __init__(self):
        self.detector = BusinessLogicDetector()

    def run_full_analysis(self, directory: str):
        for root, _, files in os.walk(directory):
            for file in files:
                if file.endswith(".php"):
                    path = os.path.join(root, file)
                    with open(path, 'r') as f:
                        content = f.read()
                    
                    analysis = self.detector.analyze_code(content)
                    
                    # On met à jour ou on insère les infos de difficulté
                    cursor = graph.conn.cursor()
                    cursor.execute("""
                        INSERT INTO controllers (name, file_path, complexity, migration_difficulty, business_patterns)
                        VALUES (?, ?, ?, ?, ?)
                        ON CONFLICT(name) DO UPDATE SET 
                            migration_difficulty=excluded.migration_difficulty,
                            business_patterns=excluded.business_patterns,
                            complexity=excluded.complexity
                    """, (file.replace('.php', ''), path, analysis['complexity'], analysis['difficulty'], ",".join(analysis['patterns'])))
        graph.conn.commit()