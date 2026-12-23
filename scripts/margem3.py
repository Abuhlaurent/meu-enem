"""Teste da estimativa que o site usa: preve cada ano so com os anos ANTERIORES.

- CN, CH, MT: media das medianas dos anos anteriores.
- LC: media com peso que cai pela metade a cada ano (a nota por acerto vem caindo desde 2020).
- Anos sem gente suficiente num numero de acertos entram pela variacao, nao pela media crua.
- Margem do curso = Z * raiz(w' M w) / soma(w), com M = produto medio dos erros entre areas.

Saidas: margem_futuro.csv (erro por ano), margem_cov.csv (a matriz M e o Z usados no site) e
estimativa_2026.csv (nota por acerto, com a faixa em que caem 7 de cada 10).
Rode antes: amostra.py
"""
import os
from pathlib import Path
import numpy as np
import pandas as pd

BASE = Path(os.environ.get("ENEM_DADOS") or Path(__file__).resolve().parents[1] / "dados")
S = BASE / "saida"
AREAS = ["CN", "CH", "LC", "MT"]
ANOS = [2020, 2021, 2022, 2023, 2024, 2025]
PESOS = {"iguais": (1, 1, 1, 1, 1), "sem_redacao": (1, 1, 1, 1, 0), "exatas": (3, 1, 2, 4, 2),
         "humanas": (1, 4, 3, 1, 3), "saude": (4, 1, 2, 2, 2)}  # CN CH LC MT R
tab = pd.concat(pd.read_csv(S / f"acertos_{a}.csv") for a in ANOS)
# 45 acertos tem nota praticamente unica, entao vale mesmo com pouca gente
P50 = tab[(tab.n >= 30) | (tab.acertos == 45)].pivot_table(index=["area", "acertos"], columns="ano", values="p50")


def estimativa(area, anos, alvo, novo=True):
    """Nota estimada para 0..45 acertos no ano alvo, usando so `anos`."""
    m = P50.loc[area].reindex(range(46))[anos].to_numpy()
    if not novo:
        return np.nanmean(m, axis=1)
    w = np.array([0.5 ** (alvo - y) if area == "LC" else 1.0 for y in anos])

    def media(v):
        ok = ~np.isnan(v)
        return (v[ok] * w[ok]).sum() / w[ok].sum() if ok.any() else np.nan
    r = np.full(46, np.nan)
    r[20] = media(m[20])
    for k in range(21, 46):
        r[k] = r[k - 1] + media(m[k] - m[k - 1])
    for k in range(19, -1, -1):
        r[k] = r[k + 1] - media(m[k + 1] - m[k])
    return r


if __name__ == "__main__":
    E, linhas = {}, []
    for t in ANOS[2:]:
        s = pd.read_pickle(S / f"amostra_{t}.pkl").sample(60000, random_state=1)
        ant = [y for y in ANOS if y < t]
        for novo in (False, True):
            e = np.array([estimativa(a, ant, t, novo)[s[f"ac_{a}"]] - s[f"nota_{a}"].to_numpy() for a in AREAS])
            e = e[:, ~np.isnan(e).any(axis=0)]
            E[t, novo] = e
            linhas.append([t, "novo" if novo else "antigo", *np.abs(e).mean(axis=1),
                           *[np.abs(np.dot(w[:4], e)).mean() / sum(w) for w in PESOS.values()]])
    r = pd.DataFrame(linhas, columns=["ano", "metodo", *AREAS, *PESOS]).round(2)
    r.to_csv(S / "margem_futuro.csv", index=False)
    print(r.sort_values(["metodo", "ano"]).to_string(index=False))
    print(r.groupby("metodo").mean().round(1).drop(columns="ano").to_string())

    M = np.mean([E[t, True] @ E[t, True].T / E[t, True].shape[1] for t in ANOS[2:]], axis=0)
    razao = {n: np.concatenate([np.abs(np.dot(w[:4], E[t, True])) for t in ANOS[2:]]) / np.sqrt(np.dot(w[:4], M @ w[:4]))
             for n, w in PESOS.items()}
    Z = float(np.mean([np.percentile(v, 70) for v in razao.values()]))
    pd.DataFrame(M.round(1), index=AREAS, columns=AREAS).assign(Z=round(Z, 3)).to_csv(S / "margem_cov.csv")
    print(M.round(0), "Z", round(Z, 3))
    for n, w in PESOS.items():
        mg = Z * np.sqrt(np.dot(w[:4], M @ w[:4])) / sum(w)
        cob = [np.mean(np.abs(np.dot(w[:4], E[t, True])) / sum(w) <= mg) * 100 for t in ANOS[2:]]
        print(f"{n:12s} margem +-{mg:.1f}  cobre {np.mean(cob):.0f}%  por ano {np.round(cob)}")
    print({a: estimativa(a, ANOS, 2026)[[20, 30, 40, 43, 44, 45]].round(1).tolist() for a in AREAS})
    print("antes", {a: estimativa(a, ANOS, 2026, False)[[20, 30, 40, 43, 44, 45]].round(1).tolist() for a in AREAS})
    linhas = []
    for a in AREAS:
        K, D = [], []
        for t in ANOS[2:]:
            s = pd.read_pickle(S / f"amostra_{t}.pkl")
            k = s[f"ac_{a}"].to_numpy()
            K.append(k); D.append(np.abs(estimativa(a, [y for y in ANOS if y < t], t)[k] - s[f"nota_{a}"].to_numpy()))
        K, D = np.concatenate(K), np.concatenate(D)
        est = estimativa(a, ANOS, 2026)
        for k in range(46):
            linhas.append([a, k, round(est[k], 1), round(float(np.nanpercentile(D[np.abs(K - k) <= 3], 70)), 1)])
    f = pd.DataFrame(linhas, columns=["area", "acertos", "nota", "margem"])
    f.to_csv(S / "estimativa_2026.csv", index=False)
    print(f[f.acertos.isin([0, 10, 20, 30, 40, 45])].pivot(index="acertos", columns="area").to_string())
    assert f.notna().all().all()
    for a in AREAS:
        assert (np.diff(estimativa(a, ANOS, 2026)) > 0).all(), a
