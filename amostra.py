"""Espera pela primeira revisão em equipes de tamanhos diferentes.

Os projetos gigantes (centenas de pessoas revisando) não dizem muito para uma
empresa de 10 a 50 desenvolvedores. Aqui a amostra é sorteada com regras fixas
e o tamanho da equipe é medido nos próprios dados: pessoas distintas que
abriram PR no período.

Uso:
    python amostra.py selecionar 2026-06-01 2026-12-01   # grava amostra.csv
    python amostra.py coletar 2026-06-01 2026-12-01      # um CSV por repo em dados/amostra/
    python amostra.py analisar                            # resumo por faixa de equipe + gráfico

Regras da seleção:
- repositório de organização (não pessoal), não é fork nem arquivado;
- com push depois de 15/11/2026;
- entre 100 e 1500 PRs mesclados no período;
- candidatos embaralhados com semente fixa (42); para em N repositórios.
Regras da análise:
- só PRs de pessoas (robôs fora) com revisão de outra pessoa;
- o repositório entra se tiver pelo menos 40 PRs revisados;
- cada repositório pesa igual: a faixa mostra a mediana dos repositórios.
"""
from __future__ import annotations

import csv
import os
import random
import statistics
import sys
import time
from datetime import date, timedelta
from pathlib import Path

from pr_espera import API, coletar, resumo

PASTA = Path("dados/amostra")
LISTA = Path("amostra.csv")
FAIXAS_EQUIPE = [(1, 10, "até 10"), (11, 30, "11 a 30"), (31, 100, "31 a 100"), (101, 10**9, "mais de 100")]
MIN_REVISADOS = 40

BUSCA = """
query($q: String!, $cursor: String) {
  search(query: $q, type: REPOSITORY, first: 100, after: $cursor) {
    pageInfo { hasNextPage endCursor }
    nodes { ... on Repository { nameWithOwner stargazerCount isFork isArchived owner { __typename } } }
  }
}
"""
CONTA = "query($q: String!) { search(query: $q, type: ISSUE, first: 1) { issueCount } }"


def _sessao():
    import requests
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("Defina GITHUB_TOKEN (token só de leitura de repositórios públicos).")
    s = requests.Session()
    s.headers["Authorization"] = f"bearer {token}"
    return s


def _gql(s, query: str, variaveis: dict) -> dict:
    for tentativa in range(6):
        r = s.post(API, json={"query": query, "variables": variaveis})
        try:
            corpo = r.json()
        except ValueError:
            corpo = {"errors": "resposta sem JSON"}
        if r.status_code == 200 and "errors" not in corpo:
            return corpo["data"]
        time.sleep(2 ** tentativa)
    raise RuntimeError(f"falha na API: {r.status_code} {r.text[:300]}")


def selecionar(inicio: date, fim: date, n: int = 80) -> list[dict]:
    s = _sessao()
    candidatos = {}
    # Três faixas de estrelas para não ficar só com os mais famosos.
    for estrelas in ["100..500", "501..2000", "2001..10000"]:
        q = f"stars:{estrelas} pushed:>2026-11-15 fork:false archived:false sort:updated-desc"
        cursor = None
        for _ in range(10):  # a busca devolve até 1000 itens
            d = _gql(s, BUSCA, {"q": q, "cursor": cursor})["search"]
            for r in d["nodes"]:
                if r and r["owner"]["__typename"] == "Organization" and not r["isFork"] and not r["isArchived"]:
                    candidatos[r["nameWithOwner"]] = r["stargazerCount"]
            if not d["pageInfo"]["hasNextPage"]:
                break
            cursor = d["pageInfo"]["endCursor"]
    nomes = sorted(candidatos)
    random.Random(42).shuffle(nomes)
    print(f"{len(nomes)} candidatos de organizações")

    escolhidos = []
    for repo in nomes:
        q = f"repo:{repo} is:pr is:merged created:{inicio}..{fim - timedelta(days=1)}"
        mesclados = _gql(s, CONTA, {"q": q})["search"]["issueCount"]
        if 100 <= mesclados <= 1500:
            escolhidos.append({"repo": repo, "estrelas": candidatos[repo], "mesclados": mesclados})
            print(f"  {len(escolhidos):3d} {repo} ({mesclados} PRs)")
            if len(escolhidos) >= n:
                break
    with open(LISTA, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["repo", "estrelas", "mesclados"])
        w.writeheader()
        w.writerows(escolhidos)
    return escolhidos


