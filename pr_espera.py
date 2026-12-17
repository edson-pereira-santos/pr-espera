"""Quanto tempo um PR espera pela primeira revisão?

Coleta PRs mesclados de repositórios públicos do GitHub (API GraphQL) e compara
média, P50, P80 e P90 do tempo até a primeira revisão, no geral e por tamanho.

Uso:
    set GITHUB_TOKEN=...   (token só de leitura de repositórios públicos)
    python pr_espera.py coletar facebook/react 2026-06-01 2026-12-01
    python pr_espera.py analisar dados/facebook_react.csv [outros.csv ...]
"""
from __future__ import annotations

import csv
import math
import os
import statistics
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path

API = "https://api.github.com/graphql"

QUERY = """
query($q: String!, $cursor: String) {
  search(query: $q, type: ISSUE, first: 100, after: $cursor) {
    pageInfo { hasNextPage endCursor }
    nodes {
      ... on PullRequest {
        number createdAt mergedAt additions deletions
        author { login __typename }
        reviews(first: 10) { nodes { submittedAt author { login __typename } } }
      }
    }
  }
}
"""

# Faixas de tamanho (linhas alteradas = adições + remoções).
FAIXAS = [(0, 10, "até 10"), (11, 100, "11 a 100"), (101, 500, "101 a 500"),
          (501, math.inf, "mais de 500")]


# ---------------------------------------------------------------- análise ---

def percentil(valores: list[float], p: float) -> float:
    """Percentil com interpolação linear (mesmo método do numpy padrão)."""
    if not valores:
        raise ValueError("lista vazia")
    xs = sorted(valores)
    k = (len(xs) - 1) * p / 100
    baixo, alto = math.floor(k), math.ceil(k)
    return xs[baixo] + (xs[alto] - xs[baixo]) * (k - baixo)


def resumo(horas: list[float]) -> dict:
    media = statistics.fmean(horas)
    return {
        "n": len(horas),
        "media": media,
        "p50": percentil(horas, 50),
        "p80": percentil(horas, 80),
        "p90": percentil(horas, 90),
        # Fração que espera mais que a média: quem promete a média erra isso.
        "acima_media": sum(h > media for h in horas) / len(horas),
    }


def faixa(linhas: int) -> str:
    for lo, hi, nome in FAIXAS:
        if lo <= linhas <= hi:
            return nome
    raise ValueError(linhas)


def e_bot(conta: dict | None) -> bool:
    """Conta automática: tipo Bot na API ou login com [bot] (ex.: o revisor do Copilot)."""
    conta = conta or {}
    return conta.get("__typename") == "Bot" or conta.get("login", "").endswith("[bot]")


def primeira_revisao_horas(criado: str, autor: str, revisoes: list[dict]) -> float | None:
    """Horas entre a abertura e a primeira revisão de outra pessoa (robôs não contam)."""
    datas = [r["submittedAt"] for r in revisoes
             if r.get("submittedAt") and not e_bot(r.get("author"))
             and (r.get("author") or {}).get("login") != autor]
    if not datas:
        return None
    t0 = datetime.fromisoformat(criado.replace("Z", "+00:00"))
    t1 = min(datetime.fromisoformat(d.replace("Z", "+00:00")) for d in datas)
    return max((t1 - t0).total_seconds() / 3600, 0.0)


def ler_csv(caminho: Path) -> list[dict]:
    with open(caminho, newline="", encoding="utf-8") as f:
        return [{"horas": float(r["horas"]), "linhas": int(r["linhas"])}
                for r in csv.DictReader(f) if r["horas"]]


# ---------------------------------------------------------------- coleta ---

def _post(sessao, q: str, cursor: str | None) -> dict:
    for tentativa in range(6):
        r = sessao.post(API, json={"query": QUERY, "variables": {"q": q, "cursor": cursor}})
        try:
            corpo = r.json()
        except ValueError:  # 502/504 da API vêm em HTML; tenta de novo
            corpo = {"errors": "resposta sem JSON"}
        if r.status_code == 200 and "errors" not in corpo:
            return corpo["data"]["search"]
        time.sleep(2 ** tentativa)
    raise RuntimeError(f"falha na API: {r.status_code} {r.text[:300]}")


