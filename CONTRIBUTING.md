# Como contribuir

Obrigado por querer ajudar. O projeto é aberto para correções, ideias e melhorias.

## Formas de ajudar

- **Achou um erro?** Abra uma *issue* dizendo o curso, o número ou a tela, e o que esperava ver.
- **Tem uma ideia?** Abra uma *issue* antes de começar algo grande, para a gente conversar.
- **Quer mexer no código?** Faça um fork, crie um branch e abra um *pull request*.

## Onde fica cada coisa

| Pasta | Conteúdo |
|---|---|
| `docs/` | O site (HTML, CSS e JS num arquivo só, mais `painel_dados.js`). É o que o GitHub Pages publica. |
| `scripts/` | Os scripts Python que baixam os dados públicos e geram as tabelas. |
| `resultados/` | Tabelas pequenas geradas pelos scripts (acertos, validação, margens). |
| `dados/` | Dados brutos baixados. Fica fora do Git. |

## Mexendo no site

O site é estático, sem build. Rode um servidor local e abra no navegador:

```bash
python -m http.server 8000 --bind 127.0.0.1 --directory docs
```

Teste nos dois temas (claro e escuro) e no celular antes de abrir o pull request.

## Mexendo nos dados

Veja o README para baixar os dados e rodar os scripts. Se mudar o método, rode os testes de margem (`margem.py`, `cortes.py`) e conte no pull request o antes e o depois.

## Regras

- **Nada de dado pessoal.** Nunca suba os arquivos do Sisu com dados de candidatos, nem nada derivado deles por pessoa. Só agregados por curso e modalidade.
- **Seja honesto com a margem.** Toda estimativa nova precisa vir com o teste que mede o erro dela.
- **Sem promessa de resultado.** O site é uma estimativa; o texto deve deixar isso claro, com cuidado com quem está ansioso pelo resultado.
- Escreva em português claro.

Ao contribuir, você concorda que sua contribuição fica sob a licença MIT do projeto.