def coletar_amostra(inicio: date, fim: date) -> None:
    with open(LISTA, encoding="utf-8") as f:
        repos = [r["repo"] for r in csv.DictReader(f)]
    for i, repo in enumerate(repos, 1):
        saida = PASTA / (repo.replace("/", "_") + ".csv")
        if saida.exists():
            continue
        try:
            # Até 1500 PRs em 6 meses cabem em janelas de 31 dias.
            n = coletar(repo, inicio, fim, saida, janela_dias=31)
            print(f"{i:3d}/{len(repos)} {repo}: {n} PRs")
        except Exception as e:  # um repositório com problema não para a coleta
            print(f"{i:3d}/{len(repos)} {repo}: erro {e}")


def faixa_equipe(pessoas: int) -> str:
    for lo, hi, nome in FAIXAS_EQUIPE:
        if lo <= pessoas <= hi:
            return nome
    raise ValueError(pessoas)


def por_repo(caminho: Path) -> dict | None:
    with open(caminho, newline="", encoding="utf-8") as f:
        linhas = list(csv.DictReader(f))
    pessoas = len({r["autor"] for r in linhas if r["autor"]})
    horas = [float(r["horas"]) for r in linhas if r["horas"]]
    if len(horas) < MIN_REVISADOS or pessoas == 0:
        return None
    return {"repo": caminho.stem, "pessoas": pessoas, "prs": len(linhas),
            "revisados": len(horas) / len(linhas), **resumo(horas)}


def analisar_amostra(grafico: Path | None = Path("espera_por_equipe.png")) -> dict:
    repos = [r for c in sorted(PASTA.glob("*.csv")) if (r := por_repo(c))]
    faixas = {}
    for _, _, nome in FAIXAS_EQUIPE:
        rs = [r for r in repos if faixa_equipe(r["pessoas"]) == nome]
        if not rs:
            continue
        med = lambda k: statistics.median(r[k] for r in rs)
        faixas[nome] = {"repos": len(rs), "prs": sum(r["n"] for r in rs),
                        "media": med("media"), "p50": med("p50"), "p80": med("p80"),
                        "p90": med("p90"), "acima_media": med("acima_media"),
                        "revisados": med("revisados")}
    print(f"{len(repos)} repositórios com pelo menos {MIN_REVISADOS} PRs revisados\n")
    print(f"{'equipe':>12} {'repos':>5} {'PRs':>6} {'média':>7} {'P50':>6} {'P80':>6} {'P90':>6}  acima da média  com revisão")
    for nome, f in faixas.items():
        print(f"{nome:>12} {f['repos']:5d} {f['prs']:6d} {f['media']:6.1f}h {f['p50']:5.1f}h {f['p80']:5.1f}h"
              f" {f['p90']:5.1f}h  {f['acima_media']:13.0%}  {f['revisados']:10.0%}")
    if grafico and faixas:
        _grafico(faixas, grafico)
        _grafico(faixas, grafico.with_name(grafico.stem + "_en" + grafico.suffix), "en")
    return faixas


# Paleta e fontes do site edson.eti.br (app/globals.css). Cada medida tem a cor
# que usa no cartão da home: P50 royal (o caso típico), média tinta, P80 violeta.
CORES = {"papel": "#f8f9fb", "tinta": "#1b1830", "corpo": "#2c2944", "cinza": "#5b5670",
         "borda": "#e6e6ef", "p50": "#2743c7", "media": "#1b1830", "p80": "#7c5cff"}
