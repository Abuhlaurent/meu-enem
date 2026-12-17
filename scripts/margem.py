"""Mede a margem de erro de estimar a nota so pelos acertos.

Cenarios:
  A) tabela do proprio ano (so possivel depois do resultado)
  B) media das tabelas dos outros anos (o caso real: antes do resultado)
Erro por area e na media simples das 4 areas.
"""
import os
import sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
import tri

BASE = Path(os.environ.get("ENEM_DADOS") or Path(__file__).resolve().parents[1] / "dados")
AREAS = ["CN", "CH", "LC", "MT"]
ANOS = [2020, 2021, 2022, 2023, 2024, 2025]
tab = pd.concat(pd.read_csv(BASE / "saida" / f"acertos_{a}.csv") for a in ANOS)
med = tab.pivot_table(index=["area", "acertos"], columns="ano", values="p50")


def amostra(ano, n=150_000):
    pasta = BASE / "extraido" / str(ano)
    z = tri.Pasta(pasta) if pasta.exists() and any(pasta.rglob("RESULTADOS_*.csv")) else \
        tri.zipfile.ZipFile(BASE / "microdados" / f"microdados_enem_{ano}.zip")
    try:
        nome = tri.achar(z, f"DADOS/MICRODADOS_ENEM_{ano}.csv")
    except FileNotFoundError:
        nome = tri.achar(z, f"DADOS/RESULTADOS_{ano}.csv")
    cols = ["TP_LINGUA"] + [f"{p}_{a}" for a in AREAS for p in ("TP_PRESENCA", "NU_NOTA", "TX_RESPOSTAS", "TX_GABARITO")]
    out = []
    for ch in pd.read_csv(z.open(nome), sep=";", encoding="latin1", usecols=cols, dtype=str, chunksize=300_000):
        ok = np.ones(len(ch), bool)
        for a in AREAS:
            ok &= (ch[f"TP_PRESENCA_{a}"] == "1").to_numpy() & ch[f"TX_RESPOSTAS_{a}"].notna().to_numpy()
        ch = ch[ok]
        r = pd.DataFrame(index=ch.index)
        for a in AREAS:
            resp = ch[f"TX_RESPOSTAS_{a}"].to_numpy(str)
            gab = ch[f"TX_GABARITO_{a}"].fillna("").to_numpy(str)
            if a == "LC":
                lg = ch["TP_LINGUA"].fillna("0").to_numpy(str)
                gab = np.array([(g[0:5] if l.startswith("0") else g[5:10]) + g[10:] if len(g) == 50 and len(x) == 45 else g
                                for g, x, l in zip(gab, resp, lg)])
            r[f"ac_{a}"] = [sum(1 for p, q in zip(x, g) if p == q and q not in "9X") for x, g in zip(resp, gab)]
            r[f"nota_{a}"] = ch[f"NU_NOTA_{a}"].str.replace(",", ".").astype(float)
        r = r[(r[[f"nota_{a}" for a in AREAS]] > 0).all(axis=1)]
        out.append(r)
        if sum(len(o) for o in out) >= n:
            break
    return pd.concat(out).head(n)


if __name__ == "__main__":
    linhas = []
    for ano in ANOS:
        s = amostra(ano)
        outros = [y for y in ANOS if y != ano]
        for cen, f in (("A_mesmo_ano", lambda a, k: med.loc[a][ano].reindex(k).to_numpy()),
                       ("B_outros_anos", lambda a, k: med.loc[a][outros].mean(axis=1).reindex(k).to_numpy())):
            prev = {a: f(a, s[f"ac_{a}"]) for a in AREAS}
            for a in AREAS:
                e = prev[a] - s[f"nota_{a}"].to_numpy()
                e = e[~np.isnan(e)]
                linhas.append([ano, cen, a, np.mean(np.abs(e)), np.percentile(np.abs(e), 90)])
            pm = np.nanmean(np.column_stack([prev[a] for a in AREAS]), axis=1)
            rm = s[[f"nota_{a}" for a in AREAS]].mean(axis=1).to_numpy()
            e = pm - rm
            linhas.append([ano, cen, "MEDIA4", np.mean(np.abs(e)), np.percentile(np.abs(e), 90)])
        print(ano, len(s), flush=True)

    r = pd.DataFrame(linhas, columns=["ano", "cenario", "area", "erro_medio", "erro_p90"])
    r.to_csv(BASE / "saida" / "margem.csv", index=False)
    print(r.groupby(["cenario", "area"])[["erro_medio", "erro_p90"]].mean().round(1).to_string())
    print(r[r.area == "MEDIA4"].pivot(index="ano", columns="cenario", values="erro_p90").round(1).to_string())
