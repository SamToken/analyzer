from langchain_google_vertexai import ChatVertexAI
from app.core.schema_analyzer import SchemaAnalyzer
import logging
import re

logger = logging.getLogger(__name__)

class TextToSQLGenerator:
    """Génère des requêtes SQL BigQuery depuis des questions en langage naturel"""
    
    def __init__(self):
        self.llm = ChatVertexAI(
            model_name="gemini-2.5-flash",
            temperature=0,
            project="scio-app-2025",
            location="us-central1"
        )
        self.schema_analyzer = SchemaAnalyzer()
        logger.info("TextToSQLGenerator initialized with Gemini 2.5 Pro")
    
    def generate_sql(self, question: str, dataset: str, table: str = None) -> str:
        """Génère une requête SQL BigQuery"""
        
        # Récupérer le schéma
        schema = self.schema_analyzer.get_schema(dataset, table)
        
        # Construire la référence de table correcte pour l'exemple
        if table:
            if "." in dataset:
                table_example = f"`{dataset}.{table}`"
            else:
                table_example = f"`{self.schema_analyzer.project}.{dataset}.{table}`"
        else:
            table_example = f"`{dataset}.<table_name>`"
        
        # Prompt amélioré avec sécurité renforcée
        prompt = f"""Tu es un expert SQL BigQuery EN LECTURE SEULE.

Schéma disponible:
{schema}

Question: {question}

⚠️ RÈGLES DE SÉCURITÉ ABSOLUES (NON NÉGOCIABLES):
1. TU NE DOIS JAMAIS générer de requêtes de modification (DELETE, UPDATE, INSERT, DROP, ALTER, CREATE, GRANT, TRUNCATE)
2. Si l'utilisateur demande de supprimer/modifier/ajouter des données, TU DOIS REFUSER avec: "REFUSED: Operation not allowed"
3. SEULES les requêtes de LECTURE (SELECT, WITH) sont autorisées
4. Si la question contient des mots comme "supprime", "efface", "modifie", "ajoute", "update", "delete", TU DOIS répondre: "REFUSED: Operation not allowed"

RÈGLES TECHNIQUES:
1. Syntaxe BigQuery Standard SQL UNIQUEMENT
2. Format des tables: {table_example}
3. TOUJOURS utiliser backticks avec le chemin COMPLET incluant les points
4. Ajouter LIMIT si absent (max 1000)

EXEMPLE DE SYNTAXE CORRECTE:
SELECT COUNT(*) AS total FROM {table_example} LIMIT 1000

Génère UNIQUEMENT le SQL ou "REFUSED: Operation not allowed":"""
        
        # Appeler le LLM
        logger.info(f"Generating SQL for: {question}")
        response = self.llm.invoke(prompt)
        
        # Parser le SQL
        sql = self._parse_sql(response.content)
        
        # Vérifier si le LLM a refusé pour raisons de sécurité
        if "REFUSED" in sql.upper():
            logger.warning(f"🚨 LLM refused unsafe operation: {question}")
            raise ValueError("Opération refusée : Cette requête tente de modifier/supprimer des données, ce qui est interdit.")
        
        # Corriger les références de tables
        sql = self._fix_table_references(sql, dataset, table)
        
        # Valider
        sql = self._validate_sql(sql)
        
        logger.info(f"Generated SQL: {sql}")
        return sql
    
    def _parse_sql(self, response: str) -> str:
        """Extrait le SQL de la réponse du LLM"""
        sql = response.strip()
        
        # Retirer les markdown code blocks
        if "```sql" in sql:
            sql = sql.split("```sql")[1].split("```")[0]
        elif "```" in sql:
            sql = sql.split("```")[1].split("```")[0]
        
        return sql.strip()
    
    def _fix_table_references(self, sql: str, dataset: str, table: str = None) -> str:
        """Corrige automatiquement les références de tables mal formées"""
        
        if not table:
            return sql
        
        # Construire la référence correcte
        if "." in dataset:  # Dataset public
            correct_ref = f"`{dataset}.{table}`"
        else:  # Dataset privé
            correct_ref = f"`{self.schema_analyzer.project}.{dataset}.{table}`"
        
        # Pattern pour détecter les backticks (avec ou sans points)
        # Chercher toutes les occurrences de backticks
        pattern = r'`[^`]+`'
        
        def replace_table(match):
            ref = match.group(0)
            # Si la référence contient le nom de la table
            if table.lower() in ref.lower():
                return correct_ref
            return ref
        
        sql = re.sub(pattern, replace_table, sql)
        
        logger.info(f"Fixed table references: {sql}")
        return sql
    
    def _validate_sql(self, sql: str) -> str:
        """Valide et nettoie le SQL"""
        sql = sql.strip()
        sql_upper = sql.upper()
        
        # Vérifier qu'il y a un SELECT
        if 'SELECT' not in sql_upper:
            raise ValueError("SQL invalide: pas de SELECT trouvé")
        
        # Ajouter LIMIT si absent
        if 'LIMIT' not in sql_upper:
            sql += " LIMIT 1000"
        
        return sql