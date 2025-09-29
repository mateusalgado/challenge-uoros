#!/usr/bin/env python3
"""
Script to run all SDTI tests
"""

import sys
import os
import subprocess
import argparse

def run_tests(test_type="all", verbose=False, coverage=False):
    """
    Runs SDTI tests.
    
    Args:
        test_type: Test type ('all', 'unit', 'integration', 'connectors', 'metrics')
        verbose: Whether to run in verbose mode
        coverage: Whether to generate coverage report
    """
    
    # base command do pytest
    cmd = ["python", "-m", "pytest"]
    
    # Add options
    if verbose:
        cmd.append("-v")
    
    if coverage:
        cmd.extend(["--cov=src", "--cov-report=html", "--cov-report=term"])
    
    # Selecionar tests baseado no tipo
    if test_type == "all":
        cmd.append("tests/")
    elif test_type == "unit":
        cmd.extend(["-m", "unit", "tests/"])
    elif test_type == "integration":
        cmd.extend(["-m", "integration", "tests/"])
    elif test_type == "connectors":
        cmd.append("tests/test_connectors.py")
    elif test_type == "metrics":
        cmd.append("tests/test_metrics.py")
    else:
        print(f"Tipo de teste não reconhecido: {test_type}")
        return False
    
    print(f"Running: {' '.join(cmd)}")
    print("-" * 50)
    
    # Executar tests
    try:
        result = subprocess.run(cmd, cwd=os.path.dirname(__file__))
        return result.returncode == 0
    except FileNotFoundError:
        print("Erro: pytest não encontrado. Instale com: pip install pytest")
        return False
    except Exception as e:
        print(f"Error running tests: {e}")
        return False


def main():
    """Função principal."""
    parser = argparse.ArgumentParser(description="Executar tests do SDTI")
    
    parser.add_argument(
        "test_type",
        nargs="?",
        default="all",
        choices=["all", "unit", "integration", "connectors", "metrics"],
        help="Tipo de teste a executar"
    )
    
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Modo verboso"
    )
    
    parser.add_argument(
        "--coverage",
        action="store_true",
        help="Gerar relatório de cobertura"
    )
    
    args = parser.parse_args()
    
    print("🧪 Running tests do SDTI...")
    print(f"Tipo: {args.test_type}")
    print(f"Verbose: {args.verbose}")
    print(f"Cobertura: {args.coverage}")
    print()
    
    success = run_tests(args.test_type, args.verbose, args.coverage)
    
    if success:
        print("\n✅ Todos os tests passaram!")
        return 0
    else:
        print("\n❌ Alguns tests falharam!")
        return 1


if __name__ == "__main__":
    sys.exit(main())
