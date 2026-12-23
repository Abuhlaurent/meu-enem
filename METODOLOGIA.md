# Metodologia

Como cada número do site foi calculado, com os testes que medem quanto confiar nele.

## 1. A nota TRI, refeita

O Inep publica, para cada edição do Enem, os microdados dos participantes (respostas, gabarito, nota oficial) e os parâmetros de cada questão (`ITENS_PROVA_ANO.csv`: discriminação *a*, dificuldade *b* e acerto ao acaso *c*). Com isso dá para refazer a nota de cada candidato.

**Modelo.** Logístico de 3 parâmetros, sem o fator de escala 1,7:

```
P(acerto | θ) = c + (1 − c) / (1 + exp(−a·(θ − b)))
```

**Estimativa de θ.** EAP (média a posteriori) com priori normal padrão, integrada em 81 pontos de −4 a 4. Questões anuladas (`IN_ITEM_ABAN = 1`, ou `X` no gabarito) ficam de fora.

**Escala de cada área** (θ → nota):

| Área | Nota |
|---|---|
| Ciências da Natureza | 501,1 + 113,1·θ |
| Ciências Humanas | 501,5 + 112,3·θ |
| Linguagens | 500,0 + 108,1·θ |
| Matemática | 500,0 + 129,7·θ |

**Detalhes que pegam.**
- Em Linguagens, de 2021 em diante a string de respostas tem 45 caracteres (só a língua estrangeira escolhida), mas o gabarito continua com 50 (inglês e espanhol). O gabarito é recortado pela língua (`TP_LINGUA`) antes de contar acertos.
- De 2024 em diante, respostas e notas vêm em `RESULTADOS_ANO.csv`, separadas de `PARTICIPANTES_ANO.csv`.
- O zip de 2025 usa *deflate64*, que o Python não lê: extraia com 7-Zip ou `unzip` para `dados/extraido/2025/`. O `tri.py` usa a pasta extraída quando ela existe.

**Conferência com a nota oficial.** Amostra de cerca de 25 mil candidatos por área e ano:

| Ano | Natureza | Humanas | Linguagens | Matemática |
|---|---|---|---|---|
| 2020 | 0,03 | 0,03 | 1,07 | 0,03 |
| 2021 | 0,02 | 0,03 | 0,03 | 0,03 |
| 2022 | 0,03 | 0,03 | 0,02 | 0,03 |
| 2023 | 0,03 | 0,03 | 0,03 | 0,03 |
| 2024 | 0,03 | 0,03 | 0,02 | 0,03 |
| 2025 | 0,03 | 0,03 | 0,03 | 0,03 |

Erro médio absoluto, em pontos, entre a nota recalculada e a oficial. Correlação de 1,00000 em todos os casos, menos Linguagens 2020 (0,997). Com o fator 1,7 o erro sobe para 5 a 14 pontos, o que confirma que o Inep usa o modelo sem ele. Os números completos estão em [`resultados/validacao_*.csv`](resultados).

## 2. Da quantidade de acertos à nota

Para cada ano e área, a nota oficial de **todos** os presentes foi agrupada pelo número de acertos, com percentis 10, 25, 50, 75 e 90 ([`resultados/acertos_*.csv`](resultados)).

A mesma quantidade de acertos dá notas diferentes porque a TRI pesa *quais* questões você acertou: quem acerta as fáceis e erra as difíceis tem um padrão coerente e ganha mais do que quem acerta difíceis "no chute".

**Para o Enem 2026** os parâmetros das questões ainda não foram publicados. A nota de cada área é estimada pelas medianas de 2020 a 2025 para aquele número de acertos:

- **Natureza, Humanas e Matemática:** média simples dos seis anos.
- **Linguagens:** média com peso que cai pela metade a cada ano. A nota por acerto vem caindo (40 acertos valiam 738 em 2020 e 683 em 2025), e a média simples superestimava.
- **Topo da tabela:** quando um ano não teve gente suficiente num número de acertos, entra a variação dos outros anos, e não a média crua.

**Quanto erra.** O teste imita o caso real: cada ano, de 2022 a 2025, é previsto só com os anos **anteriores** ([`scripts/margem3.py`](scripts/margem3.py)). Erro médio absoluto, em pontos:

| | Natureza | Humanas | Linguagens | Matemática | Média das 4 | Média com redação |
|---|---|---|---|---|---|---|
| Média simples dos anos | 28,9 | 26,4 | 21,6 | 38,5 | 16,2 | 12,9 |
| **Conta atual** | 28,9 | 26,4 | **19,2** | 38,5 | **15,5** | **12,4** |
| Se já houvesse a tabela do próprio ano | 24,7 | 14,4 | 11,8 | 31,9 | 12,4 | |

A última linha é o piso de qualquer método que só conheça a quantidade de acertos.

