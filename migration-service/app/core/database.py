import sqlite3
import os
import hashlib
from datetime import datetime
from typing import Dict, Any, List, Optional

class DependencyGraph:
    """Gère le graphe de dépendances en SQL pour vision structurelle"""
    def __init__(self, db_path: str = "migration_graph.db"):
        # Important pour éviter les erreurs de multi-threading avec FastAPI
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self):
        self.conn.executescript("""
        CREATE TABLE IF NOT EXISTS controllers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            namespace TEXT,
            file_path TEXT,
            complexity INTEGER,
            lines_of_code INTEGER,
            num_methods INTEGER,
            migration_status TEXT DEFAULT 'pending',
            migration_difficulty TEXT,
            quality_score REAL DEFAULT 0,
            attempts INTEGER DEFAULT 0,
            business_patterns TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE TABLE IF NOT EXISTS methods (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            controller_id INTEGER,
            name TEXT NOT NULL,
            visibility TEXT,
            complexity INTEGER,
            body_hash TEXT,
            FOREIGN KEY (controller_id) REFERENCES controllers(id)
        );
        
        CREATE TABLE IF NOT EXISTS dependencies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            controller_id INTEGER,
            dependency_name TEXT NOT NULL,
            dependency_type TEXT,
            usage_count INTEGER DEFAULT 1,
            FOREIGN KEY (controller_id) REFERENCES controllers(id)
        );
        
        CREATE TABLE IF NOT EXISTS method_calls (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            method_id INTEGER,
            service_called TEXT,
            FOREIGN KEY (method_id) REFERENCES methods(id)
        );
        
        CREATE TABLE IF NOT EXISTS migration_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            controller_id INTEGER,
            attempt_number INTEGER,
            success BOOLEAN,
            errors TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (controller_id) REFERENCES controllers(id)
        );
        
        CREATE INDEX IF NOT EXISTS idx_controller_name ON controllers(name);
        CREATE INDEX IF NOT EXISTS idx_migration_status ON controllers(migration_status);
        CREATE INDEX IF NOT EXISTS idx_dependencies ON dependencies(controller_id, dependency_name);
    """)
        self.conn.commit()

    def insert_controller(self, parsed_data: Dict[str, Any]) -> int:
        """Insère un controller parsé dans le graphe"""
        cursor = self.conn.cursor()
        
        # Insert or update controller
        cursor.execute("""
            INSERT OR REPLACE INTO controllers 
            (name, namespace, file_path, complexity, lines_of_code, num_methods)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            parsed_data['class_name'],
            parsed_data['namespace'],
            parsed_data['file_path'],
            parsed_data['complexity'],
            parsed_data['lines_of_code'],
            len(parsed_data['methods'])
        ))
        
        controller_id = cursor.lastrowid
        
        # Insert methods
        for method in parsed_data['methods']:
            cursor.execute("""
                INSERT INTO methods (controller_id, name, visibility, complexity, body_hash)
                VALUES (?, ?, ?, ?, ?)
            """, (
                controller_id,
                method['name'],
                method['visibility'],
                method['complexity'],
                hashlib.md5(method['body'].encode()).hexdigest()
            ))
            
            method_id = cursor.lastrowid
            
            # Insert method calls
            for service in method['calls_services']:
                cursor.execute("""
                    INSERT INTO method_calls (method_id, service_called)
                    VALUES (?, ?)
                """, (method_id, service))
        
        # Insert dependencies
        for dep in parsed_data['dependencies']:
            cursor.execute("""
                INSERT OR IGNORE INTO dependencies (controller_id, dependency_name, dependency_type)
                VALUES (?, ?, ?)
            """, (controller_id, dep, self._classify_dependency(dep)))
        
        self.conn.commit()
        return controller_id

    def _classify_dependency(self, dep_name: str) -> str:
        dep_lower = dep_name.lower()
        if 'service' in dep_lower:
            return 'service'
        elif 'repository' in dep_lower or 'manager' in dep_lower:
            return 'doctrine'
        elif 'form' in dep_lower:
            return 'form'
        elif 'validator' in dep_lower:
            return 'validator'
        elif 'security' in dep_lower or 'auth' in dep_lower:
            return 'security'
        return 'unknown'

    def get_controller_context(self, controller_name: str) -> Optional[Dict[str, Any]]:
        """Récupère le contexte complet d'un controller"""
        cursor = self.conn.cursor()
        
        controller = cursor.execute("""
            SELECT * FROM controllers WHERE name = ?
        """, (controller_name,)).fetchone()
        
        if not controller:
            return None
        
        controller_id = controller['id']
        
        # Dependencies
        deps = cursor.execute("""
            SELECT dependency_name, dependency_type, COUNT(*) as usage_count
            FROM dependencies
            WHERE controller_id = ?
            GROUP BY dependency_name, dependency_type
        """, (controller_id,)).fetchall()
        
        # Methods
        methods = cursor.execute("""
            SELECT name, visibility, complexity FROM methods WHERE controller_id = ?
        """, (controller_id,)).fetchall()
        
        # Controllers similaires (mêmes dépendances)
        similar = cursor.execute("""
            SELECT c.name, c.quality_score, COUNT(*) as common_deps
            FROM controllers c
            JOIN dependencies d1 ON c.id = d1.controller_id
            WHERE d1.dependency_name IN (
                SELECT dependency_name FROM dependencies WHERE controller_id = ?
            )
            AND c.id != ?
            AND c.migration_status = 'completed'
            GROUP BY c.name, c.quality_score
            ORDER BY common_deps DESC, c.quality_score DESC
            LIMIT 3
        """, (controller_id, controller_id)).fetchall()
        
        # Stats globales
        total_controllers = cursor.execute("SELECT COUNT(*) as cnt FROM controllers").fetchone()['cnt']
        completed = cursor.execute("SELECT COUNT(*) as cnt FROM controllers WHERE migration_status = 'completed'").fetchone()['cnt']
        
        return {
            'controller': dict(controller),
            'dependencies': [dict(d) for d in deps],
            'methods': [dict(m) for m in methods],
            'similar_completed': [dict(s) for s in similar],
            'project_stats': {
                'total': total_controllers,
                'completed': completed,
                'progress': f"{completed}/{total_controllers}"
            }
        }

    def update_migration_status(self, controller_name: str, status: str, quality_score: float, attempts: int):
        """Met à jour le statut de migration"""
        self.conn.execute("""
            UPDATE controllers 
            SET migration_status = ?, quality_score = ?, attempts = ?, updated_at = CURRENT_TIMESTAMP
            WHERE name = ?
        """, (status, quality_score, attempts, controller_name))
        self.conn.commit()

    def log_migration_attempt(self, controller_name: str, attempt: int, success: bool, errors: str = ""):
        """Log une tentative de migration"""
        cursor = self.conn.cursor()
        result = cursor.execute(
            "SELECT id FROM controllers WHERE name = ?", (controller_name,)
        ).fetchone()
        
        if result:
            controller_id = result['id']
            cursor.execute("""
                INSERT INTO migration_history (controller_id, attempt_number, success, errors)
                VALUES (?, ?, ?, ?)
            """, (controller_id, attempt, success, errors))
            self.conn.commit()

    def get_project_overview(self) -> str:
        """Génère un aperçu du projet pour contexte LLM"""
        cursor = self.conn.cursor()
    
    # Top dépendances
        top_deps = cursor.execute("""
        SELECT dependency_name, COUNT(DISTINCT controller_id) as usage_count
        FROM dependencies
        GROUP BY dependency_name
        ORDER BY usage_count DESC
        LIMIT 5
        """).fetchall()
    
        # Controllers par complexité
        result = cursor.execute("""
            SELECT AVG(complexity) as avg FROM controllers
        """).fetchone()
        avg_complexity = result['avg'] if result and result['avg'] else 0
        
        total = cursor.execute("SELECT COUNT(*) as cnt FROM controllers").fetchone()['cnt']
        
        overview = f"""
    PROJECT OVERVIEW:

    Total controllers indexed: {total}
    Average complexity: {avg_complexity:.1f}
    Top dependencies:
    """

        for dep in top_deps:
            overview += f"  * {dep['dependency_name']}: used by {dep['usage_count']} controllers\n"
        return overview
    def insert_controller(self, parsed_data: dict):
        # Ta méthode d'insertion complète
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO controllers 
            (name, namespace, file_path, complexity, lines_of_code, num_methods)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (parsed_data['class_name'], parsed_data['namespace'], parsed_data['file_path'], 
              parsed_data['complexity'], parsed_data['lines_of_code'], len(parsed_data['methods'])))
        self.conn.commit()
        return cursor.lastrowid

    def get_all_controllers(self):
        return self.conn.execute("SELECT * FROM controllers").fetchall()


graph = DependencyGraph()