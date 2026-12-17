import csv
import random

import pytest

from pr_espera import analisar, faixa, percentil, primeira_revisao_horas, resumo


def test_percentil_bate_com_interpolacao_linear():
    xs = [1, 2, 3, 4, 5]
    assert percentil(xs, 50) == 3
    assert percentil(xs, 80) == pytest.approx(4.2)
    assert percentil([7], 90) == 7


def test_media_engana_em_cauda_longa():
    # Muitos PRs rápidos e poucos muito lentos: a maioria fica abaixo da média,
    # mas o P80 passa dela.
    horas = [1] * 70 + [5] * 10 + [100] * 20
    r = resumo(horas)
    assert r["p50"] == 1
    assert r["media"] == pytest.approx(21.2)
    assert r["acima_media"] == pytest.approx(0.20)


def test_faixas_de_tamanho():
    assert faixa(0) == "até 10"
    assert faixa(100) == "11 a 100"
    assert faixa(501) == "mais de 500"


def test_primeira_revisao_ignora_o_proprio_autor():
    revs = [
        {"submittedAt": "2026-01-01T01:00:00Z", "author": {"login": "ana"}},
        {"submittedAt": "2026-01-01T05:00:00Z", "author": {"login": "bia"}},
        {"submittedAt": "2026-01-01T03:00:00Z", "author": {"login": "caio"}},
    ]
    assert primeira_revisao_horas("2026-01-01T00:00:00Z", "ana", revs) == 3
    assert primeira_revisao_horas("2026-01-01T00:00:00Z", "ana", revs[:1]) is None
    assert primeira_revisao_horas("2026-01-01T00:00:00Z", "ana", []) is None


def test_revisao_de_robo_nao_conta():
    revs = [
        {"submittedAt": "2026-01-01T00:05:00Z", "author": {"login": "copilot-pull-request-reviewer", "__typename": "Bot"}},
        {"submittedAt": "2026-01-01T04:00:00Z", "author": {"login": "bia", "__typename": "User"}},
    ]
    assert primeira_revisao_horas("2026-01-01T00:00:00Z", "ana", revs) == 4
    assert primeira_revisao_horas("2026-01-01T00:00:00Z", "ana", revs[:1]) is None


def test_analisar_csv_sintetico(tmp_path):
    rnd = random.Random(42)
    caminho = tmp_path / "exemplo_repo.csv"
    with open(caminho, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["numero", "criado", "linhas", "horas"])
        w.writeheader()
        for i in range(500):
            w.writerow({"numero": i, "criado": "", "linhas": rnd.randint(1, 900),
                        "horas": round(rnd.lognormvariate(1.5, 1.2), 3)})
        w.writerow({"numero": 999, "criado": "", "linhas": 5, "horas": ""})  # sem revisão
    r = analisar([caminho], grafico=tmp_path / "g.png")["exemplo_repo"]
    assert r["geral"]["n"] == 500
    assert r["geral"]["p50"] < r["geral"]["media"] < r["geral"]["p80"]
    assert (tmp_path / "g.png").exists()