FONTES = {"titulo": ["Fraunces", "Georgia", "DejaVu Serif"],
          "texto": ["Inter", "Segoe UI", "DejaVu Sans"],
          "mono": ["JetBrains Mono", "Consolas", "DejaVu Sans Mono"]}
TEXTOS = {
    "pt": {"medidas": ("P50", "média", "P80"), "pessoas": "pessoas", "repos": "repos",
           "eixo": "horas até a primeira revisão",
           "titulo": "Espera pela primeira revisão, por tamanho da equipe",
           "nota": "mediana dos repositórios em cada faixa",
           "faixas": {}},
    "en": {"medidas": ("P50", "average", "P80"), "pessoas": "people", "repos": "repos",
           "eixo": "hours to first review",
           "titulo": "Wait for the first review, by team size",
           "nota": "median of the repositories in each band",
           "faixas": {"até 10": "up to 10", "11 a 30": "11 to 30", "31 a 100": "31 to 100",
                      "mais de 100": "over 100"}},
}


def _grafico(faixas: dict, caminho: Path, idioma: str = "pt") -> None:
    import logging
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)

    t = TEXTOS[idioma]
    c = CORES
    plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": FONTES["texto"],
                         "font.serif": FONTES["titulo"], "font.monospace": FONTES["mono"],
                         "text.color": c["corpo"], "axes.labelcolor": c["cinza"],
                         "xtick.color": c["corpo"], "ytick.color": c["cinza"]})
    nomes = list(faixas)
    medidas = list(zip(("p50", "media", "p80"), t["medidas"]))
    fig, ax = plt.subplots(figsize=(8, 4.8), dpi=150, facecolor=c["papel"])
    ax.set_facecolor(c["papel"])
    largura = 0.8 / len(medidas)
    for i, (chave, rotulo) in enumerate(medidas):
        xs = [j + i * largura for j in range(len(nomes))]
        barras = ax.bar(xs, [faixas[n][chave] for n in nomes], largura * 0.92,
                        label=rotulo, color=c[chave], zorder=3)
        ax.bar_label(barras, fmt="%.0f h", fontsize=8, family="monospace",
                     color=c["tinta"], padding=3)
    ax.set_xticks([j + largura for j in range(len(nomes))],
                  [f"{t['faixas'].get(n, n)} {t['pessoas']}\n({faixas[n]['repos']} {t['repos']})"
                   for n in nomes], fontsize=9)
    ax.tick_params(axis="x", length=0)
    ax.tick_params(axis="y", labelsize=8)
    for r in ax.get_yticklabels():
        r.set_family("monospace")
    ax.set_ylabel(t["eixo"], fontsize=9)
    ax.grid(axis="y", color=c["borda"], linewidth=0.8, zorder=0)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(c["borda"])
    fig.text(0.02, 0.955, t["titulo"], family="serif", fontsize=14, weight=600, color=c["tinta"])
    fig.text(0.02, 0.905, t["nota"], fontsize=9, color=c["cinza"])
    ax.legend(frameon=False, loc="upper left", ncols=3, fontsize=9, bbox_to_anchor=(0, 1.04))
    fig.tight_layout(rect=(0, 0, 1, 0.88))
    fig.savefig(caminho, facecolor=c["papel"])


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "selecionar" and len(sys.argv) >= 4:
        selecionar(date.fromisoformat(sys.argv[2]), date.fromisoformat(sys.argv[3]))
    elif cmd == "coletar" and len(sys.argv) >= 4:
        coletar_amostra(date.fromisoformat(sys.argv[2]), date.fromisoformat(sys.argv[3]))
    elif cmd == "analisar":
        analisar_amostra()
    else:
        print(__doc__)
