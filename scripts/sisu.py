"""Agrega a chamada regular do Sisu por curso e modalidade, sem guardar dado pessoal.

Saida: dados/saida/sisu_agregado.csv
Colunas: ano, edicao, ies, sigla, uf, municipio, codigo_curso, curso, grau, turno, tipo_mod, modalidade,
         inscricoes, aprovados, vagas, pesos (L,CH,CN,M,R), media_minima, nota_corte (so 2022/1)
"""
import os
import zipfile, io
from pathlib import Path
import pandas as pd

BASE = Path(os.environ.get("ENEM_DADOS") or Path(__file__).resolve().parents[1] / "dados")
OUT = BASE / "saida"
OUT.mkdir(exist_ok=True)

# nomes antigos (2020/2021) -> nomes novos
REN = {"NU_ANO": "ANO", "NU_EDICAO": "EDICAO", "CO_IES": "CODIGO_IES", "NO_IES": "NOME_IES",
       "SG_UF_IES": "UF_IES", "NO_MUNUCIPIO_CAMPUS": "MUNICIPIO_CAMPUS", "CO_IES_CURSO": "CODIGO_CURSO",
       "NO_CURSO": "NOME_CURSO", "DS_GRAU": "GRAU", "DS_TURNO": "TURNO", "TP_MOD_CONCORRENCIA":
       "TIPO_MOD_CONCORRENCIA", "DS_MOD_CONCORRENCIA": "MOD_CONCORRENCIA", "NU_PESO_L": "PESO_L",
       "NU_PESO_CH": "PESO_CH", "NU_PESO_CN": "PESO_CN", "NU_PESO_M": "PESO_M", "NU_PESO_R": "PESO_R",
       "ST_APROVADO": "APROVADO", "NO_MUNICIPIO_CAMPUS": "MUNICIPIO_CAMPUS"}
CHAVE = ["ANO", "EDICAO", "NOME_IES", "SIGLA_IES", "UF_IES", "MUNICIPIO_CAMPUS", "CODIGO_CURSO", "NOME_CURSO",
         "GRAU", "TURNO", "TIPO_MOD_CONCORRENCIA", "MOD_CONCORRENCIA"]
FIXOS = ["PESO_L", "PESO_CH", "PESO_CN", "PESO_M", "PESO_R", "MEDIA_MINIMA"]
EXTRA = ["QT_VAGAS_CONCORRENCIA", "NOTA_CORTE"]
PESSOAIS = {"INSCRITO", "NO_INSCRITO", "CPF", "INSCRICAO_ENEM", "SEXO", "DATA_NASCIMENTO", "UF_CANDIDATO",
            "MUNICIPIO_CANDIDATO"}


def num(s):
    return pd.to_numeric(s.astype(str).str.replace(",", ".", regex=False), errors="coerce")


def abrir(caminho):
    if caminho.suffix == ".zip":
        z = zipfile.ZipFile(caminho)
        raw = z.open(z.namelist()[0])
    else:
        raw = open(caminho, "rb")
    cab = raw.peek(4096) if hasattr(raw, "peek") else b""
    try:
        cab.decode("utf-8"); enc = "utf-8"
    except UnicodeDecodeError:
        enc = "latin1"
    linha = io.TextIOWrapper(raw, encoding=enc, newline="")
    primeira = linha.readline()
    sep = "|" if primeira.count("|") > primeira.count(",") else ","
    cols = [c.strip('"') for c in primeira.strip().split(sep)]
    return linha, sep, cols, enc


def agregar(caminho):
    fh, sep, cols, enc = abrir(caminho)
    usar = [c for c in cols if c not in PESSOAIS]
    partes = []
    aprov_notas = []
    NOTAS = ["NOTA_L", "NOTA_CH", "NOTA_CN", "NOTA_M", "NOTA_R"]
    for ch in pd.read_csv(fh, sep=sep, names=cols, usecols=usar, dtype=str, chunksize=500_000,
                          encoding_errors="replace"):
        ch = ch.rename(columns=REN)
        if "SIGLA_IES" not in ch:
            ch["SIGLA_IES"] = ""
        ch["APROVADO"] = ch["APROVADO"].astype(str).str.upper().str.startswith("S")
        for c in FIXOS + [e for e in EXTRA if e in ch]:
            ch[c] = num(ch[c])
        agg = {"APROVADO": ["size", "sum"], **{c: "first" for c in FIXOS}}
        for e in EXTRA:
            if e in ch:
                agg[e] = "max"
        g = ch.groupby(CHAVE, dropna=False).agg(agg)
        g.columns = ["inscricoes", "aprovados"] + FIXOS + [e for e in EXTRA if e in ch]
        partes.append(g)
        if "NOTA_L" in ch:
            ap = ch[ch["APROVADO"]].copy()
            for c in NOTAS:
                ap[c] = num(ap[c])
            aprov_notas.append(ap[CHAVE + NOTAS])
    t = pd.concat(partes)
    soma = t.groupby(level=list(range(len(CHAVE))), dropna=False).agg(
        {"inscricoes": "sum", "aprovados": "sum", **{c: "first" for c in t.columns if c not in ("inscricoes", "aprovados")}})
    soma = soma.reset_index()
    if aprov_notas:
        # mediana das notas por area entre os aprovados da chamada regular
        med = pd.concat(aprov_notas).groupby(CHAVE, dropna=False)[NOTAS].median().round(1)
        med.columns = ["mediana_aprov_" + c[5:] for c in NOTAS]
        soma = soma.merge(med.reset_index(), on=CHAVE, how="left")
    print(caminho.name, len(soma), "grupos", enc, flush=True)
    return soma


def main():
    arquivos = sorted((BASE / "sisu").glob("base_tratada_CR_*")) + [BASE / "sisu" / "chamada_regular_sisu_2022_1.csv"]
    tudo = pd.concat([agregar(a) for a in arquivos], ignore_index=True)
    tudo = tudo.rename(columns={"QT_VAGAS_CONCORRENCIA": "vagas", "NOTA_CORTE": "nota_corte"})
    if "vagas" not in tudo:
        tudo["vagas"] = pd.NA
    tudo["vagas_estimadas"] = tudo["vagas"].fillna(tudo["aprovados"])
    tudo["candidatos_por_vaga"] = (tudo["inscricoes"] / tudo["vagas_estimadas"].where(tudo["vagas_estimadas"] > 0)).round(2)
    tudo.to_csv(OUT / "sisu_agregado.csv", index=False, encoding="utf-8")
    print(tudo.groupby(["ANO", "EDICAO"]).agg(cursos=("CODIGO_CURSO", "nunique"), inscricoes=("inscricoes", "sum"),
                                              aprovados=("aprovados", "sum"), com_corte=("nota_corte", "count")))


if __name__ == "__main__":
    main()
