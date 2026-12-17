"""Distribuicao (percentis 0..100 em passos de 0,1) da media simples das 5 notas, por ano do Enem.
Saida: saida/distrib_media5.csv (ano, pct, nota)
"""
import os
import sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
import tri

BASE = Path(os.environ.get("ENEM_DADOS") or Path(__file__).resolve().parents[1] / "dados")
COLS = ["NU_NOTA_CN", "NU_NOTA_CH", "NU_NOTA_LC", "NU_NOTA_MT", "NU_NOTA_REDACAO"]
PCT = np.round(np.arange(0, 100.001, 0.1), 1)
out = []
for ano in [2020, 2021, 2022, 2023, 2024, 2025]:
    pasta = BASE / "extraido" / str(ano)
    z = tri.Pasta(pasta) if pasta.exists() and any(pasta.rglob("RESULTADOS_*.csv")) else \
        tri.zipfile.ZipFile(BASE / "microdados" / f"microdados_enem_{ano}.zip")
    try:
        nome = tri.achar(z, f"DADOS/MICRODADOS_ENEM_{ano}.csv")
    except FileNotFoundError:
        nome = tri.achar(z, f"DADOS/RESULTADOS_{ano}.csv")
    vals = []
    for ch in pd.read_csv(z.open(nome), sep=";", encoding="latin1", usecols=COLS, dtype=str, chunksize=500_000):
        x = ch.apply(lambda c: pd.to_numeric(c.str.replace(",", "."), errors="coerce"))
        x = x[(x[COLS[:4]] > 0).all(axis=1) & x["NU_NOTA_REDACAO"].notna()]
        vals.append(x.mean(axis=1).to_numpy())
    v = np.concatenate(vals)
    q = np.percentile(v, PCT)
    out += [[ano, p, n] for p, n in zip(PCT, q)]
    print(ano, len(v), "media", round(v.mean(), 1), "p90", round(np.percentile(v, 90), 1), "p99", round(np.percentile(v, 99), 1), flush=True)
pd.DataFrame(out, columns=["ano", "pct", "nota"]).to_csv(BASE / "saida" / "distrib_media5.csv", index=False)
