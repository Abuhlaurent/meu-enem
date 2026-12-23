# Meu ENEM

**Quanto você tirou? E quais cursos dá para tentar.**

Site aberto para quem fez o Enem 2026: você digita quantos acertou em cada área e vê uma estimativa da sua nota e onde ela chega no Sisu 2027, antes do resultado oficial.

👉 **Use aqui:** https://abuhlaurent.github.io/meu-enem/

> É uma estimativa, não o resultado oficial. Com o mesmo número de acertos a nota muda conforme *quais* questões você acertou (é assim que a TRI funciona). O site mostra o que aconteceu com quem acertou o mesmo tanto nos últimos seis anos. O número oficial vem do Inep.

## O que o site faz

| Aba | O que mostra |
|---|---|
| **Sua nota** | Você digita os acertos (0 a 45) por área e a redação. Aparece a nota estimada de cada área, a média e em quantos cursos você ficaria acima, perto ou abaixo do corte de 2026. |
| **Cursos no Sisu** | Busca por curso, cidade, UF, instituição e modalidade. Cada linha mostra a sua nota com os pesos daquele curso e a distância para o corte. Colunas ordenáveis. Clicando no curso: cortes de 2019 a 2026 e uma previsão para 2027 com faixa provável. |
| **A conta do Inep** | Como a nota TRI é calculada e a conferência da conta com a nota oficial de cada candidato. |
| **Acertos × pontos** | Para cada ano e área, a nota que cada número de acertos rendeu (mediana e faixa de 80% dos candidatos). |
| **Entre anos** | A mesma comparação lado a lado, mostrando que prova foi mais fácil ou mais difícil. |

Tem tema claro e escuro, funciona no celular e não envia nada para servidor nenhum: as contas rodam no seu navegador, e os acertos digitados ficam salvos só nele. A única chamada externa é o contador de visitantes do topo, que recebe só "+1" (detalhes na [metodologia](METODOLOGIA.md#6-privacidade)).

## Quanto dá para confiar

- **A conta da TRI é a mesma do Inep.** Recalculada para cerca de 25 mil candidatos por área e ano (2020–2025), bateu com a nota oficial com correlação de 1,00000 e erro médio de 0,03 ponto.
- **A estimativa pelos acertos tem margem.** Sem os parâmetros das questões de 2026 (que o Inep só publica com os microdados), a nota de cada área sai com erro médio de 19 a 39 pontos. Na média com a redação o erro médio é de 12 pontos, e 7 em cada 10 candidatos ficam dentro de ±16.
- **A previsão de corte para 2027 também.** Testada contra os anos de 2022 a 2026, a faixa mostrada acertou cerca de 78% dos cursos. Em 2026 o MEC passou a aceitar a melhor nota das três últimas edições do Enem, e os cortes subiram em média 26 pontos; nenhuma tendência anterior previa isso.

Os detalhes, números e testes estão em **[METODOLOGIA.md](METODOLOGIA.md)**.

## Como foi feito

1. **TRI refeita** a partir dos microdados do Enem (Inep): modelo logístico de 3 parâmetros, θ estimado por EAP com priori normal, escala de cada área. Script: [`scripts/tri.py`](scripts/tri.py).
2. **Tabela acertos → nota** de todos os presentes, por ano e área ([`resultados/acertos_*.csv`](resultados)).
3. **Margem de erro** de estimar a nota só pelos acertos, testando cada ano com as tabelas dos outros ([`scripts/margem.py`](scripts/margem.py), [`scripts/margem2.py`](scripts/margem2.py), [`scripts/amostra.py`](scripts/amostra.py), [`scripts/margem3.py`](scripts/margem3.py), que gera a conta usada no site).
4. **Notas de corte do Sisu 2019–2026**, das planilhas oficiais do MEC, e teste das regras de previsão ([`scripts/cortes.py`](scripts/cortes.py)).
5. **Pesos por curso e perfil dos aprovados**, dos dados abertos do Sisu, agregados por curso e modalidade sem guardar dado pessoal ([`scripts/sisu.py`](scripts/sisu.py)).
6. **Tudo junto** num arquivo de dados para o site ([`scripts/montar_dados.py`](scripts/montar_dados.py) → [`docs/painel_dados.js`](docs)).

## Rodar no seu computador

O site é estático. Para abrir, basta o arquivo [`docs/index.html`](docs/index.html) (dois cliques) ou um servidor qualquer:

```bash
python -m http.server 8000 --bind 127.0.0.1 --directory docs
```

Para refazer os dados do zero (precisa de ~25 GB livres e Python 3.10+):

```bash
pip install -r requirements.txt
python scripts/baixar.py           # microdados do Inep e planilhas do Sisu em dados/
python scripts/tri.py 2025         # repita para 2020 a 2025
python scripts/sisu.py             # precisa dos arquivos de dados/sisu (veja abaixo)
python scripts/cortes.py
python scripts/amostra.py          # sorteia candidatos de cada ano
python scripts/margem3.py          # estimativa de 2026 e margem de erro
python scripts/montar_dados.py     # gera docs/painel_dados.js
```

Os dados ficam em `dados/` (fora do Git). Para usar outra pasta, defina a variável `ENEM_DADOS`.

Os dados abertos da chamada regular do Sisu (`dadosabertos.mec.gov.br/sisu`) ficam atrás de uma proteção contra robôs. Baixe pelo navegador os arquivos `base_tratada_CR_*` e `chamada_regular_sisu_2022_1.csv` e coloque em `dados/sisu/`.

> ⚠️ O arquivo da chamada regular de 2022/1 traz nome, parte do CPF e data de nascimento dos candidatos. O `sisu.py` só guarda agregados por curso e modalidade. **Nunca suba esse arquivo nem nada derivado dele por candidato.**

## Fontes

- [Microdados do Enem — Inep](https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/microdados/enem)
- [Relatórios do Sisu (inscrições e notas de corte) — MEC](https://sisu.mec.gov.br/#/relatorio)
- [Dados abertos do Sisu — MEC](https://dadosabertos.mec.gov.br/sisu)

Projeto independente, sem ligação com o Inep ou o MEC.

## Contribuir

Contribuições são bem-vindas: correções, melhorias no site, testes de método, novos anos. Veja **[CONTRIBUTING.md](CONTRIBUTING.md)**. Fork à vontade.

## Licença

Código sob a [licença MIT](LICENSE). Os dados de origem são públicos, do Inep e do MEC.