**Margem.** A margem mostrada é a que cobriu 7 em cada 10 candidatos no teste. Ela depende dos pesos do curso: cerca de ±16 com pesos iguais, ±20 num curso de exatas com peso alto em Matemática, ±20 sem a redação. É uma média entre anos: em 2023, uma prova atípica de Humanas, a cobertura caiu para 50% (23% com peso alto em Humanas). Para quem tem média acima de 700, com pesos iguais, ela cobre menos: cerca de 58%. Com uma área só preenchida, vale a margem daquela área.

**O que foi testado e não entrou.** Separar inglês de espanhol não mudou o erro. Usar os acertos das outras áreas melhora cada área em até 3 pontos, mas piora a média das quatro ao prever anos futuros (16,1 contra 15,5). Dados: [`resultados/margem_futuro.csv`](resultados/margem_futuro.csv), [`resultados/estimativa_2026.csv`](resultados/estimativa_2026.csv).

## 3. Notas de corte do Sisu

**Fonte.** Planilhas oficiais "inscrições e notas de corte" do MEC, de 2019 a 2026 ([sisu.mec.gov.br, Relatórios](https://sisu.mec.gov.br/#/relatorio)). É a nota de corte da chamada regular, por curso e modalidade.

**Conferência.** O corte da ampla concorrência de 2022/1 nas planilhas foi comparado com o `NOTA_CORTE` dos dados abertos do Sisu: 86,5% dos 6.888 cursos idênticos, diferença média de 2,9 pontos.

**Atenção.** Alguns cursos dão bônus regional, e o corte publicado já inclui o bônus. Cortes acima de 900 costumam ser isso.

**Quanto o corte muda de um ano para o outro** (mesmo curso e modalidade):

| De → para | Mudança média | Erro absoluto médio |
|---|---|---|
| 2019 → 2020 | −6,4 | 22,0 |
| 2020 → 2021 | −12,2 | 25,7 |
| 2021 → 2022 | −12,5 | 26,0 |
| 2022 → 2023 | +7,3 | 24,5 |
| 2023 → 2024 | +13,1 | 26,5 |
| 2024 → 2025 | −7,8 | 26,4 |
| 2025 → 2026 | **+26,0** | 34,6 |

**O salto de 2026.** A partir do Sisu 2026 o MEC passou a usar a melhor nota entre as três últimas edições do Enem (portaria de outubro de 2025). Na ampla concorrência, o corte subiu +40 pontos em média nos cursos com corte abaixo de 600, +21 entre 600 e 650, +13 entre 650 e 700, +9 entre 700 e 750 e +4 entre 750 e 800.

## 4. Previsão do corte do Sisu 2027

**Previsão:** o último corte (2026), que já está no regime das três edições. Testamos também a média de 2 anos e a média de até 4 anos; nenhuma foi melhor.

**Faixa provável:** 2 vezes a mudança média anual do próprio curso (mínimo de ±5). Cursos com menos de três anos de corte usam a faixa de cursos parecidos (mesmo patamar de corte e de vagas, [`resultados/cortes_margem_faixas.csv`](resultados/cortes_margem_faixas.csv)).

**Teste com os anos anteriores** — fração dos cursos em que o corte real caiu dentro da faixa:

| Ano previsto | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| Dentro da faixa | 80% | 85% | 73% | 80% | 73% |

Em média 78%, com largura mediana de ±29 pontos. Os anos de 73% são anos de mudança geral, que desloca todos os cortes juntos (regra nova, prova mais fácil ou mais difícil). Cursos com muitas vagas e corte alto são os mais previsíveis; cursos pequenos ou de corte baixo oscilam muito.

## 5. Sua nota em cada curso

Cada curso define pesos para Linguagens, Humanas, Natureza, Matemática e Redação. A nota do Sisu é a média ponderada. Os pesos vêm dos dados abertos do Sisu (2020 a 2023, o mais recente de cada curso); cursos sem esse dado aparecem com "pesos iguais", e os pesos reais podem ser outros.

O site compara essa média com o corte de 2026:
- **acima**: passa do corte por mais do que a margem daquele curso;
- **perto**: a diferença cabe na margem (aqui não dá para cravar);
- **abaixo**: fica abaixo do corte por mais do que a margem.

## 6. Privacidade

- Os microdados do Enem são anônimos.
- O arquivo da chamada regular do Sisu 2022/1 traz dados pessoais. O `sisu.py` lê e descarta essas colunas, guardando só contagens e medianas por curso e modalidade. Nada por candidato vai para o site ou para o repositório.
- O site não envia nada a servidor. Os acertos digitados ficam no `localStorage` do navegador de quem usa.
- O contador de visitantes no topo é a única chamada externa. Na primeira visita de cada navegador, o site pede ao [Abacus](https://abacus.jasoncameron.dev), um contador público e gratuito, que some 1 a um número. Nas visitas seguintes, só lê o número. Não vai nota, acerto, cookie nem identificação; o Abacus guarda só o total. A marca de "já contei este navegador" fica no `localStorage`.
