# pr-espera

Quanto tempo um pull request espera pela primeira revisão? Média, P50, P80 e P90
em repositórios públicos do GitHub, no geral e por tamanho do PR.

A média engana em distribuições de cauda longa: a maioria dos PRs é revisada
antes dela, e uma parte espera muito mais. Quem planeja pela média erra o prazo
com frequência; o P80 é uma promessa mais honesta.

## Uso

    pip install -r requirements.txt
    set GITHUB_TOKEN=...        # token só de leitura (repositórios públicos)
    python pr_espera.py coletar react/react 2026-06-01 2026-12-01
    python pr_espera.py analisar dados/react_react.csv

## Amostra por tamanho de equipe

Os números do artigo vêm de 80 repositórios de organização sorteados com regras
fixas (semente 42). Para refazer:

    python amostra.py selecionar 2026-06-01 2026-12-01   # escolhe os repositórios
    python amostra.py coletar 2026-06-01 2026-12-01      # baixa os PRs (demora)
    python amostra.py analisar                           # tabela e gráficos PT/EN

Resultado (jun a nov de 2026, 52 repositórios com pelo menos 40 PRs revisados,
mediana dos repositórios em cada faixa):

| Equipe | Repos | PRs | P50 | Média | P80 | P90 |
|---|---|---|---|---|---|---|
| até 10 pessoas | 7 | 818 | 8 h | 38 h | 39 h | 78 h |
| 11 a 30 | 30 | 8.826 | 10 h | 55 h | 57 h | 134 h |
| 31 a 100 | 13 | 3.763 | 15 h | 94 h | 86 h | 181 h |
| mais de 100 | 2 | 1.595 | 9 h | 116 h | 116 h | 390 h |

Os dados por PR não ficam no repositório (têm o login de cada autor); os
comandos acima geram tudo de novo.

Regras: só PRs mesclados; bots ficam de fora; a primeira revisão é a primeira de
outra pessoa que não o autor; PRs sem revisão não entram no cálculo.

Autor: Edson Pereira Santos · edson.eti.br

Licença: MIT.
