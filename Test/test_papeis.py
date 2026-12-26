#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""Testes do núcleo (graph_core.py), sem Qt: papéis das colunas, planos, limites, agregações e rótulos.

Rodar (de qualquer pasta):   GraphGenerator/bin/python Test/test_papeis.py

A tabela EXPECTED abaixo é a ESPECIFICAÇÃO do comportamento: para cada seleção (X | Y) diz o que cada família de
gráficos deve fazer. Ela é independente do código de resolve_roles(): se uma regra mudar, mude a tabela de propósito.
Sai com código 1 se algum teste falhar."""
import os
import sys

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import graph_core as g

FAILS = []


def check(name, cond, extra=""):
    print(("OK   " if cond else "FAIL ") + name + (f"   {extra}" if extra and not cond else ""))
    if not cond:
        FAILS.append(name)


# ---------------------------------------------------------------- dados -------------------------------------------------
rng = np.random.default_rng(11)
N = 60
DF = pd.DataFrame({
    "cat3": rng.choice(["A", "B", "C"], N), "cat2": rng.choice(["u", "v"], N), "id": [f"id{i}" for i in range(N)],
    "flag": rng.random(N) > .5, "n1": np.round(rng.normal(5, 2, N), 2), "n2": np.round(rng.normal(0, 1, N), 2),
    "n3": np.round(rng.uniform(0, 10, N), 2), "epoch": np.tile(np.arange(1, 7), N // 6)})
DF["n_null"] = DF["n2"].where(rng.random(N) > .25)


def is_num(c):
    return g.column_is_numeric(DF[c])


def tr(key, **kw):
    return key + (str(sorted(kw.items())) if kw else "")


def run(chart, x, y, z=(), dim3=False, options=None, style=None, df=None):
    """('ERR'|'LIM'|'OK', chave-ou-kind, figura|None, plano|None)"""
    df = DF if df is None else df
    try:
        plan = g.resolve_roles(chart, x, y, z, lambda c: g.column_is_numeric(df[c]), dim3=dim3)
    except g.PlanError as e:
        return "ERR", e.key, None, None
    try:
        st = dict(dpi=80, show_legend=True)
        st.update(style or {})
        fig = g.execute_plan(plan, df, {"legend_loc": "Upper right", **(options or {})}, st, tr=tr)
        return "OK", plan.kind, fig, plan
    except g.PlanError as e:
        return "LIM", e.key, None, plan


FAMILY = {c: v["family"] for c, v in g.CHART_ROLES.items()}
# ------------------------------------------------------------- especificação ----------------------------------------
# seleção -> família -> resultado esperado ("OK:<kind>" | "ERR:<chave>" | "LIM:<chave>")
X, ERR, OK = "x", "ERR:", "OK:"
EXPECTED = {
    # nome:                    (X,                        Y,                      eixo,                          valores,                       fluxo)
    "cat | -":                 (["cat3"], [],            "OK:count",                    "ERR:rl_err_need_numeric",     "ERR:rl_err_flow_two_x"),
    "cat,cat | -":             (["cat3", "cat2"], [],    "OK:count",                    "ERR:rl_err_need_numeric",     "OK:flow"),
    "bool | -":                (["flag"], [],            "OK:count",                    "ERR:rl_err_need_numeric",     "ERR:rl_err_flow_two_x"),
    "id | -":                  (["id"], [],              "OK:count",                    "ERR:rl_err_need_numeric",     "ERR:rl_err_flow_two_x"),
    "num | -":                 (["n1"], [],              "ERR:rl_err_count_numeric_x",  "OK:values",                   "ERR:rl_err_flow_two_x"),
    "num,num | -":             (["n1", "n2"], [],        "ERR:rl_err_one_numeric_x",    "OK:values",                   "OK:flow"),
    "cat,num | -":             (["cat3", "n1"], [],      "ERR:rl_err_count_numeric_x",  "OK:values",                   "OK:flow"),
    "- | num":                 ([], ["n1"],              "ERR:rl_err_need_x",           "OK:values",                   "ERR:rl_err_flow_two_x"),
    "- | -":                   ([], [],                  "ERR:rl_err_nothing",          "ERR:rl_err_nothing",          "ERR:rl_err_nothing"),
    "- | num,num":             ([], ["n1", "n2"],        "ERR:rl_err_need_x",           "OK:values",                   "ERR:rl_err_flow_two_x"),
    "cat | num":               (["cat3"], ["n1"],        "OK:axis_category",            "OK:values",                   "ERR:rl_err_flow_two_x"),
    "cat | num,num":           (["cat3"], ["n1", "n2"],  "OK:axis_category",            "OK:values",                   "ERR:rl_err_flow_two_x"),
    "id | num":                (["id"], ["n1"],          "OK:axis_category",            "OK:values",                   "ERR:rl_err_flow_two_x"),
    "cat,cat | num":           (["cat3", "cat2"], ["n1"], "OK:axis_category",           "OK:values",                   "OK:flow"),
    "num | num":               (["n1"], ["n2"],          "OK:axis_xy",                  "OK:values",                   "ERR:rl_err_flow_two_x"),
    "epoch | num":             (["epoch"], ["n1"],       "OK:axis_xy",                  "OK:values",                   "ERR:rl_err_flow_two_x"),
    "num | num,num":           (["n1"], ["n2", "n3"],    "OK:axis_xy",                  "OK:values",                   "ERR:rl_err_flow_two_x"),
    "num,num | num":           (["n1", "n2"], ["n3"],    "ERR:rl_err_one_numeric_x",    "OK:values",                   "OK:flow"),
    "num,cat | num":           (["n1", "cat3"], ["n2"],  "OK:axis_grouped",             "OK:values",                   "OK:flow"),
    "num,cat,cat | num":       (["n1", "cat3", "cat2"], ["n2"], "OK:axis_grouped",      "OK:values",                   "OK:flow"),
    "num,cat | num,num":       (["n1", "cat3"], ["n2", "n3"], "OK:axis_grouped",        "OK:values",                   "ERR:rl_err_flow_one_y"),
    "epoch,cat | num":         (["epoch", "cat3"], ["n1"], "OK:axis_grouped",           "OK:values",                   "OK:flow"),
    "num,id | num":            (["n1", "id"], ["n2"],    "LIM:plot_msg_too_many_marks", "OK:values",                   "OK:flow"),
    "cat | num(nulos)":        (["cat3"], ["n_null"],    "OK:axis_category",            "OK:values",                   "ERR:rl_err_flow_two_x"),
}
# exceções por (gráfico, seleção): limites de legibilidade
EXCEPTIONS = {
    ("Bar", "num,cat | num"): "LIM:plot_msg_too_many_marks",
    ("Bar", "num,cat,cat | num"): "LIM:plot_msg_too_many_marks",
    ("Bar", "num,cat | num,num"): "LIM:plot_msg_too_many_marks",
    ("Box Plot", "id | num"): "LIM:rl_err_too_many_groups", ("Violin", "id | num"): "LIM:rl_err_too_many_groups",
    ("Box Plot", "num,id | num"): "LIM:rl_err_too_many_groups", ("Violin", "num,id | num"): "LIM:rl_err_too_many_groups",
    ("Histogram", "id | num"): "LIM:plot_msg_too_many_marks", ("Density(KDE)", "id | num"): "LIM:plot_msg_too_many_marks",
    ("Histogram", "num,id | num"): "LIM:plot_msg_too_many_marks", ("Density(KDE)", "num,id | num"): "LIM:plot_msg_too_many_marks",
}

print("== Tabela de papéis: 12 gráficos x seleções")
for chart, fam in FAMILY.items():
    for scen, (x, y, e_axis, e_values, e_flow) in EXPECTED.items():
        want = EXCEPTIONS.get((chart, scen), {"axis": e_axis, "values": e_values, "flow": e_flow}[fam])
        res, key, fig, _plan = run(chart, x, y)
        got = f"{res}:{key}"
        check(f"{chart:<18} {scen:<20} -> {want}", got == want, f"obtido {got}")
        if fig is not None:
            plt.close(fig)
plt.close("all")

print("\n== Avisos (papéis ignorados)")
for chart in ("Box Plot", "Violin", "Histogram", "Density(KDE)", "Heatmap"):
    _, _, fig, plan = run(chart, ["n1"], ["n2"])
    check(f"{chart}: X numérico com Y preenchido avisa", plan is not None and [k for k, _ in plan.notices] == ["rl_note_numx_ignored"], plan.notices if plan else "")
    plt.close("all")
    _, _, fig, plan = run(chart, ["n1"], [])
    check(f"{chart}: X numérico com Y vazio vira os valores (sem aviso)", plan is not None and plan.notices == [] and plan.values == ["n1"])
    plt.close("all")
_, _, fig, plan = run("Heatmap", ["cat3"], ["n1"])
check("Heatmap: coluna categórica em X avisa que será ignorada", [k for k, _ in plan.notices] == ["rl_note_catx_ignored"])
for chart in ("Bar", "Line", "Scatter", "Area (Stacked)", "Area (Overlapped)", "Sankey", "Sankey Chord"):
    _, _, fig, plan = run(chart, ["cat3", "cat2"], ["n1"] if chart in ("Bar", "Line", "Scatter") else [])
    check(f"{chart}: seleção válida não gera avisos", plan is not None and plan.notices == [])
    plt.close("all")

print("\n== Papéis na prática: eixo, cores, agregação e legenda")
def legend(fig):
    lg = fig.axes[0].get_legend()
    return [t.get_text() for t in lg.get_texts()] if lg else []

def xticks(fig):
    return [t.get_text() for t in fig.axes[0].get_xticklabels()]

res, kind, fig, _ = run("Bar", ["cat3"], ["n1"])
check("Bar cat|num: uma barra por categoria, legenda = categorias", len(fig.axes[0].patches) == 3 and sorted(legend(fig)) == ["A", "B", "C"], (len(fig.axes[0].patches), legend(fig)))
check("Bar cat|num: eixo Y 'Média de n1' e eixo X = coluna", fig.axes[0].get_ylabel().startswith("plot_ylabel_stat_mean") and fig.axes[0].get_xlabel() == "cat3", fig.axes[0].get_ylabel())
res, kind, fig, _ = run("Line", ["cat3"], ["n1"])
check("Line cat|num: agrega por categoria (3 pontos), não uma por linha", len(fig.axes[0].lines[0].get_xdata()) == 3, len(fig.axes[0].lines[0].get_xdata()))
check("Line cat|num: usa a Statistic (Median muda o valor)",
      not np.allclose(fig.axes[0].lines[0].get_ydata(), run("Line", ["cat3"], ["n1"], options={"bar_stat": "Median"})[2].axes[0].lines[0].get_ydata()))
res, kind, fig, _ = run("Area (Stacked)", ["cat3"], ["n1", "n2"])
check("Area (Stacked) cat|num,num: 2 camadas", len(fig.axes[0].collections) == 2, len(fig.axes[0].collections))
res, kind, fig, _ = run("Scatter", ["cat3"], ["n1"])
check("Scatter cat|num: todos os pontos (60), cores por categoria", sum(len(c.get_offsets()) for c in fig.axes[0].collections) == N)
res, kind, fig, _ = run("Bar", ["n1"], ["n2"])
check("Bar num|num: uma barra por valor DISTINTO de X (agregado)", len(fig.axes[0].patches) == DF["n1"].nunique(), (len(fig.axes[0].patches), DF["n1"].nunique()))
res, kind, fig, _ = run("Bar", ["epoch"], ["n1"])
check("Bar epoch|num: 6 barras (média por época)", len(fig.axes[0].patches) == 6)
means = DF.groupby("epoch")["n1"].mean().to_numpy()
check("   alturas = média de n1 por época", np.allclose(sorted(p.get_height() for p in fig.axes[0].patches), sorted(means)))
res, kind, fig, _ = run("Bar", ["epoch"], ["n1"], style=dict(color_mode=g.COLOR_MODE_SINGLE, single_color="#ff0000"))
check("Bar epoch|num com Single color: barras na cor escolhida", all(matplotlib.colors.to_hex(p.get_facecolor()) == "#ff0000" for p in fig.axes[0].patches))
res, kind, fig, _ = run("Line", ["n1", "cat3"], ["n2"])
check("Line num,cat|num: uma linha por categoria, eixo X na escala de n1", sorted(legend(fig)) == ["A", "B", "C"] and fig.axes[0].get_xlabel() == "n1")
res, kind, fig, _ = run("Bar", ["epoch", "cat3"], ["n1"])
check("Bar epoch,cat|num: barras agrupadas (6 x 3 = 18) e legenda = categorias", len(fig.axes[0].patches) == 18 and sorted(legend(fig)) == ["A", "B", "C"])
res, kind, fig, _ = run("Bar", ["cat3", "cat2"], ["n1"])
check("Bar cat,cat|num: eixo = 1ª categórica, cores = 2ª (3 x 2 = 6 barras)", len(fig.axes[0].patches) == 6 and sorted(legend(fig)) == ["u", "v"] and sorted(xticks(fig)) == ["A", "B", "C"], (len(fig.axes[0].patches), legend(fig), xticks(fig)))
res, kind, fig, _ = run("Line", ["cat3", "cat2"], ["n1"])
check("Line cat,cat|num: uma linha por cor, pontos agregados por categoria (3 x 2)", len(fig.axes[0].lines) >= 2 and all(len(l.get_xdata()) <= 3 for l in fig.axes[0].lines[:2]) and sorted(xticks(fig)) == ["A", "B", "C"])
res, kind, fig, _ = run("Scatter", ["cat3", "cat2"], ["n1"])
check("Scatter cat,cat|num: pontos por cor sobre as categorias do eixo", sorted(legend(fig)) == ["u", "v"] and sum(len(c.get_offsets()) for c in fig.axes[0].collections) == N)
res, kind, fig, _ = run("Bar", ["cat3", "cat2"], ["n1"], options={"bar_stat": "Single Value"})
check("Bar cat,cat|num com Single Value e repetições: mensagem pedindo outra estatística", res == "LIM" and kind == "plot_msg_single_value_repeated", (res, kind))
uniq = pd.DataFrame({"name": ["a", "b", "c"], "v": [1.0, 2.0, 3.0]})
for chart in ("Bar", "Line", "Area (Overlapped)"):
    res, kind, fig, _ = run(chart, ["name"], ["v"], options={"bar_stat": "Single Value"}, df=uniq)
    check(f"{chart} Single Value com categorias únicas funciona", res == "OK", (res, kind))
    plt.close("all")
res, kind, fig, _ = run("Bar", ["name"], ["v"], options={"bar_stat": "Single Value"}, style=dict(label_mark=True), df=uniq)
check("Bar Single Value + label mark: rótulos só com o valor (sem ±)", all("±" not in t.get_text() for t in fig.axes[0].texts) and len(fig.axes[0].texts) == 3)
res, kind, fig, _ = run("Bar", ["cat3"], ["n1"], style=dict(label_mark=True))
check("Bar Mean + label mark: rótulos 'valor ± DP'", all("±" in t.get_text() for t in fig.axes[0].texts) and len(fig.axes[0].texts) == 3)
plt.close("all")

print("\n== Statistic do Bar: Single Value, Mean ± SD, Median ± IQR, Mode")
from matplotlib.container import ErrorbarContainer


def err_segments(fig):
    """Segmentos [(x, y0, y1)] das barras de erro desenhadas (uma por barra com dispersão)."""
    out = []
    for c in fig.axes[0].containers:
        if isinstance(c, ErrorbarContainer):
            for lc in c.lines[2]:
                for seg in lc.get_segments():
                    out.append((float(seg[0][0]), float(seg[0][1]), float(seg[1][1])))
    return sorted(out)


check("catálogo: Statistic = Single Value, Mean ± SD, Median ± IQR, Mode",
      g.BAR_STATS == ["Single Value", "Mean ± SD", "Median ± IQR", "Mode"] and
      [sp[3] for sp in g.all_option_specs() if sp[0] == "bar_stat"] == [g.BAR_STATS])
check("nomes antigos (Mean, Median, Single value) continuam entendidos",
      [g.normalize_bar_stat(v) for v in ("Mean", "Median", "Mode", "Single value", "Median ± IQR")] ==
      ["Mean ± SD", "Median ± IQR", "Mode", "Single Value", "Median ± IQR"])
cats = ["A", "B", "C"]
means = [DF.loc[DF.cat3 == c, "n1"].mean() for c in cats]
sds = [DF.loc[DF.cat3 == c, "n1"].std(ddof=1) for c in cats]
meds = [DF.loc[DF.cat3 == c, "n1"].median() for c in cats]
q1s = [DF.loc[DF.cat3 == c, "n1"].quantile(.25) for c in cats]
q3s = [DF.loc[DF.cat3 == c, "n1"].quantile(.75) for c in cats]
xt = lambda f: [t.get_text() for t in f.axes[0].get_xticklabels()]


def by_cat(fig, vals):
    """`vals` (dict categoria -> valor) na ordem em que as categorias aparecem no eixo X da figura."""
    return [vals[c] for c in xt(fig)]
res, kind, fig, _ = run("Bar", ["cat3"], ["n1"], options={"bar_stat": "Mean ± SD"})
segs = err_segments(fig)
M, S = dict(zip(cats, means)), dict(zip(cats, sds))
check("Bar Mean ± SD: barras = médias e marcação no topo = média ± DP",
      res == "OK" and np.allclose([p.get_height() for p in fig.axes[0].patches], by_cat(fig, M)) and len(segs) == 3 and
      np.allclose([s_[1] for s_ in segs], [m - d for m, d in zip(by_cat(fig, M), by_cat(fig, S))]) and
      np.allclose([s_[2] for s_ in segs], [m + d for m, d in zip(by_cat(fig, M), by_cat(fig, S))]))
res, kind, fig, _ = run("Bar", ["cat3"], ["n1"], options={"bar_stat": "Median ± IQR"})
segs = err_segments(fig)
MD, Q1, Q3 = dict(zip(cats, meds)), dict(zip(cats, q1s)), dict(zip(cats, q3s))
check("Bar Median ± IQR: barras = medianas e marcação de Q1 até Q3",
      res == "OK" and np.allclose([p.get_height() for p in fig.axes[0].patches], by_cat(fig, MD)) and
      np.allclose([s_[1] for s_ in segs], by_cat(fig, Q1)) and np.allclose([s_[2] for s_ in segs], by_cat(fig, Q3)))
res, kind, fig, _ = run("Bar", ["cat3"], ["n1"], options={"bar_stat": "Median ± IQR"}, style=dict(label_mark=True))
check("Bar Median ± IQR + label mark: 'mediana [Q1; Q3]' acima da marcação",
      all("[" in t.get_text() and ";" in t.get_text() for t in fig.axes[0].texts) and len(fig.axes[0].texts) == 3 and
      all(t.xy[1] >= q - 1e-9 for t, q in zip(sorted(fig.axes[0].texts, key=lambda t: t.xy[0]), by_cat(fig, Q3))))
res, kind, fig, _ = run("Bar", ["cat3"], ["n1"], options={"bar_stat": "Mean ± SD"}, style=dict(label_mark=True))
check("Bar Mean ± SD + label mark: texto acima da marcação (não sobre ela)",
      all(t.xy[1] >= m + d - 1e-9 for t, m, d in zip(sorted(fig.axes[0].texts, key=lambda t: t.xy[0]), by_cat(fig, M), by_cat(fig, S))))
res, kind, fig, _ = run("Bar", ["cat3"], ["n1"], options={"bar_stat": "Mode"}, style=dict(label_mark=True))
check("Bar Mode: sem marcação de dispersão e rótulo só com o valor",
      res == "OK" and err_segments(fig) == [] and all("±" not in t.get_text() and "[" not in t.get_text() for t in fig.axes[0].texts))
res, kind, fig, _ = run("Bar", ["name"], ["v"], options={"bar_stat": "Mean ± SD"}, style=dict(label_mark=True), df=uniq)
check("Bar Mean ± SD com um valor por categoria: sem marcação nem '± 0' (desvio indefinido)",
      res == "OK" and err_segments(fig) == [] and all("±" not in t.get_text() for t in fig.axes[0].texts))
res, kind, fig, _ = run("Bar", ["cat3", "cat2"], ["n1"], options={"bar_stat": "Mean ± SD"})
check("Bar cat,cat|num com Mean ± SD: marcação em cada uma das 6 barras", res == "OK" and len(err_segments(fig)) == 6)
res, kind, fig, _ = run("Bar", ["epoch", "cat3"], ["n1"], options={"bar_stat": "Median ± IQR"})
n_multi = int((DF.groupby(["epoch", "cat3"])["n1"].count() >= 2).sum())
check("Bar epoch,cat|num com Median ± IQR: marcação nas barras com 2 valores ou mais", res == "OK" and len(err_segments(fig)) == n_multi and n_multi > 0, (len(err_segments(fig)), n_multi))
res, kind, fig, _ = run("Bar", ["epoch"], ["n1"], options={"bar_stat": "Mean ± SD"})
check("Bar num|num com Mean ± SD: 6 barras, uma por valor de X, com marcação", res == "OK" and len(err_segments(fig)) == 6)
res, kind, fig, _ = run("Bar", ["cat3"], ["n1", "n2"], options={"bar_stat": "Mean ± SD"})
check("Bar com 2 colunas Y: marcação nas 6 barras agrupadas", res == "OK" and len(err_segments(fig)) == 6)
res, kind, fig, _ = run("Bar", ["cat3"], ["n1"], options={"bar_stat": "Mean"})
check("nome antigo 'Mean' no Bar equivale a Mean ± SD", res == "OK" and len(err_segments(fig)) == 3)
plt.close("all")

print("\n== Statistic do Line: barra de erro em cada ponto")
res, kind, fig, _ = run("Line", ["cat3"], ["n1"], options={"bar_stat": "Mean ± SD"})
segs = err_segments(fig)
ln = fig.axes[0].lines[0]
check("Line cat|num Mean ± SD: 3 pontos = médias, barra de erro = média ± DP",
      res == "OK" and len(segs) == 3 and np.allclose(sorted(ln.get_ydata()), sorted(means)) and
      np.allclose(sorted(s_[1] for s_ in segs), sorted(m - d for m, d in zip(means, sds))) and
      np.allclose(sorted(s_[2] for s_ in segs), sorted(m + d for m, d in zip(means, sds))))
res, kind, fig, _ = run("Line", ["cat3"], ["n1"], options={"bar_stat": "Median ± IQR"})
check("Line cat|num Median ± IQR: pontos = medianas, barra de Q1 a Q3",
      res == "OK" and np.allclose(sorted(fig.axes[0].lines[0].get_ydata()), sorted(meds)) and
      np.allclose(sorted(s_[1] for s_ in err_segments(fig)), sorted(q1s)) and np.allclose(sorted(s_[2] for s_ in err_segments(fig)), sorted(q3s)))
res, kind, fig, _ = run("Line", ["cat3"], ["n1"], options={"bar_stat": "Median ± IQR"}, style=dict(label_mark=True))
check("Line Median ± IQR + label mark: 'mediana [Q1; Q3]'", len(fig.axes[0].texts) == 3 and all("[" in t.get_text() and ";" in t.get_text() for t in fig.axes[0].texts))
res, kind, fig, _ = run("Line", ["cat3"], ["n1"], options={"bar_stat": "Mean ± SD"}, style=dict(label_mark=True))
check("Line Mean ± SD + label mark: 'valor ± DP'", len(fig.axes[0].texts) == 3 and all("±" in t.get_text() for t in fig.axes[0].texts))
for st_ in ("Mode", "Single Value"):
    res, kind, fig, _ = run("Line", ["name"], ["v"], options={"bar_stat": st_}, df=uniq)
    check(f"Line {st_}: sem barra de erro", res == "OK" and err_segments(fig) == [])
res, kind, fig, _ = run("Line", ["name"], ["v"], options={"bar_stat": "Mean ± SD"}, style=dict(label_mark=True), df=uniq)
check("Line Mean ± SD com um valor por categoria: sem barra e sem '± 0'", res == "OK" and err_segments(fig) == [] and all("±" not in t.get_text() for t in fig.axes[0].texts))
res, kind, fig, _ = run("Line", ["cat3", "cat2"], ["n1"], options={"bar_stat": "Mean ± SD"})
check("Line cat,cat|num: uma barra de erro por ponto (3 x 2), na cor da linha",
      res == "OK" and len(err_segments(fig)) == 6 and len(fig.axes[0].lines) >= 2, len(err_segments(fig)))
res, kind, fig, _ = run("Line", ["cat3"], ["n1", "n2"], options={"bar_stat": "Mean ± SD"})
check("Line com 2 colunas Y: barras de erro nas duas linhas (6)", res == "OK" and len(err_segments(fig)) == 6)
res, kind, fig, _ = run("Line", ["n1"], ["n2"], options={"bar_stat": "Mean ± SD"})
check("Line num|num (sem resumo): sem barra de erro", res == "OK" and err_segments(fig) == [])
res, kind, fig, _ = run("Area (Overlapped)", ["cat3"], ["n1"], options={"bar_stat": "Mean ± SD"})
check("Area com Mean ± SD continua só com o valor central (sem barra de erro)", res == "OK" and err_segments(fig) == [])
res, kind, fig, _ = run("Line", ["cat3"], ["n1"], options={"bar_stat": "Mean ± SD"})
check("Line: rótulo do eixo Y diz Mean ± SD", "plot_ylabel_stat_mean_sd" in fig.axes[0].get_ylabel(), fig.axes[0].get_ylabel())
plt.close("all")


def suggest(chart, x, y, df=None):
    d = DF if df is None else df
    return g.suggest_bar_stat(g.resolve_roles(chart, x, y, (), lambda c: g.column_is_numeric(d[c])), d)


check("padrão: categorias únicas = Single Value", suggest("Bar", ["name"], ["v"], uniq) == "Single Value" and
      suggest("Line", ["name"], ["v"], uniq) == "Single Value" and suggest("Area (Overlapped)", ["name"], ["v"], uniq) == "Single Value")
check("padrão: categorias repetidas = Mean ± SD", suggest("Bar", ["cat3"], ["n1"]) == "Mean ± SD" and
      suggest("Bar", ["cat3", "cat2"], ["n1"]) == "Mean ± SD" and suggest("Bar", ["epoch", "cat3"], ["n1"]) == "Mean ± SD")
check("padrão: X numérico com valores todos distintos = Single Value; repetidos = Mean ± SD",
      suggest("Bar", ["id_num"], ["v2"], pd.DataFrame({"id_num": [1.0, 2.0, 3.0], "v2": [4.0, 5.0, 6.0]})) == "Single Value" and
      suggest("Bar", ["epoch"], ["n1"]) == "Mean ± SD")
check("padrão: gráficos sem Statistic (Scatter, Box Plot, Line num|num) não sugerem nada",
      suggest("Scatter", ["cat3"], ["n1"]) is None and suggest("Box Plot", ["cat3"], ["n1"]) is None and
      suggest("Line", ["n1"], ["n2"]) is None)
res, kind, fig, _ = run("Bar", ["name"], ["v"], options={"bar_stat": suggest("Bar", ["name"], ["v"], uniq)}, df=uniq)
check("o padrão sugerido para categorias únicas funciona sem erro", res == "OK")
plt.close("all")

print("\n== Valores: agrupamento por categorias")
res, kind, fig, _ = run("Box Plot", ["cat3"], ["n1"])
check("Box cat|num: uma caixa por categoria (3)", sorted(xticks(fig)) == ["A", "B", "C"])
res, kind, fig, _ = run("Box Plot", ["cat3", "cat2"], ["n1"])
check("Box cat,cat|num: grupos combinados 'A | u' (6)", len(xticks(fig)) == 6 and all(" | " in t for t in xticks(fig)))
res, kind, fig, _ = run("Histogram", ["cat3"], ["n1"])
check("Histogram cat|num: uma curva por categoria, legenda = categorias", sorted(legend(fig)) == ["A", "B", "C"])
res, kind, fig, _ = run("Density(KDE)", ["cat3", "cat2"], ["n1"])
check("Density cat,cat|num: 6 curvas combinadas", len(legend(fig)) == 6)
res, kind, fig, plan = run("Histogram", ["n1"], [])
check("Histogram num|-: distribuição da própria coluna (eixo X = n1)", fig.axes[0].get_xlabel() == "n1", fig.axes[0].get_xlabel())
res, kind, fig, plan = run("Heatmap", ["n1", "n2"], [])
check("Heatmap num,num|-: matriz das duas colunas", len(fig.axes[0].images) == 1)
plt.close("all")

print("\n== Histogram e Density com grupos de escalas muito diferentes (IC50: ativos 0-0,7; inativos 126-1230)")
rng2 = np.random.default_rng(1)
SC = pd.DataFrame({"Class": ["Active"] * 100 + ["Intermediate"] * 200 + ["Inactive"] * 100,
                   "v": np.concatenate([rng2.uniform(0.0, 0.7, 100), rng2.uniform(0.7, 125, 200), rng2.uniform(126, 1230, 100)])})
res, kind, fig, _ = run("Histogram", ["Class"], ["v"], df=SC)
ax = fig.axes[0]
edges = {round(p.get_x(), 6) for p in ax.patches}
widths = {round(p.get_width(), 6) for p in ax.patches}
check("Histogram: todos os grupos usam as mesmas faixas (largura única)", len(widths) == 1, sorted(widths)[:4])
act = [p for p in ax.patches if p.get_label() == "Active" or p.get_facecolor() == ax.patches[-1].get_facecolor()]
check("Histogram: o grupo de valores pequenos aparece (barra visível, 100 linhas na 1ª faixa)", any(p.get_x() < 1 and p.get_height() >= 99 for p in ax.patches))
check("Histogram: os 3 grupos são desenhados (cada um com suas barras)", len({p.get_facecolor() for p in ax.patches}) == 3)
plt.close("all")
res, kind, fig, _ = run("Density(KDE)", ["Class"], ["v"], df=SC)
peaks = {l.get_label(): float(np.max(l.get_ydata())) for l in fig.axes[0].lines}
check("Density: o grupo estreito tem o pico resolvido (curva fina, não 1-2 pontos da grade comum)", peaks["Active"] > 1.5 * peaks["Intermediate"] and peaks["Active"] > 1.0, peaks)
check("Density: cada curva tem mais pontos que a grade comum (grade própria por série)", all(len(l.get_xdata()) > 400 for l in fig.axes[0].lines))
plt.close("all")
res, kind, fig, _ = run("Density(KDE)", ["Class"], ["v"], options={"kde_peak": True}, df=SC)
peaks = {l.get_label(): float(np.max(l.get_ydata())) for l in fig.axes[0].lines}
check("Density 'Pico = 1': todas as curvas chegam a 1 (todos os grupos visíveis)", all(abs(v - 1.0) < 1e-9 for v in peaks.values()), peaks)
check("Density 'Pico = 1': eixo Y 'densidade relativa'", fig.axes[0].get_ylabel().startswith("rl_default_density_peak"), fig.axes[0].get_ylabel())
plt.close("all")
check("opção kde_peak no catálogo do Density", "kde_peak" in g.chart_option_keys("Density(KDE)"))

print("\n== Regressão: o 1º grupo (poucas linhas) não pode virar o 'X' e sumir (EGFR: Inactive = 25% das linhas)")
EG = pd.DataFrame({"Class": ["Inactive"] * 25 + ["Active"] * 25 + ["Intermediate"] * 50, "pIC50": rng2.normal(size=100)})
for chart in ("Histogram", "Density(KDE)"):
    res, kind, fig, _ = run(chart, ["Class"], ["pIC50"], df=EG)
    ax = fig.axes[0]
    drawn = len(ax.lines) if chart.startswith("Dens") else len({p.get_facecolor() for p in ax.patches})
    leg = [t.get_text() for t in ax.get_legend().get_texts()]
    check(f"{chart}: Inactive (1º grupo, 25%) aparece junto com os outros dois", drawn == 3 and sorted(leg) == ["Active", "Inactive", "Intermediate"], (drawn, leg))
    plt.close("all")
heavy = pd.DataFrame({"a": [1.0] * 20 + [np.nan] * 80, "b": rng2.normal(size=100)})
res, kind, fig, _ = run("Box Plot", [], ["a", "b"], df=heavy)
check("Box Plot: 1ª coluna numérica com 80% de vazios continua sendo um valor (2 caixas)", [t.get_text() for t in fig.axes[0].get_xticklabels()] == ["a", "b"], [t.get_text() for t in fig.axes[0].get_xticklabels()])
res, kind, fig, _ = run("Heatmap", [], ["a", "b"], df=heavy)
check("Heatmap: idem (2 colunas)", len(fig.axes[0].get_xticklabels()) == 2 or fig.axes[0].images[0].get_array().shape[1] == 2)
plt.close("all")
x_epoch = pd.DataFrame({"X": [1.0, 2.0, 3.0] + [np.nan] * 7, "y": range(10)})
check("extract_x_y: coluna 'X' numérica com lacunas continua numérica", np.issubdtype(g.extract_x_y(x_epoch)[0].dtype, np.number))

print("\n== Fluxo (Sankey / Chord)")
for chart in ("Sankey", "Sankey Chord"):
    res, kind, fig, plan = run(chart, ["cat3", "cat2"], [])
    check(f"{chart}: etapas na ordem de seleção", plan.stages == ["cat3", "cat2"])
    res, kind, fig, plan = run(chart, ["cat2", "cat3"], [])
    check(f"{chart}: ordem invertida respeitada", plan.stages == ["cat2", "cat3"])
    res, kind, fig, plan = run(chart, ["cat3", "cat2"], ["n1"])
    check(f"{chart}: Y vira o peso", plan.weight == "n1")
    plt.close("all")

print("\n== 3D")
res, kind, fig, plan = run("Scatter", ["n1"], ["n2"], ["n3"], dim3=True)
check("3D num|num|num: Scatter 3D", res == "OK" and kind == "scatter3d")
res, kind, fig, plan = run("Scatter", ["n1", "cat3"], ["n2"], ["n3"], dim3=True)
check("3D com categórica em X: legenda traz as 3 categorias", res == "OK" and len(legend(fig)) == 3, legend(fig) if fig else "")
res, kind, fig, plan = run("Scatter", ["n1", "cat3", "cat2"], ["n2"], ["n3"], dim3=True)
check("3D com 2 categóricas: 6 grupos combinados", res == "OK" and len(legend(fig)) == 6)
res, kind, fig, plan = run("Scatter", ["n1", "cat3"], ["n2"], ["n3"], dim3=True, style=dict(color_mode=g.COLOR_MODE_SINGLE))
check("3D Single color com categorias: continua com cores distintas", len({tuple(c.get_facecolor()[0]) for c in fig.axes[0].collections}) == 3)
check("3D sem X numérico: erro", run("Scatter", ["cat3"], ["n2"], ["n3"], dim3=True)[:2] == ("ERR", "rl_err_3d_select"))
check("3D com duas numéricas em X: erro", run("Scatter", ["n1", "n2"], ["n2"], ["n3"], dim3=True)[:2] == ("ERR", "rl_err_3d_select"))
check("3D com 40+ categorias: limite de séries", run("Scatter", ["n1", "id"], ["n2"], ["n3"], dim3=True)[:2] == ("LIM", "plot_msg_too_many_marks"))
plt.close("all")

print("\n== Rótulos padrão: nenhum eixo sem rótulo nos gráficos de eixo")
for chart in ("Bar", "Line", "Scatter", "Area (Stacked)", "Area (Overlapped)"):
    for scen in ("cat | -", "cat | num", "cat,cat | num", "num | num", "epoch,cat | num", "num | num,num"):
        x, y = EXPECTED[scen][0], EXPECTED[scen][1]
        res, kind, fig, _ = run(chart, x, y)
        if fig is None:
            continue
        ax = fig.axes[0]
        check(f"{chart} {scen}: eixos X e Y rotulados", bool(ax.get_xlabel()) and bool(ax.get_ylabel()), (ax.get_xlabel(), ax.get_ylabel()))
        plt.close(fig)
for chart, kw in (("Box Plot", {}), ("Violin", {}), ("Histogram", {}), ("Density(KDE)", {})):
    res, kind, fig, _ = run(chart, ["cat3"], ["n1"])
    ax = fig.axes[0]
    check(f"{chart} cat|num: pelo menos um eixo com rótulo útil", bool(ax.get_xlabel()) or bool(ax.get_ylabel()))
    plt.close(fig)
res, kind, fig, _ = run("Histogram", ["cat3"], ["n1"])
check("Histogram: eixo Y 'frequência' por padrão", fig.axes[0].get_ylabel().startswith("plot_default_ylabel_frequency"), fig.axes[0].get_ylabel())
res, kind, fig, _ = run("Histogram", ["cat3"], ["n1"], options={"hist_density": True})
check("Histogram com Density: eixo Y 'densidade'", fig.axes[0].get_ylabel().startswith("rl_default_density"), fig.axes[0].get_ylabel())
plt.close("all")

print("\n== Resumo da seleção (linha de interpretação)")
def summ(chart, x, y):
    return g.resolve_roles(chart, x, y, [], is_num).summary
check("Bar epoch,cat|num", summ("Bar", ["epoch", "cat3"], ["n1"]) == [("axis", "epoch"), ("values", "n1"), ("stat", ""), ("colors", "cat3")])
check("Line epoch,cat|num (sem agregação)", summ("Line", ["epoch", "cat3"], ["n1"]) == [("axis", "epoch"), ("values", "n1"), ("colors", "cat3")])
check("Line cat|num (agrega)", ("stat", "") in summ("Line", ["cat3"], ["n1"]))
check("Scatter cat|num (não agrega)", ("stat", "") not in summ("Scatter", ["cat3"], ["n1"]))
check("Box cat|num", summ("Box Plot", ["cat3"], ["n1"]) == [("values", "n1"), ("groups", "cat3")])
check("Sankey", summ("Sankey", ["cat3", "cat2"], []) == [("stages", "cat3 → cat2")])
check("auto_group: Scatter num|num com coluna 'Class' avisa nas cores",
      ("colors_auto", "Class") in g.resolve_roles("Scatter", ["n1"], ["n2"], [], is_num, auto_group="Class").summary)

print("\n== Classificação e limpeza de dados")
S = pd.Series
check("numérica com 70% de vazios continua numérica", g.column_is_numeric(S([1.0, 2.0, np.nan, np.nan, np.nan, np.nan, np.nan, np.nan, np.nan, np.nan])))
check("True/False é categórica", not g.column_is_numeric(S([True, False, True])))
check("datas são categóricas", not g.column_is_numeric(S(pd.date_range("2024-01-01", periods=5))))
check("texto com vírgula decimal é numérico", g.column_is_numeric(S(["1,5", "2,5", "3,5"])))
check("coluna só vazia não é numérica", not g.column_is_numeric(S([np.nan, np.nan])))
d = pd.DataFrame({"a": [1, 2, 3, None], "b": ["x", "  ", None, "y"], "c": [None] * 4, "d": [1, 2, 3, 4]})
clean, dropped_cols, dropped_rows = g.clean_empty_values(d)
check("clean_empty_values: coluna toda vazia sai", dropped_cols == ["c"] and "c" not in clean.columns)
check("clean_empty_values: texto em branco vira vazio", clean["b"].isna().sum() == 2)
check("empty_value_counts por coluna", g.empty_value_counts(clean) == [("a", 1), ("b", 2)], g.empty_value_counts(clean))
check("cabeçalhos numéricos viram texto", list(g.clean_empty_values(pd.DataFrame({1: [1, 2], 2: [3, 4]}))[0].columns) == ["1", "2"])

print("\n== Transpose")
notas = pd.DataFrame({"Aluno": ["Ana", "Bruno", "Carla"], "Jan": [7.0, 6.0, 5.0], "Fev": [8.0, 6.5, 5.5], "Mar": [9.0, 7.0, 6.0]})
t = g.transpose_table(notas)
check("1ª coluna de rótulos nomeia as colunas", list(t.columns) == ["Index", "Ana", "Bruno", "Carla"] and list(t["Index"]) == ["Jan", "Fev", "Mar"], list(t.columns))
check("valores numéricos após transpor", str(t["Ana"].dtype) == "float64")
dup = notas.copy(); dup.loc[1, "Aluno"] = "Ana"; dup.loc[2, "Aluno"] = "Ana"
check("nomes repetidos ganham sufixo", list(g.transpose_table(dup).columns) == ["Index", "Ana", "Ana (2)", "Ana (3)"])
num_first = notas.copy(); num_first["Aluno"] = [101, 102, 103]
check("1ª coluna numérica: colunas numeradas (comportamento antigo)", list(g.transpose_table(num_first).columns)[:3] == ["Index", "0", "1"])
rows = DF.iloc[:5, :3]
check("transpor tabela com rótulos repetidos não quebra (sufixos)", g.transpose_table(rows).shape == (2, 6) and g.transpose_table(rows).columns[1] == rows.iloc[0, 0])
tt = g.transpose_table(notas)
res, kind, fig, _ = run("Line", ["Index"], ["Ana", "Bruno", "Carla"], df=tt)
check("série temporal: Line com Index em X e alunos em Y = 3 linhas, meses em ordem",
      res == "OK" and len(fig.axes[0].lines) == 3 and xticks(fig) == ["Jan", "Fev", "Mar"] and legend(fig) == ["Ana", "Bruno", "Carla"], (res, kind))
plt.close("all")

print("\n== Casas decimais do label mark (style['label_decimals'])")
def label_texts(fig):
    return [t.get_text() for a in fig.axes for t in a.texts]
for d_ in (0, 1, 3):
    res, kind, fig, _ = run("Bar", ["cat3"], ["n1"], options={"bar_stat": "Mean ± SD"}, style=dict(label_mark=True, label_decimals=d_))
    txt = label_texts(fig)
    nd = lambda t_: len(t_.split("±")[0].strip().split(".")[1]) if "." in t_.split("±")[0] else 0
    check(f"Bar Mean ± SD com {d_} casa(s) decimal(is): valor e desvio", res == "OK" and txt and all(
        nd(t_) == d_ and (len(t_.split("±")[1].strip().split(".")[1]) if "." in t_.split("±")[1] else 0) == d_ for t_ in txt), txt)
    plt.close("all")
res, kind, fig, _ = run("Scatter", ["n1"], ["n2"], style=dict(label_mark=True, label_decimals=1), df=DF.iloc[:8])
check("Scatter com 1 casa decimal: '(x, y)'", res == "OK" and all(
    all((len(v.strip().split(".")[1]) if "." in v else 0) == 1 for v in t_.strip("()").split(",")) for t_ in label_texts(fig)), label_texts(fig))
res, kind, fig, _ = run("Bar", ["cat3"], ["n1"], options={"bar_stat": "Mean ± SD"}, style=dict(label_mark=True, label_decimals=3))
res2, kind, fig2, _ = run("Bar", ["cat3"], ["n1"], options={"bar_stat": "Mean ± SD"}, style=dict(label_mark=True))
check("Sem label_decimals volta à formatação automática (e o valor anterior não vaza entre chamadas)",
      label_texts(fig2) != label_texts(fig) and g._LABEL_DECIMALS is None)
plt.close("all")

print("\n== Textos: toda chave usada pelo núcleo e pela interface existe em PT e EN")
import re
import i18n
core_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "graph_core.py"), encoding="utf-8").read()
ui_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "GraphGenerator.py"), encoding="utf-8").read()
keys = set(re.findall(r'PlanError\(\s*"([a-z_0-9]+)"', core_src)) | set(re.findall(r'"((?:rl|plot|df)_[a-z_0-9]+)"', core_src))
keys |= set(re.findall(r'(?:self\._t|i18n\.t)\(\s*"([a-z_]+[a-z_0-9]*)"', ui_src)) | set(re.findall(r'"(rl_[a-z_0-9]+)"', ui_src))
keys |= {f"plot_opt_{sp[0]}" for sp in g.all_option_specs()} | {f"plot_opt_{sp[0]}_tip" for sp in g.all_option_specs()}
keys |= {f"plot_marks_{w}_{k}" for w in ("what", "tip") for k in ("bars", "points", "rows", "labels", "boxes", "series")}
keys |= {f"plot_ylabel_stat_{k}" for k in ("mean", "median", "mode", "single")}
keys |= {f"rl_role_{k}" for k in ("axis", "y", "z", "colors", "colors_auto", "values", "groups", "count", "stages", "weight", "stat")}
keys = {k for k in keys if not k.endswith("_")}
missing = sorted(k for k in keys if not all(i18n._TEXTOS.get(k, {}).get(lg) for lg in ("pt", "en")))
check(f"{len(keys)} chaves de texto conferidas", not missing, missing)

print()
if FAILS:
    print(f"{len(FAILS)} teste(s) FALHARAM:")
    for f in FAILS:
        print("  -", f)
    sys.exit(1)
print("Todos os testes passaram.")
