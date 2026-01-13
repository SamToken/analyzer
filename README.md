# Analyzer - Microservices Architecture

> Production-ready distributed services for legacy modernization

**📌 Two architectures available:**
-  **Branch `feature/microservices-split`**: Production microservices
-  **This branch `master`**: Monolithic multi-agent orchestration (you are here)

[Switch to multiservices →](../../tree/feature/microservices-split)

---

Two independent services with Nginx reverse proxy...

A multi-agent orchestration tool designed to audit legacy PHP controllers (Zend Framework 3) and generate modernization roadmaps for Symfony 7 migrations.

## Overview

This project uses a LangGraph-based multi-agent architecture to automate the analysis of legacy codebases. It identifies "Business Logic Pollution" in controllers and proposes a structured refactoring strategy.

### Architecture

1.  **Agent 1: Code Auditor (Gemini)**: Analyzes PHP controllers to detect complex calculations, domain rules, direct database access, and API integrations. It calculates a "Business Logic Percentage" and assigns a severity level.
2.  **Agent 2: Roadmap Generator (Claude)**: Takes the audit results and generates a phased refactoring roadmap, including effort estimation, risk levels, and specific tasks.

## Project Structure

- `orchestrator.py`: The main entry point that defines the LangGraph state machine and coordinates agents.
- `security_analyzer.py`: A tool to sanitize PHP controllers by removing sensitive information (credentials, IPs, emails) before AI analysis.
- `agent_gemini.py`: Implementation of the Code Auditor agent using Google Gemini.
- `agent_2.py`: Implementation of the Roadmap Generator agent using Anthropic Claude.
- `agent_claude.py`: Alternative Code Auditor implementation using Claude.
- `sanitized_controllers/`: Directory containing sample PHP controllers for analysis.
- `shell.nix`: Nix shell configuration for a reproducible development environment.


### Prerequisites

- Python 3.11
- Nix (optional, for environment setup)
- API Keys for Google AI (Gemini) and Anthropic (Claude)

### Installation

1.  **Environment Setup (Nix)**:
    ```bash
    nix-shell
    ```

2.  **Environment Setup (Manual)**:
    ```bash
    python -m venv venv
    source venv/bin/activate
    pip install google-generativeai anthropic langgraph python-dotenv
    ```

3.  **Configuration**:
    Create a `.env` file in the root directory with your API keys:
    ```env
    GOOGLE_API_KEY=your_google_api_key
    ANTHROPIC_API_KEY=your_anthropic_api_key
    ```

## Usage

### 1. Sanitize Controllers (Optional but Recommended)

Before sending code to the AI, you can sanitize it to remove sensitive data. This tool scans a directory of controllers and outputs sanitized versions:

```bash
python security_analyzer.py /path/to/your/legacy/controllers
```

*Note: This will process controllers and output sanitized versions to `sanitized_controllers/`.*

### 2. Run Analysis

To run the analysis on a specific controller:

```bash
python orchestrator.py sanitized_controllers/AssistantController.php
```

## Output

The tool generates:
- Console logs showing the progress of each agent.
- `analyzer_output.json`: Detailed audit and roadmap report.
- `orchestrator_langgraph_output.json`: Full state of the LangGraph execution.
