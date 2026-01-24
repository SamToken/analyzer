from google.cloud import bigquery
from typing import List, Dict, Any, Tuple
import time
import logging
import re
import datetime

logger = logging.getLogger(__name__)

class BigQueryClient:
    """Client pour exécuter des requêtes BigQuery"""
    
    def __init__(self, project: str = "scio-app-2025"):
        self.client = bigquery.Client(project=project)
        self.project = project
        logger.info(f"BigQueryClient initialized for project: {project}")
    
    def execute(self, sql: str, timeout: int = 30) -> Tuple[List[Dict[str, Any]], float]:
        """Exécute une requête SQL et retourne les résultats"""
        start_time = time.time()
        
        try:
            # Valider la requête
            self._validate_query(sql)
            
            # Exécuter
            logger.info(f"Executing query: {sql[:100]}...")
            query_job = self.client.query(sql, timeout=timeout)
            results = query_job.result()
            
            # Convertir en liste de dicts
            rows = []
            for row in results:
                row_dict = {}
                for key, value in row.items():
                    # Gérer les types spéciaux BigQuery
                    if isinstance(value, (datetime.datetime, datetime.date)):
                        row_dict[key] = value.isoformat()
                    elif value is None:
                        row_dict[key] = None
                    else:
                        row_dict[key] = value
                rows.append(row_dict)
            
            execution_time = (time.time() - start_time) * 1000
            logger.info(f"✅ Query succeeded: {len(rows)} rows in {execution_time:.0f}ms")
            
            return rows, execution_time
            
        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            logger.error(f"❌ Query failed after {execution_time:.0f}ms: {str(e)}")
            raise Exception(f"BigQuery error: {str(e)}")
    
    def _validate_query(self, sql: str):
        # 1. Nettoyage extrême (on enlève espaces et commentaires)
        #  "Nettoyage de l'énoncé" avant de résoudre l'exercice
        sql_stripped = re.sub(r'(--.*)|(/\*[\s\S]*?\*/)', '', sql).strip()
        sql_upper = sql_stripped.upper()

        # 2. La "Mailles du Filet" : Le premier mot doit être SELECT ou WITH
        # \b assure qu'on checke le mot entier au tout début (^)
        if not re.match(r'^(SELECT|WITH)\b', sql_upper):
            logger.error(f"Tentative de contournement : {sql_upper[:50]}...")
            raise ValueError("Sécurité : La requête doit impérativement être une lecture (SELECT ou WITH).")

        # 3. La Blacklist (Double sécurité)
        forbidden = ['DELETE', 'DROP', 'TRUNCATE', 'UPDATE', 'INSERT', 'ALTER', 'CREATE']
        for keyword in forbidden:
            if re.search(rf'\b{keyword}\b', sql_upper):
                raise ValueError(f"Sécurité : Opération '{keyword}' interdite.")

        return True
    
    def list_datasets(self) -> List[str]:
        """Liste tous les datasets du projet"""
        try:
            datasets = list(self.client.list_datasets())
            return [dataset.dataset_id for dataset in datasets]
        except Exception as e:
            logger.error(f"Error listing datasets: {str(e)}")
            raise
    
    def list_tables(self, dataset: str) -> List[str]:
        """Liste toutes les tables d'un dataset"""
        try:
            tables = self.client.list_tables(dataset)
            return [table.table_id for table in tables]
        except Exception as e:
            logger.error(f"Error listing tables in {dataset}: {str(e)}")
            raise