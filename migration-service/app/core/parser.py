import re
import os
from typing import Dict, List, Any

class PHPStructureParser:
    """Parse un fichier PHP et extrait la structure complète"""
    @staticmethod
    def parse_file(file_path: str) -> Dict[str, Any]:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        return {
            'file_path': file_path,
            'file_name': os.path.basename(file_path),
            'class_name': PHPStructureParser._extract_class_name(content),
            'namespace': PHPStructureParser._extract_namespace(content),
            'uses': PHPStructureParser._extract_uses(content),
            'methods': PHPStructureParser._extract_methods(content),
            'dependencies': PHPStructureParser._extract_dependencies(content),
            'complexity': PHPStructureParser._calculate_complexity(content),
            'lines_of_code': len(content.split('\n')),
        }
    
    @staticmethod
    def _extract_class_name(content: str) -> str:
        match = re.search(r'class\s+(\w+)', content)
        return match.group(1) if match else 'Unknown'

    @staticmethod
    def _extract_namespace(content: str) -> str:
        match = re.search(r'namespace\s+([\w\\]+)', content)
        return match.group(1) if match else ''

    @staticmethod
    def _extract_uses(content: str) -> List[str]:
        return re.findall(r'use\s+([\w\\]+)', content)

    @staticmethod
    def _extract_methods(content: str) -> List[Dict[str, Any]]:
        methods = []
        pattern = r'(public|protected|private)\s+function\s+(\w+)\s*\([^)]*\)'
        
        for match in re.finditer(pattern, content):
            visibility = match.group(1)
            method_name = match.group(2)
            
            # Extraction approximative du corps de méthode
            start = match.end()
            depth = 0
            end = start
            for i, char in enumerate(content[start:], start):
                if char == '{':
                    depth += 1
                elif char == '}':
                    depth -= 1
                    if depth == 0:
                        end = i
                        break
            
            method_body = content[start:end+1] if depth == 0 else ""
            
            methods.append({
                'name': method_name,
                'visibility': visibility,
                'body': method_body,
                'calls_services': PHPStructureParser._extract_service_calls(method_body),
                'complexity': method_body.count('if') + method_body.count('for')
            })
        
        return methods

    @staticmethod
    def _extract_dependencies(content: str) -> List[str]:
        deps = set()
        
        # Constructor dependencies
        constructor = re.search(r'__construct\([^)]+\)', content)
        if constructor:
            params = re.findall(r'([\w\\]+)\s+\$\w+', constructor.group(0))
            deps.update(params)
        
        # Service calls
        service_calls = re.findall(r'\$this->(\w+)->', content)
        deps.update(service_calls)
        
        return list(deps)

    @staticmethod
    def _extract_service_calls(method_body: str) -> List[str]:
        calls = re.findall(r'\$this->(\w+)->', method_body)
        return list(set(calls))

    @staticmethod
    def _calculate_complexity(content: str) -> int:
        keywords = ['if', 'else', 'elseif', 'for', 'foreach', 'while', 'case', 'catch']
        complexity = 1
        for keyword in keywords:
            complexity += content.lower().count(keyword)

        return complexity