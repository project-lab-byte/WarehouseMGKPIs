import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def test_dados_brutos_ignorados():
    alvos = ["data/raw/x.csv", "Indicador_Cancelados/y.csv", "relatorio.xlsx"]
    r = subprocess.run(check=False, args=["git", "check-ignore", *alvos], cwd=RAIZ, capture_output=True, text=True)
    assert r.returncode == 0
    assert set(r.stdout.split()) == set(alvos)
