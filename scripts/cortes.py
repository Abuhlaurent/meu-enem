"""Serie de notas de corte do Sisu 2019-2026 (planilhas oficiais de sisu.mec.gov.br/#/relatorio) e margem de previsao.

1. padroniza as 5 planilhas
2. confere 2022/1 contra o NOTA_CORTE dos dados abertos do MEC
3. mede quanto o corte muda de um ano para o outro, por curso+modalidade
4. backtest: preve o corte do ano seguinte com 3 regras e mede o erro
Saidas: saida/cortes_serie.csv, saida/cortes_margem.csv
"""
import os
import re
from pathlib import Path
import numpy as np
import pandas as pd

BASE = Path(os.environ.get("ENEM_DADOS") or Path(__file__).resolve().parents[1] / "dados")
C = BASE / "cortes"
S = BASE / "saida"

# converte as planilhas baixadas (baixar.py) para .pkl, uma vez
for x in sorted((C / "oficial").glob("*.xlsx")):
    pk = x.with_suffix(".pkl")
    if not pk.exists():
        xl = pd.ExcelFile(x)
        aba = [n for n in xl.sheet_names if not n.lower().startswith("dicion")][0]
        pd.read_excel(xl, sheet_name=aba).to_pickle(pk)

partes = []
for f in sorted((C / "oficial").glob("*.pkl")):
    d = pd.read_pickle(f)
    ano = int(re.search(r"20\d\d", f.stem).group())
    d = d.rename(columns={"QT_VAGAS_OFERTADAS": "QT_VAGAS_CONCORRENCIA", "TP_MODALIDADE": "TP_MOD_CONCORRENCIA"})
    d["ANO"] = ano
    partes.append(d)
d = pd.concat(partes, ignore_index=True)
d["NU_NOTACORTE"] = pd.to_numeric(d["NU_NOTACORTE"], errors="coerce")
d["DS_MOD_CONCORRENCIA"] = d["DS_MOD_CONCORRENCIA"].astype(str).str.strip()
d["AMPLA"] = d["DS_MOD_CONCORRENCIA"].str.lower().str.startswith("ampla")
d["TIPO"] = np.where(d["AMPLA"], "Ampla concorrência", d["TP_MOD_CONCORRENCIA"].astype(str))
print(d.groupby("ANO").agg(linhas=("CO_IES_CURSO", "size"), cursos=("CO_IES_CURSO", "nunique"),
                           com_corte=("NU_NOTACORTE", "count")).to_string())

# 2. conferencia 2022/1
mec = pd.read_csv(S / "sisu_agregado.csv", low_memory=False)
mec = mec[(mec.ANO == 2022) & (mec.EDICAO == 1) & mec.nota_corte.notna() & mec.MOD_CONCORRENCIA.str.startswith("Ampla")]
p = d[(d.ANO == 2022) & d.AMPLA][["CO_IES_CURSO", "NU_NOTACORTE"]]
j = mec.merge(p, left_on="CODIGO_CURSO", right_on="CO_IES_CURSO")
dif = (j.nota_corte - j.NU_NOTACORTE).abs()
print(f"\nConferencia 2022/1 (ampla): {len(j)} cursos, iguais (<0,01): {(dif < 0.01).mean():.1%}, dif. media {dif.mean():.2f}")

# 3. serie por curso + modalidade (ampla e cada cota pelo codigo de tipo)
chave = ["CO_IES_CURSO", "AMPLA", "DS_MOD_CONCORRENCIA"]
serie = d[d.NU_NOTACORTE > 0].groupby(chave + ["ANO"]).agg(
    corte=("NU_NOTACORTE", "max"), vagas=("QT_VAGAS_CONCORRENCIA", "sum"), insc=("QT_INSCRICAO", "sum")).reset_index()
info = d.sort_values("ANO").drop_duplicates("CO_IES_CURSO", keep="last")[
    ["CO_IES_CURSO", "SG_IES", "NO_IES", "NO_CURSO", "DS_GRAU", "DS_TURNO", "NO_MUNICIPIO_CAMPUS", "SG_UF_CAMPUS"]]
serie.merge(info, on="CO_IES_CURSO").to_csv(S / "cortes_serie.csv", index=False, encoding="utf-8")

w = serie.pivot_table(index=chave, columns="ANO", values="corte")
anos = sorted(w.columns)
var = []
for a0, a1 in zip(anos, anos[1:]):
    x = (w[a1] - w[a0]).dropna()
    var.append([a0, a1, len(x), x.mean(), x.abs().mean(), np.percentile(x.abs(), 90)])
print("\nMudanca do corte de um ano para o outro (mesmo curso e modalidade):")
print(pd.DataFrame(var, columns=["de", "para", "n", "media", "erro_abs_medio", "p90_abs"]).round(1).to_string(index=False))

