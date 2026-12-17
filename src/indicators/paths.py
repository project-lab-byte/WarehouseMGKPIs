"""Caminhos ancorados na raiz do projeto (independem da pasta de onde o comando é rodado)."""
from pathlib import Path

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
