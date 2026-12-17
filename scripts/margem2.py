"""Testa se os acertos das 4 areas juntas preveem melhor a nota de cada area.

Validacao honesta: treina em 5 anos, testa no 6o (o ano a prever nunca entra no treino).
Modelo: aditivo, uma constante por (area, numero de acertos), para cada area-alvo.
"""
import os
import sys, pickle
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
from margem import amostra, ANOS, AREAS  # noqa: E402  (reaproveita a leitura)

BASE = Path(os.environ.get("ENEM_DADOS") or Path(__file__).resolve().parents[1] / "dados")
cache = BASE / "saida" / "amostras.pkl"
if cache.exists():
    S = pickle.load(open(cache, "rb"))
else:
    S = {a: amostra(a, 120_000) for a in ANOS}
    pickle.dump(S, open(cache, "wb"))


def X(df):
    cols = []
    for a in AREAS:
        k = df[f"ac_{a}"].clip(0, 45).to_numpy()
        m = np.zeros((len(df), 46)); m[np.arange(len(df)), k] = 1
        cols.append(m)
    return np.hstack(cols)


linhas = []
for teste in ANOS:
    tr = pd.concat([S[a] for a in ANOS if a != teste]); te = S[teste]
    Xtr, Xte = X(tr), X(te)
    prev = {}
    for a in AREAS:
        w, *_ = np.linalg.lstsq(Xtr, tr[f"nota_{a}"].to_numpy(), rcond=None)
        prev[a] = Xte @ w
        e = np.abs(prev[a] - te[f"nota_{a}"].to_numpy())
        linhas.append([teste, a, e.mean(), np.percentile(e, 90)])
    pm = np.mean([prev[a] for a in AREAS], axis=0)
    e = np.abs(pm - te[[f"nota_{a}" for a in AREAS]].mean(axis=1).to_numpy())
    linhas.append([teste, "MEDIA4", e.mean(), np.percentile(e, 90)])

r = pd.DataFrame(linhas, columns=["ano", "area", "erro_medio", "erro_p90"])
r.to_csv(BASE / "saida" / "margem_modelo4areas.csv", index=False)
print(r.groupby("area")[["erro_medio", "erro_p90"]].mean().round(1).to_string())
