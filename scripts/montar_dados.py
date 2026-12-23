"""Junta saidas da TRI e do Sisu num dados.js compacto para o painel."""
import os
import json
from pathlib import Path
import pandas as pd

BASE = Path(os.environ.get("ENEM_DADOS") or Path(__file__).resolve().parents[1] / "dados")
S = BASE / "saida"

# --- TRI ---
acertos = pd.concat([pd.read_csv(p) for p in sorted(S.glob("acertos_*.csv"))])
val = pd.concat([pd.read_csv(p) for p in sorted(S.glob("validacao_*.csv"))])
val = val[val.D == 1.0]
tri = {}
for (ano, area), g in acertos.groupby(["ano", "area"]):
    g = g[g.n >= 30].sort_values("acertos")
    tri.setdefault(str(ano), {})[area] = g[["acertos", "n", "p10", "p25", "p50", "p75", "p90"]].values.tolist()
valid = val[["ano", "area", "n", "correlacao", "erro_medio_apos_escala", "escala_a", "escala_b"]].values.tolist()

# estimativa de 2026 e margem (margem3.py)
e26 = pd.read_csv(S / "estimativa_2026.csv")
est = {a: g.sort_values("acertos")[["nota", "margem"]].values.tolist() for a, g in e26.groupby("area")}
cov = pd.read_csv(S / "margem_cov.csv", index_col=0)
erro = {"Z": float(cov.Z.iloc[0]), "M": {a: {b: float(cov.loc[a, b]) for b in cov.index} for a in cov.index}}

# --- Sisu ---
d = pd.read_csv(S / "sisu_agregado.csv", low_memory=False)
d["SIGLA_IES"] = d["SIGLA_IES"].fillna("")
cursos_cols = ["CODIGO_CURSO", "SIGLA_IES", "NOME_IES", "UF_IES", "MUNICIPIO_CAMPUS", "NOME_CURSO", "GRAU", "TURNO"]
cur = d.sort_values(["ANO", "EDICAO"]).drop_duplicates("CODIGO_CURSO", keep="last")[cursos_cols].reset_index(drop=True)
idx_curso = {c: i for i, c in enumerate(cur.CODIGO_CURSO)}
ies_nomes = sorted(cur.NOME_IES.dropna().unique())
idx_ies = {n: i for i, n in enumerate(ies_nomes)}
mods = sorted(d.MOD_CONCORRENCIA.fillna("?").unique())
idx_mod = {m: i for i, m in enumerate(mods)}


def n(x, casas=None):
    if pd.isna(x):
        return None
    return round(float(x), casas) if casas is not None else int(x)


regs = []
for r in d.itertuples(index=False):
    regs.append([idx_curso[r.CODIGO_CURSO], int(r.ANO), int(r.EDICAO), idx_mod[r.MOD_CONCORRENCIA if isinstance(r.MOD_CONCORRENCIA, str) else "?"],
                 n(r.inscricoes), n(r.vagas_estimadas), n(r.nota_corte, 2),
                 [n(r.PESO_L, 1), n(r.PESO_CH, 1), n(r.PESO_CN, 1), n(r.PESO_M, 1), n(r.PESO_R, 1)],
                 n(r.MEDIA_MINIMA, 1), 1 if pd.notna(r.vagas) else 0])
    med = [n(getattr(r, "mediana_aprov_" + k), 1) for k in ("CN", "CH", "L", "M", "R")]
    if any(v is not None for v in med):
        regs[-1].append(med)
cursos = [[r.SIGLA_IES, idx_ies.get(r.NOME_IES, -1), r.UF_IES, r.MUNICIPIO_CAMPUS, r.NOME_CURSO, r.GRAU, r.TURNO]
          for r in cur.itertuples(index=False)]

# --- serie de cortes do Portal Sisu 2021-2025 ---
cs = pd.read_csv(S / "cortes_serie.csv", low_memory=False)
novos = cs[~cs.CO_IES_CURSO.isin(idx_curso)].drop_duplicates("CO_IES_CURSO")
for r in novos.itertuples(index=False):
    if r.NO_IES not in idx_ies:
        idx_ies[r.NO_IES] = len(ies_nomes); ies_nomes.append(r.NO_IES)
    idx_curso[r.CO_IES_CURSO] = len(cursos)
    cursos.append([r.SG_IES if isinstance(r.SG_IES, str) else "", idx_ies[r.NO_IES], r.SG_UF_CAMPUS,
                   r.NO_MUNICIPIO_CAMPUS, r.NO_CURSO, r.DS_GRAU, r.DS_TURNO])
mods_c = sorted(cs.DS_MOD_CONCORRENCIA.fillna("?").unique())
idx_mc = {m: i for i, m in enumerate(mods_c)}
cortes = {}
for (cod, amp, mod), g in cs.groupby(["CO_IES_CURSO", "AMPLA", "DS_MOD_CONCORRENCIA"]):
    g = g.sort_values("ANO")
    cortes.setdefault(str(idx_curso[cod]), []).append(
        [idx_mc[mod], int(amp), [[int(a), round(float(c), 2), n(v), n(i)] for a, c, v, i in
                                 zip(g.ANO, g.corte, g.vagas, g.insc)]])
mf = pd.read_csv(S / "cortes_margem_faixas.csv")
margem = {f"{r.fc}|{r.fv}": [round(r.p50, 1), round(r.p80, 1), int(r.n)] for r in mf.itertuples(index=False)}

dados = {"tri": tri, "est": est, "erro": erro, "validacao": valid, "ies": ies_nomes, "mods": mods, "cursos": cursos, "regs": regs,
         "modsC": mods_c, "cortes": cortes, "margem": margem}
txt = "window.DADOS=" + json.dumps(dados, ensure_ascii=False, separators=(",", ":")) + ";"
(Path(__file__).resolve().parents[1] / "docs" / "painel_dados.js").write_text(txt, encoding="utf-8")
print("painel_dados.js", round(len(txt.encode()) / 1e6, 1), "MB;", len(cursos), "cursos;", len(regs), "registros")
