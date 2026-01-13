"""
PHASE D'ANALYSE - Business Logic Detector
Analyse complète du projet avant migration
"""

import os
import json
from typing import Dict, List, Any
from collections import defaultdict

class BusinessLogicDetector:
    """Détecte la logique métier cachée dans le code legacy"""
    
    @staticmethod
    def analyze_controller(parsed: Dict[str, Any]) -> Dict[str, Any]:
        """Analyse approfondie d'un controller"""
        code = parsed['content']
        
        return {
            'complexity_score': BusinessLogicDetector._calculate_complexity(code),
            'business_patterns': BusinessLogicDetector._detect_business_patterns(code),
            'external_integrations': BusinessLogicDetector._detect_integrations(code),
            'data_transformations': BusinessLogicDetector._detect_transformations(code),
            'domain_logic': BusinessLogicDetector._detect_domain_logic(code),
            'hidden_workflows': BusinessLogicDetector._detect_workflows(code),
            'migration_difficulty': BusinessLogicDetector._assess_difficulty(code, parsed)
        }
    
    @staticmethod
    def _calculate_complexity(code: str) -> int:
        """Score de complexité (0-100)"""
        score = 0
        
        # Cyclomatic complexity
        score += code.count('if') * 2
        score += code.count('for') * 3
        score += code.count('while') * 3
        score += code.count('switch') * 4
        
        # Longueur
        lines = len(code.split('\n'))
        score += min(lines // 10, 30)
        
        # Profondeur d'imbrication (approximation)
        max_indent = max([len(line) - len(line.lstrip()) for line in code.split('\n')])
        score += min(max_indent // 4, 20)
        
        return min(score, 100)
    
    @staticmethod
    def _detect_business_patterns(code: str) -> List[str]:
        """Détecte les patterns métier"""
        patterns = []
        
        # Calculs tarifaires
        if any(word in code.lower() for word in ['price', 'billing', 'tariff', 'rate', 'invoice', 'montant', 'prix']):
            patterns.append('BILLING_LOGIC')
        
        # Provisioning / activation
        if any(word in code.lower() for word in ['provision', 'activate', 'deactivate', 'suspend', 'resume']):
            patterns.append('PROVISIONING')
        
        # Workflow multi-étapes
        if code.count('setState') > 2 or code.count('status') > 3:
            patterns.append('STATE_MACHINE')
        
        # Validation métier complexe
        if code.count('validate') > 2 and code.count('if') > 5:
            patterns.append('COMPLEX_VALIDATION')
        
        # Calculs techniques
        if any(word in code for word in ['calculate', 'compute', 'algorithm']):
            patterns.append('COMPUTATION_LOGIC')
        
        return patterns
    
    @staticmethod
    def _detect_integrations(code: str) -> List[Dict[str, str]]:
        """Détecte les intégrations externes"""
        integrations = []
        
        # SOAP
        if 'SoapClient' in code or 'soap' in code.lower():
            integrations.append({'type': 'SOAP', 'risk': 'HIGH', 'note': 'Appels API externes'})
        
        # REST API
        if 'curl' in code.lower() or 'HttpClient' in code or 'Guzzle' in code:
            integrations.append({'type': 'REST_API', 'risk': 'MEDIUM', 'note': 'Appels HTTP externes'})
        
        # Database directe
        if any(word in code for word in ['mysqli_', 'executeQuery', 'query(', 'rawSql']):
            integrations.append({'type': 'RAW_SQL', 'risk': 'HIGH', 'note': 'Requêtes SQL directes'})
        
        # SMTP
        if 'mail(' in code or 'Swift_' in code or 'PHPMailer' in code:
            integrations.append({'type': 'EMAIL', 'risk': 'LOW', 'note': 'Envoi d\'emails'})
        
        # Redis/Cache
        if 'redis' in code.lower() or 'memcache' in code.lower():
            integrations.append({'type': 'CACHE', 'risk': 'MEDIUM', 'note': 'Gestion de cache'})
        
        # FTP/SFTP
        if 'ftp_' in code.lower() or 'sftp' in code.lower():
            integrations.append({'type': 'FILE_TRANSFER', 'risk': 'MEDIUM', 'note': 'Transfert de fichiers'})
        
        # System calls
        if 'exec(' in code or 'shell_exec' in code or 'system(' in code:
            integrations.append({'type': 'SYSTEM_COMMAND', 'risk': 'CRITICAL', 'note': 'Exécution de commandes système'})
        
        return integrations
    
    @staticmethod
    def _detect_transformations(code: str) -> List[str]:
        """Détecte les transformations de données"""
        transformations = []
        
        if 'xml' in code.lower() and ('parse' in code.lower() or 'SimpleXML' in code):
            transformations.append('XML_PARSING')
        
        if 'json_encode' in code or 'json_decode' in code:
            transformations.append('JSON_CONVERSION')
        
        if 'serialize' in code or 'unserialize' in code:
            transformations.append('SERIALIZATION')
        
        if 'csv' in code.lower() or 'fgetcsv' in code:
            transformations.append('CSV_PROCESSING')
        
        if 'base64' in code.lower():
            transformations.append('BASE64_ENCODING')
        
        return transformations
    
    @staticmethod
    def _detect_domain_logic(code: str) -> List[str]:
        """Détecte la logique métier spécifique au domaine télécom"""
        domain = []
        
        # Telecom specific
        if any(word in code.lower() for word in ['msisdn', 'imsi', 'imei', 'subscriber']):
            domain.append('SUBSCRIBER_MANAGEMENT')
        
        if any(word in code.lower() for word in ['network', 'signal', 'coverage', 'antenna']):
            domain.append('NETWORK_OPERATIONS')
        
        if any(word in code.lower() for word in ['incident', 'ticket', 'alarm', 'fault']):
            domain.append('INCIDENT_MANAGEMENT')
        
        if any(word in code.lower() for word in ['sla', 'availability', 'uptime', 'monitoring']):
            domain.append('SLA_MONITORING')
        
        return domain
    
    @staticmethod
    def _detect_workflows(code: str) -> List[str]:
        """Détecte les workflows cachés"""
        workflows = []
        
        # Détecte des séquences d'actions
        if code.count('->') > 10:  # Chaînes d'appels
            workflows.append('CHAINED_OPERATIONS')
        
        # Transactions
        if 'beginTransaction' in code or 'commit' in code:
            workflows.append('DATABASE_TRANSACTION')
        
        # Async/Jobs
        if 'queue' in code.lower() or 'job' in code.lower() or 'cron' in code.lower():
            workflows.append('BACKGROUND_JOB')
        
        return workflows
    
    @staticmethod
    def _assess_difficulty(code: str, parsed: Dict[str, Any]) -> str:
        """Évalue la difficulté de migration"""
        score = 0
        
        # Complexité
        if len(code.split('\n')) > 300:
            score += 3
        elif len(code.split('\n')) > 150:
            score += 2
        else:
            score += 1
        
        # Dépendances
        deps = len(parsed.get('dependencies', []))
        if deps > 10:
            score += 3
        elif deps > 5:
            score += 2
        else:
            score += 1
        
        # Intégrations
        integrations = BusinessLogicDetector._detect_integrations(code)
        critical_integrations = [i for i in integrations if i['risk'] in ['HIGH', 'CRITICAL']]
        score += len(critical_integrations)
        
        if score >= 8:
            return 'CRITICAL'
        elif score >= 5:
            return 'HARD'
        elif score >= 3:
            return 'MEDIUM'
        else:
            return 'EASY'


class ProjectAnalyzer:
    """Analyse complète du projet et génère un rapport"""
    
    def __init__(self, graph: 'DependencyGraph'):
        self.graph = graph
        self.detector = BusinessLogicDetector()
    
    def analyze_project(self, project_path: str) -> Dict[str, Any]:
        """Analyse complète du projet"""
        print("\n🔬 ANALYSE APPROFONDIE DU PROJET...")
        print("="*80)
        
        controllers_analysis = []
        business_patterns_global = defaultdict(int)
        integration_types = defaultdict(int)
        domain_areas = defaultdict(int)
        
        # Analyse chaque controller
        cursor = self.graph.conn.cursor()
        all_controllers = cursor.execute("SELECT * FROM controllers").fetchall()
        
        for ctrl in all_controllers:
            print(f"  📊 Analysing {ctrl['name']}...")
            
            # Parse le fichier
            parsed = SimplePHPParser.parse_file(ctrl['file_path'])
            
            # Analyse business logic
            analysis = self.detector.analyze_controller(parsed)
            
            # Agrège les stats
            for pattern in analysis['business_patterns']:
                business_patterns_global[pattern] += 1
            
            for integration in analysis['external_integrations']:
                integration_types[integration['type']] += 1
            
            for domain in analysis['domain_logic']:
                domain_areas[domain] += 1
            
            controllers_analysis.append({
                'name': ctrl['name'],
                'file_path': ctrl['file_path'],
                'lines': ctrl['lines_of_code'],
                'complexity': ctrl['complexity'],
                'dependencies': ctrl['num_methods'],
                'analysis': analysis
            })
        
        # Tri par difficulté
        controllers_analysis.sort(key=lambda x: {
            'EASY': 1, 'MEDIUM': 2, 'HARD': 3, 'CRITICAL': 4
        }[x['analysis']['migration_difficulty']])
        
        # Aucun controller trouvé -> retourne un rapport vide mais valide
        total = len(controllers_analysis)
        total_lines = sum(c['lines'] for c in controllers_analysis)
        avg_complexity = (sum(c['complexity'] for c in controllers_analysis) / total) if total else 0.0

        report = {
            'project_stats': {
                'total_controllers': total,
                'total_lines': total_lines,
                'avg_complexity': avg_complexity
            },
            'difficulty_breakdown': {
                'EASY': len([c for c in controllers_analysis if c['analysis']['migration_difficulty'] == 'EASY']),
                'MEDIUM': len([c for c in controllers_analysis if c['analysis']['migration_difficulty'] == 'MEDIUM']),
                'HARD': len([c for c in controllers_analysis if c['analysis']['migration_difficulty'] == 'HARD']),
                'CRITICAL': len([c for c in controllers_analysis if c['analysis']['migration_difficulty'] == 'CRITICAL'])
            },
            'business_patterns': dict(business_patterns_global),
            'integration_types': dict(integration_types),
            'domain_areas': dict(domain_areas),
            'controllers': controllers_analysis,
            'migration_roadmap': self._generate_roadmap(controllers_analysis)
        }

        if total == 0:
            print("⚠️  No controllers found in the project database. Did you run the scanner to populate the 'controllers' table?")

        return report
    
    def _generate_roadmap(self, controllers: List[Dict]) -> Dict[str, List[str]]:
        """Génère une roadmap de migration"""
        roadmap = {
            'PHASE_1_QUICK_WINS': [],
            'PHASE_2_STANDARD': [],
            'PHASE_3_COMPLEX': [],
            'PHASE_4_CRITICAL_MANUAL': []
        }
        
        for ctrl in controllers:
            difficulty = ctrl['analysis']['migration_difficulty']
            name = ctrl['name']
            
            if difficulty == 'EASY':
                roadmap['PHASE_1_QUICK_WINS'].append(name)
            elif difficulty == 'MEDIUM':
                roadmap['PHASE_2_STANDARD'].append(name)
            elif difficulty == 'HARD':
                roadmap['PHASE_3_COMPLEX'].append(name)
            else:  # CRITICAL
                roadmap['PHASE_4_CRITICAL_MANUAL'].append(name)
        
        return roadmap
    
    def print_report(self, report: Dict[str, Any]):
        """Affiche le rapport formaté"""
        print("\n" + "="*80)
        print("📊 RAPPORT D'ANALYSE DU PROJET")
        print("="*80)
        
        # Stats globales
        stats = report['project_stats']
        print(f"\n📈 STATISTIQUES GLOBALES:")
        print(f"  Total controllers: {stats['total_controllers']}")
        print(f"  Total lignes de code: {stats['total_lines']:,}")
        print(f"  Complexité moyenne: {stats['avg_complexity']:.1f}")
        
        # Difficulté
        print(f"\n🎯 RÉPARTITION PAR DIFFICULTÉ:")
        for difficulty, count in report['difficulty_breakdown'].items():
            pct = (count / stats['total_controllers'] * 100) if stats['total_controllers'] else 0
            print(f"  {difficulty:12} : {count:3} controllers ({pct:.1f}%)")
        
        # Business patterns
        if report['business_patterns']:
            print(f"\n💼 PATTERNS MÉTIER DÉTECTÉS:")
            for pattern, count in sorted(report['business_patterns'].items(), key=lambda x: -x[1]):
                print(f"  {pattern:25} : {count} controllers")
        
        # Integrations
        if report['integration_types']:
            print(f"\n🔌 INTÉGRATIONS EXTERNES:")
            for integration, count in sorted(report['integration_types'].items(), key=lambda x: -x[1]):
                print(f"  {integration:25} : {count} occurrences")
        
        # Domain areas
        if report['domain_areas']:
            print(f"\n🏢 DOMAINES MÉTIER:")
            for domain, count in sorted(report['domain_areas'].items(), key=lambda x: -x[1]):
                print(f"  {domain:25} : {count} controllers")
        
        # Roadmap
        print(f"\n🗺️  ROADMAP DE MIGRATION RECOMMANDÉE:")
        roadmap = report['migration_roadmap']
        
        print(f"\n  PHASE 1 - Quick Wins ({len(roadmap['PHASE_1_QUICK_WINS'])} controllers):")
        print(f"    Migration automatique complète possible")
        for name in roadmap['PHASE_1_QUICK_WINS'][:5]:
            print(f"    ✅ {name}")
        if len(roadmap['PHASE_1_QUICK_WINS']) > 5:
            print(f"    ... et {len(roadmap['PHASE_1_QUICK_WINS']) - 5} autres")
        
        print(f"\n  PHASE 2 - Standard ({len(roadmap['PHASE_2_STANDARD'])} controllers):")
        print(f"    Migration semi-automatique + revue manuelle")
        for name in roadmap['PHASE_2_STANDARD'][:5]:
            print(f"    🔄 {name}")
        if len(roadmap['PHASE_2_STANDARD']) > 5:
            print(f"    ... et {len(roadmap['PHASE_2_STANDARD']) - 5} autres")
        
        print(f"\n  PHASE 3 - Complex ({len(roadmap['PHASE_3_COMPLEX'])} controllers):")
        print(f"    Skeleton automatique + migration manuelle logique métier")
        for name in roadmap['PHASE_3_COMPLEX'][:5]:
            print(f"    ⚠️  {name}")
        if len(roadmap['PHASE_3_COMPLEX']) > 5:
            print(f"    ... et {len(roadmap['PHASE_3_COMPLEX']) - 5} autres")
        
        print(f"\n  PHASE 4 - Critical Manual ({len(roadmap['PHASE_4_CRITICAL_MANUAL'])} controllers):")
        print(f"    Analyse manuelle complète requise")
        for name in roadmap['PHASE_4_CRITICAL_MANUAL']:
            print(f"    🔴 {name}")
        
        print("\n" + "="*80)
        print("💡 RECOMMANDATIONS:")
        print("="*80)
        print("  1. Commencer par PHASE 1 pour valider l'approche")
        print("  2. Créer des services réutilisables pendant PHASE 2")
        print("  3. PHASE 3/4 : Préserver la logique métier en commentaires")
        print("  4. Tests manuels obligatoires pour intégrations externes")
        print("="*80)
    
    def export_json(self, report: Dict[str, Any], output_path: str = "migration_report.json"):
        """Exporte le rapport en JSON"""
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        print(f"\n📄 Rapport exporté : {output_path}")


# ==========================================
# EXEMPLE D'UTILISATION
# ==========================================

if __name__ == "__main__":
    from orchestrator_v3_c import graph, SimplePHPParser
    
    # Analyse le projet
    analyzer = ProjectAnalyzer(graph)
    report = analyzer.analyze_project("fake_telecom_project/controllers/")
    
    # Affiche le rapport
    analyzer.print_report(report)
    
    # Exporte en JSON
    analyzer.export_json(report)