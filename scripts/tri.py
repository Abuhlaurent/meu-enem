"""Recalcula a nota TRI do Enem a partir dos microdados do Inep e compara com a nota oficial.

Uso: python -I tri.py ANO [AMOSTRA]
Saidas em dados/saida/:
  validacao_ANO.csv   erro da nota recalculada vs oficial, por area
  acertos_ANO.csv     distribuicao da nota oficial por numero de acertos, por area
"""
import os
import sys, zipfile, io
from pathlib import Path
import numpy as np
import pandas as pd

BASE = Path(os.environ.get("ENEM_DADOS") or Path(__file__).resolve().parents[1] / "dados")
OUT = BASE / "saida"
OUT.mkdir(exist_ok=True)
AREAS = ["CN", "CH", "LC", "MT"]

# quadratura para EAP, priori N(0,1)
QUAD = np.linspace(-4, 4, 81)
PRIOR = np.exp(-0.5 * QUAD**2)


class Pasta:
    """Imita zipfile.ZipFile para uma pasta ja extraida (zips com deflate64)."""
    def __init__(self, raiz):
        self.raiz = Path(raiz)
    def namelist(self):
        return [p.relative_to(self.raiz).as_posix() for p in self.raiz.rglob("*") if p.is_file()]
    def open(self, nome):
        return open(self.raiz / nome, "rb")


def achar(z, padrao):
    for n in z.namelist():
        if padrao.lower() in n.lower().replace("\\", "/"):
            return n
    raise FileNotFoundError(padrao)


def carregar_itens(z, ano):
    nome = achar(z, f"DADOS/ITENS_PROVA_{ano}.csv")
    d = pd.read_csv(z.open(nome), sep=";", encoding="latin1")
    d["TP_LINGUA"] = d["TP_LINGUA"].fillna(-1).astype(int)
    provas = {}
    for prova, g in d.groupby("CO_PROVA"):
        area = g["SG_AREA"].iloc[0]
        if area == "LC":
            # ordem da string de 50: 5 ingles, 5 espanhol, 40 comuns
            g = g.assign(ordem=np.where(g.TP_LINGUA == 0, g.CO_POSICAO - 1,
                          np.where(g.TP_LINGUA == 1, g.CO_POSICAO + 4, g.CO_POSICAO + 4)))
        else:
            g = g.assign(ordem=g.CO_POSICAO - g.CO_POSICAO.min())
        g = g.sort_values("ordem")
        provas[int(prova)] = dict(area=area, ordem=g.ordem.to_numpy(), pos=g.CO_POSICAO.to_numpy() - g.CO_POSICAO.min(), lingua=g.TP_LINGUA.to_numpy(),
                                  a=g.NU_PARAM_A.to_numpy(float), b=g.NU_PARAM_B.to_numpy(float),
                                  c=g.NU_PARAM_C.to_numpy(float), gab=g.TX_GABARITO.astype(str).to_numpy(),
                                  aban=g.IN_ITEM_ABAN.fillna(0).to_numpy(int))
    return provas


def eap(resp_ok, a, b, c, D):
    """resp_ok: (n, k) 0/1; retorna theta EAP."""
    p = c[None, :] + (1 - c[None, :]) / (1 + np.exp(-D * a[None, :] * (QUAD[:, None] - b[None, :])))  # (q,k)
    lp1, lp0 = np.log(p), np.log1p(-p)
    ll = resp_ok @ lp1.T + (1 - resp_ok) @ lp0.T  # (n,q)
    ll -= ll.max(axis=1, keepdims=True)
    w = np.exp(ll) * PRIOR[None, :]
    return (w @ QUAD) / w.sum(axis=1)


