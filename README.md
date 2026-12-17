# pr-espera

Quanto tempo um pull request espera pela primeira revisão? Média, P50, P80 e P90
em repositórios públicos do GitHub, no geral e por tamanho do PR.

A média engana em distribuições de cauda longa: a maioria dos PRs é revisada
antes dela, e uma parte espera muito mais. Quem planeja pela média erra o prazo
com frequência; o P80 é uma promessa mais honesta.

## Uso

    pip install -r requirements.txt
    set GITHUB_TOKEN=...        # token só de leitura (repositórios públicos)
    python pr_espera.py coletar facebook/react 2026-06-01 2026-12-01
    python pr_espera.py analisar dados/facebook_react.csv

Regras: só PRs mesclados; bots ficam de fora; a primeira revisão é a primeira de
outra pessoa que não o autor; PRs sem revisão não entram no cálculo.

Autor: Edson Pereira Santos · edson.eti.br

Licença: MIT.
