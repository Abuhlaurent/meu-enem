"""Sorteia candidatos do arquivo inteiro de cada ano (acertos, notas e lingua estrangeira).

Saida: dados/saida/amostra_ANO.pkl. So quem fez os dois dias. Nao guarda numero de inscricao.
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
FRACAO = 0.12


def acertos(resp, gab):
    L = max(map(len, gab))
    R = np.frombuffer("".join(x.ljust(L, ".")[:L] for x in resp).encode("latin1"), "S1").reshape(-1, L)
    G = np.frombuffer("".join(x.ljust(L, "#")[:L] for x in gab).encode("latin1"), "S1").reshape(-1, L)
    return ((R == G) & (G != b"9") & (G != b"X")).sum(axis=1)


def sortear(ano):
    pasta = BASE / "extraido" / str(ano)
    z = tri.Pasta(pasta) if pasta.exists() and any(pasta.rglob("RESULTADOS_*.csv")) else \
        tri.zipfile.ZipFile(BASE / "microdados" / f"microdados_enem_{ano}.zip")
    try:
        nome = tri.achar(z, f"DADOS/MICRODADOS_ENEM_{ano}.csv")
    except FileNotFoundError:
        nome = tri.achar(z, f"DADOS/RESULTADOS_{ano}.csv")
    cols = ["TP_LINGUA", "NU_NOTA_REDACAO"] + [f"{p}_{a}" for a in AREAS for p in
            ("TP_PRESENCA", "CO_PROVA", "NU_NOTA", "TX_RESPOSTAS", "TX_GABARITO")]
    rng = np.random.default_rng(ano)
    out = []
    for ch in pd.read_csv(z.open(nome), sep=";", encoding="latin1", usecols=cols, dtype=str, chunksize=400_000):
        ch = ch[rng.random(len(ch)) < FRACAO]
        for a in AREAS:
            ch = ch[(ch[f"TP_PRESENCA_{a}"] == "1") & ch[f"TX_RESPOSTAS_{a}"].notna() & ch[f"TX_GABARITO_{a}"].notna()]
        if ch.empty:
            continue
        r = pd.DataFrame({"lingua": pd.to_numeric(ch["TP_LINGUA"]), "red": pd.to_numeric(ch["NU_NOTA_REDACAO"])}, index=ch.index)
        for a in AREAS:
            resp, gab = ch[f"TX_RESPOSTAS_{a}"].to_list(), ch[f"TX_GABARITO_{a}"].to_list()
            if a == "LC":
                gab = [(g[:5] if l == 0 else g[5:10]) + g[10:] if len(g) == 50 and len(x) == 45 else g
                       for g, x, l in zip(gab, resp, r.lingua)]
            r[f"ac_{a}"] = acertos(resp, gab)
            r[f"nota_{a}"] = pd.to_numeric(ch[f"NU_NOTA_{a}"].str.replace(",", "."))
            r[f"prova_{a}"] = pd.to_numeric(ch[f"CO_PROVA_{a}"])
        out.append(r[(r[[f"nota_{a}" for a in AREAS]] > 0).all(axis=1)])
    return pd.concat(out, ignore_index=True)


if __name__ == "__main__":
    for ano in ANOS:
        s = sortear(ano)
        s.to_pickle(BASE / "saida" / f"amostra_{ano}.pkl")
        print(ano, len(s), s.lingua.mean().round(3), flush=True)
