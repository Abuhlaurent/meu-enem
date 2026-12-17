"""Baixa os dados publicos usados no projeto para a pasta dados/ (ou para $ENEM_DADOS).

- Microdados do Enem 2020-2025 (Inep): cerca de 3 GB por ano, compactados.
- Planilhas "inscricoes e notas de corte" do Sisu 2019-2026 (MEC, sisu.mec.gov.br/#/relatorio).

Os dados abertos da chamada regular do Sisu (dadosabertos.mec.gov.br/sisu) ficam atras de
protecao contra robos: baixe pelo navegador e ponha em dados/sisu/ (veja o README).

Uso:  python scripts/baixar.py            (tudo)
      python scripts/baixar.py sisu       (so as planilhas do Sisu, ~40 MB)
"""
import os
import sys
import urllib.request
from pathlib import Path

BASE = Path(os.environ.get("ENEM_DADOS") or Path(__file__).resolve().parents[1] / "dados")

INEP = "https://download.inep.gov.br/microdados/microdados_enem_{ano}.zip"
SISU = "https://sisu.mec.gov.br/static/pdf/"
PLANILHAS = {
    "sisu_2019_1.xlsx": "Portal%20Sisu_Inscri%C3%A7%C3%B5es%20e%20notas%20de%20corte_Sisu%202019-1.xlsx",
    "sisu_2020_1.xlsx": "Portal%20Sisu_Sisu%202020-1_Inscri%C3%A7%C3%B5es%20e%20notas%20de%20corte.xlsx",
    "sisu_2021_1.xlsx": "Portal%20Sisu_Sisu%202021-1_Inscri%C3%A7%C3%B5es%20e%20nota%20de%20corte.xlsx",
    "sisu_2022_1.xlsx": "Portal%20Sisu_Inscri%C3%A7%C3%B5es%20e%20notas%20de%20corte_Sisu%202022-1.xlsx",
    "sisu_2023_1.xlsx": "Portal%20Sisu_Sisu%202023-1_Inscri%C3%A7%C3%B5es%20e%20notas%20de%20corte.xlsx",
    "sisu_2024.xlsx": "Portal%20Sisu_Sisu%202024_Inscri%C3%A7%C3%B5es%20e%20notas%20de%20corte.xlsx",
    "sisu_2025.xlsx": "Portal%20Sisu_Sisu%202025_Inscri%C3%A7%C3%B5es%20e%20notas%20de%20corte.xlsx",
    "sisu_2026.xlsx": "Portal%20Sisu_%20Sisu2026_inscri%C3%A7%C3%B5es%20e%20notas%20de%20corte.xlsx",
}


def baixa(url, destino):
    if destino.exists():
        print("ja existe:", destino)
        return
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_suffix(destino.suffix + ".parcial")
    print("baixando", url)
    urllib.request.urlretrieve(url, tmp)
    tmp.rename(destino)


if __name__ == "__main__":
    so = sys.argv[1] if len(sys.argv) > 1 else "tudo"
    for nome, arq in PLANILHAS.items():
        baixa(SISU + arq, BASE / "cortes" / "oficial" / nome)
    if so != "sisu":
        for ano in range(2020, 2026):
            baixa(INEP.format(ano=ano), BASE / "microdados" / f"microdados_enem_{ano}.zip")
