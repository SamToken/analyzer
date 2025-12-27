#!/usr/bin/env python3
"""
Security Analyzer - CONTROLLERS ONLY VERSION
Mode prudent : scan uniquement les controllers
"""

import os
import re
import json
import hashlib
from pathlib import Path
from typing import Dict, List

class ControllerSecurityAnalyzer:
    def __init__(self, controllers_path: str, output_path: str = "./sanitized_controllers"):
        self.controllers_path = os.path.abspath(controllers_path)
        self.output_path = os.path.abspath(output_path)
        self.sanitized_data = {}
        self.security_report = {
            "scanned_controllers": 0,
            "anonymized_items": [],
            "removed_patterns": [],
            "safe_to_send": True
        }
        
        # Patterns sensibles (conservateur)
        self.sensitive_patterns = {
            # Credentials (souvent hardcodés par erreur)
            "credentials": [
                r'password\s*=\s*["\']([^"\']{3,})["\']',
                r'api[_-]?key\s*=\s*["\']([^"\']{10,})["\']',
                r'secret\s*=\s*["\']([^"\']{10,})["\']',
                r'token\s*=\s*["\']([^"\']{20,})["\']',
            ],
            # Database connection strings (parfois en dur)
            "db_strings": [
                r'mysql://[^\s\'"]+',
                r'postgres://[^\s\'"]+',
                r'Server=[^;]+;Database=[^;]+;',
            ],
            # IPs privées (potentiellement sensibles)
            "ip_addresses": [
                r'\b10\.\d{1,3}\.\d{1,3}\.\d{1,3}\b',
                r'\b172\.(1[6-9]|2[0-9]|3[0-1])\.\d{1,3}\.\d{1,3}\b',
                r'\b192\.168\.\d{1,3}\.\d{1,3}\b',
            ],
            # Emails (données perso)
            "emails": [
                r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
            ],
            # Téléphones (PII)
            "phones": [
                r'\+?212[- ]?[5-7]\d{8}',  # Marocains
                r'0[67]\d{8}',
            ],
            # IMEI/IMSI (telecom specific)
            "device_ids": [
                r'\b\d{15}\b',  # IMEI
            ],
        }

    def scan_controllers_only(self):
        """Scan UNIQUEMENT les fichiers Controller*.php"""
        print(f"🔍 Scanning CONTROLLERS ONLY: {self.controllers_path}")
        print(f"📁 Sanitized output: {self.output_path}\n")
        
        os.makedirs(self.output_path, exist_ok=True)
        
        # Trouver tous les controllers
        controllers = self._find_controllers()
        
        print(f"Found {len(controllers)} controllers\n")
        
        # Scanner chaque controller
        for controller_path in controllers:
            self._process_controller(controller_path)
        
        # Rapport final
        self._generate_security_report()
        
        return self.sanitized_data

    def _find_controllers(self) -> List[str]:
        """Trouve uniquement les fichiers *Controller.php"""
        controllers = []
        
        for root, dirs, files in os.walk(self.controllers_path):
            # Skip vendor, tests, etc.
            dirs[:] = [d for d in dirs if d not in {'vendor', 'tests', 'cache', 'data'}]
            
            for file in files:
                # Uniquement fichiers Controller
                if file.endswith('Controller.php'):
                    controllers.append(os.path.join(root, file))
        
        return sorted(controllers)

    def _process_controller(self, file_path: str):
        """Traite un controller individuel"""
        relative_path = os.path.relpath(file_path, self.controllers_path)
        
        print(f"Processing: {relative_path}")
        
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            # Sanitize
            sanitized_content, findings = self._sanitize_content(content, relative_path)
            
            # Extraire métadonnées
            metadata = self._extract_metadata(sanitized_content, relative_path)
            
            # Sauvegarder
            output_file = os.path.join(self.output_path, relative_path)
            os.makedirs(os.path.dirname(output_file), exist_ok=True)
            
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(sanitized_content)
            
            # Stocker
            self.sanitized_data[relative_path] = {
                "content": sanitized_content,
                "metadata": metadata,
                "findings": findings,
                "safe_to_send": len([f for f in findings if f["severity"] == "HIGH"]) == 0
            }
            
            self.security_report["scanned_controllers"] += 1
            
            if findings:
                print(f"  ⚠ {len(findings)} sensitive patterns found and cleaned")
            else:
                print(f"  ✓ Clean")
        
        except Exception as e:
            print(f"  ✗ Error: {e}")

    def _sanitize_content(self, content: str, file_path: str) -> tuple:
        """Nettoie le contenu"""
        findings = []
        sanitized = content
        
        for category, patterns in self.sensitive_patterns.items():
            for pattern in patterns:
                matches = list(re.finditer(pattern, sanitized, re.IGNORECASE))
                
                if matches:
                    for match in matches:
                        # Log finding
                        finding = {
                            "category": category,
                            "severity": "HIGH" if category in ["credentials", "db_strings"] else "MEDIUM",
                            "pattern": pattern[:50],  # Tronquer pour lisibilité
                            "file": file_path,
                            "hash": hashlib.sha256(match.group(0).encode()).hexdigest()[:8]
                        }
                        findings.append(finding)
                    
                    # Remplacer
                    if category == "credentials":
                        sanitized = re.sub(pattern, f'[{category.upper()}_REDACTED]', sanitized, flags=re.IGNORECASE)
                    elif category == "db_strings":
                        sanitized = re.sub(pattern, '[DB_CONNECTION_STRING_REDACTED]', sanitized)
                    elif category == "ip_addresses":
                        sanitized = re.sub(pattern, 'XXX.XXX.XXX.XXX', sanitized)
                    elif category in ["emails", "phones"]:
                        sanitized = re.sub(pattern, f'[{category.upper()}_ANONYMIZED]', sanitized, flags=re.IGNORECASE)
                    elif category == "device_ids":
                        sanitized = re.sub(pattern, '[DEVICE_ID_REDACTED]', sanitized)
        
        # Nettoyer commentaires sensibles
        sanitized = self._clean_sensitive_comments(sanitized)
        
        if findings:
            self.security_report["anonymized_items"].append({
                "file": file_path,
                "findings": len(findings),
                "categories": list(set(f["category"] for f in findings))
            })
        
        return sanitized, findings

    def _clean_sensitive_comments(self, content: str) -> str:
        """Supprime commentaires avec mots-clés sensibles"""
        sensitive_keywords = [
            'password', 'secret', 'api key', 'token', 'credential',
            'todo.*security', 'hack', 'workaround', 'bug.*prod'
        ]
        
        lines = content.split('\n')
        cleaned = []
        
        for line in lines:
            # Commentaires PHP
            if '//' in line or '#' in line:
                comment_part = line.split('//')[-1] if '//' in line else line.split('#')[-1]
                
                if any(re.search(kw, comment_part, re.IGNORECASE) for kw in sensitive_keywords):
                    # Garder le code, supprimer commentaire
                    line = line.split('//')[0] if '//' in line else line.split('#')[0]
                    line = line.rstrip()
            
            cleaned.append(line)
        
        return '\n'.join(cleaned)

    def _extract_metadata(self, content: str, file_path: str) -> Dict:
        """Extrait métadonnées du controller"""
        
        # Compter lignes
        lines = content.split('\n')
        code_lines = [l for l in lines if l.strip() and not l.strip().startswith('//')]
        
        # Détecter méthodes
        methods = re.findall(r'public function (\w+)\s*\(', content)
        
        # Détecter patterns business logic
        has_calculations = bool(re.search(r'\$\w+\s*[*/+-]=|\bcalculate\b', content, re.IGNORECASE))
        has_sql = bool(re.search(r'\bSELECT\b|\bINSERT\b|\bUPDATE\b|\bDELETE\b', content, re.IGNORECASE))
        has_api_calls = bool(re.search(r'curl_|file_get_contents|Http|Guzzle', content, re.IGNORECASE))
        
        return {
            "total_lines": len(lines),
            "code_lines": len(code_lines),
            "methods_count": len(methods),
            "methods": methods[:10],  # Top 10 pour pas surcharger
            "has_calculations": has_calculations,
            "has_sql_queries": has_sql,
            "has_api_calls": has_api_calls,
            "complexity_estimate": len(code_lines) // 50  # Rough estimate
        }

    def _generate_security_report(self):
        """Génère rapport de sécurité"""
        
        # Stats
        total_findings = sum(len(data["findings"]) for data in self.sanitized_data.values())
        unsafe_files = [k for k, v in self.sanitized_data.items() if not v["safe_to_send"]]
        
        # Déterminer si safe
        self.security_report["safe_to_send"] = len(unsafe_files) == 0
        
        summary = {
            "scan_type": "CONTROLLERS_ONLY",
            "total_controllers": self.security_report["scanned_controllers"],
            "total_sensitive_patterns_found": total_findings,
            "anonymized_files": len(self.security_report["anonymized_items"]),
            "unsafe_files": unsafe_files,
            "safe_to_send_to_api": self.security_report["safe_to_send"],
            "details": self.security_report
        }
        
        # Save rapport
        report_path = os.path.join(self.output_path, "security_report.json")
        with open(report_path, 'w') as f:
            json.dump(summary, f, indent=2)
        
        # Console output
        print("\n" + "="*60)
        print("📊 SECURITY REPORT")
        print("="*60)
        print(f"✓ Controllers scanned: {summary['total_controllers']}")
        print(f"⚠ Sensitive patterns found: {summary['total_sensitive_patterns_found']}")
        print(f"🔒 Files anonymized: {summary['anonymized_files']}")
        
        if summary['safe_to_send_to_api']:
            print("\n✅ SAFE TO SEND TO ANTHROPIC API")
        else:
            print(f"\n⚠️  WARNING: {len(unsafe_files)} files still contain HIGH severity items")
            print("   Review these files manually before sending:")
            for f in unsafe_files[:5]:
                print(f"   - {f}")
        
        print(f"\n📄 Full report: {report_path}")
        print("="*60 + "\n")

    def prepare_for_anthropic(self, target_controllers: List[str] = None) -> Dict:
        """Prépare payload pour Anthropic API"""
        
        if target_controllers:
            # Fichiers spécifiques
            selected = {k: v for k, v in self.sanitized_data.items() if k in target_controllers}
        else:
            # Top controllers by size
            sorted_controllers = sorted(
                self.sanitized_data.items(),
                key=lambda x: x[1]["metadata"]["code_lines"],
                reverse=True
            )
            selected = dict(sorted_controllers[:10])
        
        # Build payload
        payload = {
            "scan_type": "controllers_only",
            "safe_verified": all(v["safe_to_send"] for v in selected.values()),
            "files": []
        }
        
        for path, data in selected.items():
            payload["files"].append({
                "path": path,
                "lines": data["metadata"]["code_lines"],
                "methods_count": data["metadata"]["methods_count"],
                "has_business_logic": any([
                    data["metadata"]["has_calculations"],
                    data["metadata"]["has_sql_queries"]
                ]),
                "content": data["content"],
                "sanitized": len(data["findings"]) > 0
            })
        
        # Save
        payload_path = os.path.join(self.output_path, "anthropic_payload.json")
        with open(payload_path, 'w') as f:
            json.dump(payload, f, indent=2)
        
        print(f"\n🤖 API Payload ready: {payload_path}")
        print(f"   Files: {len(payload['files'])}")
        print(f"   Safe: {'✅ YES' if payload['safe_verified'] else '⚠️  REVIEW NEEDED'}")
        
        return payload


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Security Analyzer - Controllers Only')
    parser.add_argument('controllers_path', help='Path to controllers directory')
    parser.add_argument('--output', default='./sanitized_controllers', help='Output directory')
    parser.add_argument('--target', nargs='+', help='Specific controllers to include in API payload')
    
    args = parser.parse_args()
    
    analyzer = ControllerSecurityAnalyzer(args.controllers_path, args.output)
    analyzer.scan_controllers_only()
    
    # Préparer payload
    if args.target:
        analyzer.prepare_for_anthropic(args.target)
    else:
        analyzer.prepare_for_anthropic()


if __name__ == "__main__":
    main()