def main():
    ano = int(sys.argv[1])
    amostra = int(sys.argv[2]) if len(sys.argv) > 2 else 40000
    pasta = BASE / "extraido" / str(ano)
    z = Pasta(pasta) if pasta.exists() and any(pasta.rglob("RESULTADOS_*.csv")) else \
        zipfile.ZipFile(BASE / "microdados" / f"microdados_enem_{ano}.zip")
    provas = carregar_itens(z, ano)
    try:
        nome = achar(z, f"DADOS/MICRODADOS_ENEM_{ano}.csv")
    except FileNotFoundError:
        nome = achar(z, f"DADOS/RESULTADOS_{ano}.csv")
    cols = ["TP_LINGUA"] + [f"{p}_{a}" for a in AREAS for p in
            ("TP_PRESENCA", "CO_PROVA", "NU_NOTA", "TX_RESPOSTAS", "TX_GABARITO")]
    rng = np.random.default_rng(ano)
    contagem = {a: {} for a in AREAS}   # area -> acertos -> lista de notas (amostrada)
    guardados = {a: [] for a in AREAS}
    total = 0
    for ch in pd.read_csv(z.open(nome), sep=";", encoding="latin1", usecols=cols, chunksize=400_000,
                          dtype=str):
        total += len(ch)
        for a in AREAS:
            s = ch[(ch[f"TP_PRESENCA_{a}"] == "1") & ch[f"NU_NOTA_{a}"].notna()
                   & ch[f"TX_RESPOSTAS_{a}"].notna()]
            s = s[pd.to_numeric(s[f"NU_NOTA_{a}"].str.replace(",", "."), errors="coerce") > 0]
            if s.empty:
                continue
            resp = s[f"TX_RESPOSTAS_{a}"].to_numpy(str)
            gab = s[f"TX_GABARITO_{a}"].to_numpy(str)
            nota = s[f"NU_NOTA_{a}"].str.replace(",", ".").astype(float).to_numpy()
            lingua = s["TP_LINGUA"].fillna("0").to_numpy(str)
            if a == "LC":
                # gabarito com as duas linguas (50) e resposta so com a escolhida (45): alinha
                gab = np.array([(g[0:5] if l.startswith("0") else g[5:10]) + g[10:]
                                if len(g) == 50 and len(r) == 45 else g
                                for g, r, l in zip(gab, resp, lingua)])
            L = max(len(x) for x in gab)
            R = np.frombuffer("".join(x.ljust(L, ".")[:L] for x in resp).encode("latin1"), "S1").reshape(-1, L)
            G = np.frombuffer("".join(x.ljust(L, "#")[:L] for x in gab).encode("latin1"), "S1").reshape(-1, L)
            acertos = ((R == G) & (G != b"9") & (G != b"X")).sum(axis=1)
            df = pd.DataFrame({"ac": acertos, "nota": nota})
            for ac, g in df.groupby("ac"):
                contagem[a].setdefault(ac, []).append(g.nota.to_numpy())
            # amostra para recalculo TRI
            frac = min(1.0, amostra * 1.5 / 5_000_000)
            m = rng.random(len(s)) < frac
            if m.any():
                guardados[a].append(pd.DataFrame({
                    "prova": s[f"CO_PROVA_{a}"].to_numpy()[m], "resp": resp[m], "nota": nota[m],
                    "lingua": s["TP_LINGUA"].to_numpy()[m]}))
        print(f"{ano}: {total:,} linhas lidas", flush=True)

    # tabela acertos -> nota
    linhas = []
    for a in AREAS:
        for ac, partes in sorted(contagem[a].items()):
            v = np.concatenate(partes)
            q = np.percentile(v, [0, 10, 25, 50, 75, 90, 100])
            linhas.append([ano, a, ac, len(v), *np.round(q, 1)])
    pd.DataFrame(linhas, columns=["ano", "area", "acertos", "n", "min", "p10", "p25", "p50", "p75", "p90", "max"]
                 ).to_csv(OUT / f"acertos_{ano}.csv", index=False)

    # recalculo e validacao
    val = []
    det = []
    for a in AREAS:
        if not guardados[a]:
            continue
        s = pd.concat(guardados[a]).head(amostra).reset_index(drop=True)
        s["lingua"] = s["lingua"].fillna("0")
        for D in (1.0, 1.7):
            calc = np.full(len(s), np.nan)
            for prova, g in s.groupby("prova"):
                it = provas.get(int(float(prova)))
                if it is None:
                    continue
                for lingua, gg in g.groupby("lingua"):
                    keep = it["aban"] == 0
                    if a == "LC":
                        lg = int(float(lingua)) if lingua not in (None, "nan") else 0
                        keep &= (it["lingua"] == -1) | (it["lingua"] == lg)
                    Lr = max(len(x) for x in gg.resp)
                    ordem = it["ordem"][keep] if (a != "LC" or Lr >= 50) else it["pos"][keep]
                    R = np.array([list(x.ljust(Lr, ".")) for x in gg.resp.to_numpy(str)])
                    if R.shape[1] <= ordem.max():
                        continue
                    ok = (R[:, ordem] == it["gab"][keep][None, :]).astype(float)
                    th = eap(ok, it["a"][keep], it["b"][keep], it["c"][keep], D)
                    calc[gg.index.to_numpy()] = 500 + 100 * th
            v = ~np.isnan(calc)
            print(a, D, 'recalculados', int(v.sum()), 'de', len(s), flush=True)
            if not v.any():
                print(s.head(3).to_string()); continue
            # ajuste linear (escala) para ver se a forma bate
            coef = np.polyfit(calc[v], s.nota.to_numpy()[v], 1)
            aj = np.polyval(coef, calc[v])
            val.append([ano, a, D, int(v.sum()),
                        round(float(np.mean(np.abs(calc[v] - s.nota.to_numpy()[v]))), 2),
                        round(float(np.corrcoef(calc[v], s.nota.to_numpy()[v])[0, 1]), 5),
                        round(coef[0], 4), round(coef[1], 2),
                        round(float(np.mean(np.abs(aj - s.nota.to_numpy()[v]))), 2)])
    pd.DataFrame(val, columns=["ano", "area", "D", "n", "erro_medio_bruto", "correlacao", "escala_a",
                               "escala_b", "erro_medio_apos_escala"]).to_csv(OUT / f"validacao_{ano}.csv", index=False)
    print(pd.read_csv(OUT / f"validacao_{ano}.csv").to_string())


if __name__ == "__main__":
    main()
