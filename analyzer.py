#!/usr/bin/env python3
"""
Multi-Agent Code Analyzer
Analyse legacy PHP code et génère roadmap de refonte
"""
import json
import sys
from datetime import datetime
from agent_1 import analyze_code
from agent_2 import generate_roadmap

def run_analyzer(controller_file):
    """
    Orchestration Agent 1 → Agent 2
    """
    
    print(f"\n{'='*70}")
    print(f"🤖 MULTI-AGENT CODE ANALYZER")
    print(f"{'='*70}\n")
    
    # 1. Load controller
    print(f"📂 Loading: {controller_file}")
    try:
        with open(controller_file, 'r', encoding='utf-8') as f:
            content = f.read()
    except FileNotFoundError:
        print(f"❌ File not found: {controller_file}")
        sys.exit(1)
    
    controller_data = {
        "path": controller_file,
        "lines": len(content.split('\n')),
        "content": content
    }
    
    print(f"   Lines: {controller_data['lines']}\n")
    
    # 2. Agent 1: Analyze
    print("="*70)
    analysis = analyze_code(controller_data)
    
    # 3. Agent 2: Roadmap
    print("\n" + "="*70)
    roadmap = generate_roadmap(analysis)
    
    # 4. Final result
    result = {
        "metadata": {
            "file": controller_file,
            "analyzed_at": datetime.now().isoformat(),
            "analyzer_version": "1.0.0"
        },
        "analysis": analysis,
        "roadmap": roadmap
    }
    
    # 5. Save
    output_file = "analyzer_output.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    
    # 6. Summary
    print(f"\n{'='*70}")
    print(f"✅ ANALYSIS COMPLETE")
    print(f"{'='*70}")
    print(f"\n📊 SUMMARY:")
    print(f"   Business Logic: {analysis['business_logic_percentage']}%")
    print(f"   Severity: {analysis['severity']}")
    print(f"   Issues: {len(analysis['issues'])}")
    print(f"   Phase 0 Required: {roadmap['phase_0_required']}")
    print(f"   Total Effort: {roadmap['total_effort_weeks']} weeks")
    print(f"   Services to Create: {len(roadmap['services_to_create'])}")
    print(f"\n📄 Full report saved: {output_file}\n")
    
    return result


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python analyzer.py <controller_file>")
        print("Example: python analyzer.py sanitized_controllers/AssistantController.php")
        sys.exit(1)
    
    controller_file = sys.argv[1]
    run_analyzer(controller_file)