def coletar(repo: str, inicio: date, fim: date, saida: Path, janela_dias: int = 7) -> int:
    import requests
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("Defina GITHUB_TOKEN (token só de leitura de repositórios públicos).")
    sessao = requests.Session()
    sessao.headers["Authorization"] = f"bearer {token}"
    linhas = []
    d = inicio
    # A busca do GitHub devolve no máximo 1000 itens: vai em janelas (7 dias por padrão).
    while d < fim:
        ate = min(d + timedelta(days=janela_dias), fim)
        q = f"repo:{repo} is:pr is:merged created:{d}..{ate - timedelta(days=1)}"
        cursor = None
        while True:
            pagina = _post(sessao, q, cursor)
            for pr in pagina["nodes"]:
                autor = (pr.get("author") or {}).get("login", "")
                if e_bot(pr.get("author")):
                    continue
                h = primeira_revisao_horas(pr["createdAt"], autor, pr["reviews"]["nodes"])
                linhas.append({"numero": pr["number"], "criado": pr["createdAt"], "autor": autor,
                               "linhas": pr["additions"] + pr["deletions"],
                               "horas": "" if h is None else round(h, 3)})
            if not pagina["pageInfo"]["hasNextPage"]:
                break
            cursor = pagina["pageInfo"]["endCursor"]
        d = ate
    saida.parent.mkdir(parents=True, exist_ok=True)
    with open(saida, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["numero", "criado", "autor", "linhas", "horas"])
        w.writeheader()
        w.writerows(linhas)
    return len(linhas)


# ---------------------------------------------------------------- relatório ---

def analisar(caminhos: list[Path], grafico: Path | None = Path("espera_pr.png")) -> dict:
    resultado = {}
    for c in caminhos:
        dados = ler_csv(c)
        horas = [d["horas"] for d in dados]
        por_faixa = {}
        for _, _, nome in FAIXAS:
            hs = [d["horas"] for d in dados if faixa(d["linhas"]) == nome]
            if len(hs) >= 20:  # abaixo disso o P80 não diz muito
                por_faixa[nome] = resumo(hs)
        resultado[c.stem] = {"geral": resumo(horas), "faixas": por_faixa}

    for nome, r in resultado.items():
        g = r["geral"]
        print(f"\n{nome}: {g['n']} PRs revisados")
        print(f"  média {g['media']:.1f} h | P50 {g['p50']:.1f} h | P80 {g['p80']:.1f} h"
              f" | P90 {g['p90']:.1f} h | {g['acima_media']:.0%} esperam mais que a média")
        for fx, s in r["faixas"].items():
            print(f"  {fx:>12} linhas: n={s['n']:4d}  P50 {s['p50']:6.1f} h  P80 {s['p80']:6.1f} h")

    if grafico:
        _grafico(resultado, grafico)
    return resultado


def _grafico(resultado: dict, caminho: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    nomes = list(resultado)
    medidas = [("media", "média"), ("p50", "P50"), ("p80", "P80")]
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
    largura = 0.8 / len(medidas)
    for i, (chave, rotulo) in enumerate(medidas):
        vals = [resultado[n]["geral"][chave] for n in nomes]
        xs = [j + i * largura for j in range(len(nomes))]
        barras = ax.bar(xs, vals, largura, label=rotulo)
        ax.bar_label(barras, fmt="%.0f h", fontsize=8)
    ax.set_xticks([j + largura for j in range(len(nomes))],
                  [n.replace("_", "/", 1) for n in nomes])
    ax.set_ylabel("horas até a primeira revisão")
    ax.set_title("Tempo até a primeira revisão de um PR")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(caminho)


if __name__ == "__main__":
    if len(sys.argv) >= 5 and sys.argv[1] == "coletar":
        repo = sys.argv[2]
        saida = Path("dados") / (repo.replace("/", "_") + ".csv")
        n = coletar(repo, date.fromisoformat(sys.argv[3]), date.fromisoformat(sys.argv[4]), saida)
        print(f"{n} PRs salvos em {saida}")
    elif len(sys.argv) >= 3 and sys.argv[1] == "analisar":
        analisar([Path(p) for p in sys.argv[2:]])
    else:
        print(__doc__)
