from google.cloud import bigquery
from typing import Optional, Dict
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class SchemaAnalyzer:
    """Analyse et récupère les schémas BigQuery"""
    
    def __init__(self, project: str = "scio-app-2025"):
        self.client = bigquery.Client(project=project)
        self.project = project
        self._cache: Dict[str, tuple] = {}
        self._cache_ttl = 3600
        logger.info("SchemaAnalyzer initialized")
    
    def get_schema(self, dataset: str, table: Optional[str] = None) -> str:
        """Récupère le schéma formaté pour le prompt LLM"""
        cache_key = f"{dataset}.{table or '*'}"
        
        # Vérifier le cache
        if cache_key in self._cache:
            schema, timestamp = self._cache[cache_key]
            age = (datetime.now() - timestamp).seconds
            if age < self._cache_ttl:
                logger.info(f"📦 Cache hit for {cache_key}")
                return schema
        
        # Récupérer depuis BigQuery
        logger.info(f"🔍 Fetching schema from BigQuery: {cache_key}")
        if table:
            schema = self._get_table_schema(dataset, table)
        else:
            schema = self._get_dataset_schema(dataset)
        
        # Mettre en cache
        self._cache[cache_key] = (schema, datetime.now())
        
        return schema
    
    def _get_table_schema(self, dataset: str, table: str) -> str:
        """Récupère le schéma détaillé d'une table"""
        try:
            # Gérer les datasets publics ET privés
            if "." in dataset:  # Format: projet.dataset (ex: bigquery-public-data.stackoverflow)
                table_ref = f"{dataset}.{table}"
            else:  # Dataset dans ton projet
                table_ref = f"{self.project}.{dataset}.{table}"
            
            table_obj = self.client.get_table(table_ref)
            
            lines = [
                f"Table: {dataset}.{table}",
                f"Nombre de lignes: {table_obj.num_rows:,}",
                "",
                "Colonnes:"
            ]
            
            for field in table_obj.schema:
                desc = field.description or "Pas de description"
                lines.append(f"  - {field.name}: {field.field_type} - {desc}")
            
            return "\n".join(lines)
            
        except Exception as e:
            logger.error(f"Error fetching schema for {dataset}.{table}: {str(e)}")
            raise
    
    def _get_dataset_schema(self, dataset: str) -> str:
        """Récupère un aperçu de toutes les tables d'un dataset"""
        try:
            # Gérer le format complet pour datasets publics
            if "." in dataset:  # bigquery-public-data.stackoverflow
                dataset_id = dataset
            else:  # test_analytics (dans ton projet)
                dataset_id = f"{self.project}.{dataset}"
            
            tables = self.client.list_tables(dataset_id)
            lines = [f"Dataset: {dataset}", "Tables disponibles:", ""]
            
            for table in tables:
                # Construire la référence complète
                if "." in dataset:
                    table_ref = f"{dataset}.{table.table_id}"
                else:
                    table_ref = f"{self.project}.{dataset}.{table.table_id}"
                
                table_obj = self.client.get_table(table_ref)
                lines.append(f"{table.table_id} ({table_obj.num_rows:,} lignes):")
                
                # Limiter à 5 colonnes par table
                for field in table_obj.schema[:5]:
                    lines.append(f"  - {field.name}: {field.field_type}")
                
                if len(table_obj.schema) > 5:
                    lines.append(f"  ... et {len(table_obj.schema) - 5} autres colonnes")
                lines.append("")
            
            return "\n".join(lines)
            
        except Exception as e:
            logger.error(f"Error fetching dataset schema for {dataset}: {str(e)}")
            raise
    
    def clear_cache(self):
        """Vider le cache manuellement"""
        self._cache.clear()
        logger.info("🗑️ Schema cache cleared")