# 4. backtest de regras de previsao
regras = {
    "ultimo_ano": lambda h: h[-1],
    "media_2_anos": lambda h: np.mean(h[-2:]),
    "media_ate_4": lambda h: np.mean(h[-4:]),
}
linhas = []
for alvo in anos[2:]:
    hist = w[[a for a in anos if a < alvo]]
    real = w[alvo]
    ok = real.notna() & hist.notna().sum(axis=1).ge(2)
    for nome, f in regras.items():
        prev = hist[ok].apply(lambda r: f(r.dropna().to_numpy()), axis=1)
        e = (prev - real[ok])
        amp = e[e.index.get_level_values("AMPLA")]
        for grupo, ee in (("todas", e), ("ampla", amp)):
            linhas.append([alvo, nome, grupo, len(ee), ee.abs().mean(), np.percentile(ee.abs(), 50),
                           np.percentile(ee.abs(), 80), np.percentile(ee.abs(), 90)])
m = pd.DataFrame(linhas, columns=["ano_alvo", "regra", "grupo", "n", "erro_medio", "p50", "p80", "p90"])
m.to_csv(S / "cortes_margem.csv", index=False)
print("\nBacktest (erro absoluto em pontos da media ponderada):")
print(m.groupby(["grupo", "regra"])[["n", "erro_medio", "p50", "p80", "p90"]].mean().round(1).to_string())


# 5. correcao pela regua de cada Enem: corte -> percentil no Enem usado -> nota no Enem seguinte
dist = pd.read_csv(S / "distrib_media5.csv")
Q = {a: g.sort_values("pct") for a, g in dist.groupby("ano")}


def para_pct(nota, enem):
    g = Q[enem]; return np.interp(nota, g.nota, g.pct)


def de_pct(pct, enem):
    g = Q[enem]; return np.interp(pct, g.pct, g.nota)


linhas = []
for alvo in anos[2:]:
    real = w[alvo]
    hist = w[[a for a in anos if a < alvo]]
    ok = real.notna() & hist.notna().sum(axis=1).ge(2)
    for nome, k in (("regua_ultimo", 1), ("regua_media_2", 2)):
        def f(r):
            r = r.dropna()
            r = r.iloc[-k:]
            return np.mean([de_pct(para_pct(v, a - 1), alvo - 1) for a, v in r.items()])
        prev = hist[ok].apply(f, axis=1)
        e = prev - real[ok]
        amp = e[e.index.get_level_values("AMPLA")]
        for grupo, ee in (("todas", e), ("ampla", amp)):
            linhas.append([alvo, nome, grupo, len(ee), ee.abs().mean(), np.percentile(ee.abs(), 50),
                           np.percentile(ee.abs(), 80), np.percentile(ee.abs(), 90)])
m2 = pd.concat([m, pd.DataFrame(linhas, columns=m.columns)])
m2.to_csv(S / "cortes_margem.csv", index=False)
print("\nCom correcao pela regua do Enem:")
print(m2.groupby(["grupo", "regra"])[["n", "erro_medio", "p50", "p80", "p90"]].mean().round(1).to_string())
print(m2[m2.grupo == "ampla"].pivot(index="ano_alvo", columns="regra", values="erro_medio").round(1).to_string())


# 6. margem por tipo de curso (ampla, regra media_2_anos)
vg = serie.pivot_table(index=chave, columns="ANO", values="vagas")
reg = []
for alvo in anos[2:]:
    hist = w[[a for a in anos if a < alvo]]; real = w[alvo]
    ok = real.notna() & hist.notna().sum(axis=1).ge(2) & w.index.get_level_values("AMPLA")
    prev = hist[ok].apply(lambda r: r.dropna().iloc[-2:].mean(), axis=1)
    reg.append(pd.DataFrame({"erro": (prev - real[ok]).abs(), "prev": prev,
                             "vagas": vg.loc[ok[ok].index, [a for a in anos if a < alvo]].iloc[:, -1]}))
reg = pd.concat(reg)
reg["faixa_corte"] = pd.cut(reg.prev, [0, 600, 650, 700, 750, 800, 1000], labels=["<600", "600-650", "650-700", "700-750", "750-800", "800+"])
reg["faixa_vagas"] = pd.cut(reg.vagas, [0, 10, 20, 40, 1e9], labels=["ate 10", "11-20", "21-40", "41+"])
f = lambda g: pd.Series({"n": len(g), "p50": g.erro.median(), "p80": g.erro.quantile(.8), "p90": g.erro.quantile(.9)})
print("\nAmpla, por faixa de corte previsto:"); print(reg.groupby("faixa_corte", observed=True).apply(f).round(1).to_string())
print("\nAmpla, por vagas na ampla:"); print(reg.groupby("faixa_vagas", observed=True).apply(f).round(1).to_string())


# 7. tabela de margem (ampla) por faixa de corte x faixa de vagas, para o painel
reg["fc"] = reg["faixa_corte"].astype(str); reg["fv"] = reg["faixa_vagas"].astype(str)
tm = reg.groupby(["fc", "fv"]).erro.agg(n="size", p50="median", p80=lambda s: s.quantile(.8)).reset_index()
tm.to_csv(S / "cortes_margem_faixas.csv", index=False)
print("\nTabela de margem p80 (corte x vagas):")
print(tm.pivot(index="fc", columns="fv", values="p80").round(0).to_string())
