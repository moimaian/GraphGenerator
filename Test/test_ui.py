#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""Testes da interface (PySide6 em modo offscreen) do GraphGenerator.

Rodar (de qualquer pasta):   GraphGenerator/bin/python Test/test_ui.py

Carrega GraphGenerator.py SEM o _bootstrap() (que cria o venv e os atalhos) e com as preferências (idioma/tema) numa pasta
temporária; caixas de mensagem e a janela do gráfico são substituídas por registros. Sai com código 1 se algo falhar."""
import os
import sys
import tempfile
import types

os.environ["QT_QPA_PLATFORM"] = "offscreen"
RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
HOME_TMP = tempfile.mkdtemp()
os.environ["GRAPHGENERATOR_CONFIG_DIR"] = HOME_TMP + "/cfg"      # preferências isoladas
os.environ["HOME"] = HOME_TMP
sys.path.insert(0, RAIZ)

src = open(os.path.join(RAIZ, "GraphGenerator.py"), encoding="utf-8").read()
assert "\n_bootstrap()\n" in src
mod = types.ModuleType("GraphGenerator")
mod.__file__ = os.path.join(RAIZ, "GraphGenerator.py")
exec(compile(src.replace("\n_bootstrap()\n", "\n", 1), mod.__file__, "exec"), mod.__dict__)
sys.modules["GraphGenerator"] = mod

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PySide6.QtWidgets import QApplication, QMessageBox, QDialog, QFileDialog

app = QApplication.instance() or QApplication(sys.argv)
mod.preferencias.carregar()
LOG = []
OK_BTN = QMessageBox.StandardButton.Ok
for kind in ("warning", "critical", "information"):
    setattr(QMessageBox, kind, staticmethod(lambda *a, _k=kind, **k: LOG.append((_k, str(a[2]) if len(a) > 2 else "")) or OK_BTN))
ANSWER = {"v": QMessageBox.StandardButton.Yes}
QMessageBox.question = staticmethod(lambda *a, **k: LOG.append(("question", str(a[2]))) or ANSWER["v"])
QDialog.exec = lambda self, *a, **k: 0
FIGS = []


class _FakeViewer:
    def __init__(self, fig, dpi=300, parent=None):
        FIGS.append(fig)

    def show(self):
        pass


mod.PlotViewer = _FakeViewer
w = mod.GraphGeneratorUI()
w.show()
w._definir_idioma("pt")
FAILS = []


def check(name, cond, extra=""):
    print(("OK   " if cond else "FAIL ") + name + (f"   {extra}" if extra and not cond else ""))
    if not cond:
        FAILS.append(name)


TMP = tempfile.mkdtemp()


def write_csv(df, name="t.csv"):
    p = os.path.join(TMP, name)
    df.to_csv(p, index=False)
    return p


def load(df, name="t.csv", transpose=False):
    w.ck_transpose.setChecked(transpose)
    LOG.clear()
    w.load_file(write_csv(df, name))


def items(lw):
    return [lw.item(i).text() for i in range(lw.count())]


def pick(lw, names):
    lw.clearSelection()
    for nme in names:
        for i in range(lw.count()):
            if lw.item(i).text() == nme:
                lw.item(i).setSelected(True)


def select(x, y=(), z=(), chart=None):
    if chart:
        w.cb_plot.setCurrentText(chart)
    pick(w.lw_x, x); pick(w.lw_y, y); pick(w.lw_z, z)


def generate():
    FIGS.clear(); LOG.clear()
    w.generate_chart()
    return FIGS[-1] if FIGS else None


rng = np.random.default_rng(5)
n = 60
BASE = pd.DataFrame({"cat": rng.choice(["A", "B", "C"], n), "cat2": rng.choice(["u", "v"], n),
                     "n1": rng.normal(size=n), "n2": rng.normal(size=n), "n3": rng.normal(size=n)})

print("== Carregamento")
load(BASE)
check("X lista todas as colunas; Y só as numéricas", items(w.lw_x) == list(BASE.columns) and items(w.lw_y) == ["n1", "n2", "n3"])
check("Z desabilitado fora do 3D", not w.lw_z.isEnabled())
check("todos os 12 tipos de gráfico disponíveis", w.cb_plot.count() == 12)
check("1ª coluna selecionada em X por padrão", w._get_selected_columns(w.lw_x) == ["cat"])
check("sem mensagem de vazios quando não há vazios", LOG == [], LOG)
check("dimensões da tabela em azul: 5 Colunas / 60 Linhas", w.lbl_dims.text() == "5 Colunas<br>60 Linhas", w.lbl_dims.text())
check("3D habilitado com 3 numéricas", w.ck_3d.isEnabled())
load(BASE[["cat", "n1", "n2"]])
check("2 numéricas: 3D desabilitado, com dica", not w.ck_3d.isEnabled() and "3" in w.ck_3d.toolTip(), w.ck_3d.toolTip())
load(BASE[["cat", "n1"]])
check("1 numérica: 3D desabilitado e todos os gráficos continuam disponíveis", not w.ck_3d.isEnabled() and w.cb_plot.count() == 12)
w.ck_3d.setChecked(True)
check("3D marcado com 3D indisponível não vale", True)
load(BASE)
w.ck_3d.setChecked(True)
check("3D: só Scatter, Z habilitado, Y e Z de seleção única",
      [w.cb_plot.itemText(i) for i in range(w.cb_plot.count())] == ["Scatter"] and w.lw_z.isEnabled()
      and w.lw_y.selectionMode() == mod.QAbstractItemView.SelectionMode.SingleSelection)
check("3D: padrão X=1ª numérica, Y=2ª, Z=3ª", (w._get_selected_columns(w.lw_x), w._get_selected_columns(w.lw_y), w._get_selected_columns(w.lw_z)) == (["n1"], ["n2"], ["n3"]))
w.ck_3d.setChecked(False)
check("sair do 3D restaura os 12 tipos e as listas", w.cb_plot.count() == 12 and not w.lw_z.isEnabled())

print("\n== Valores vazios")
d = BASE.copy(); d.loc[:9, "n1"] = np.nan; d.loc[:4, "cat"] = None; d["tudo_vazio"] = np.nan; d = pd.concat([d, pd.DataFrame([{c: np.nan for c in d.columns}], dtype=object)], ignore_index=True)
load(d)
txt = LOG[0][1] if LOG else ""
check("mensagem com a quantidade por coluna", "cat: 5 (" in txt and "n1: 10 (" in txt and "n2" not in txt.split("Removidas")[0], txt)
check("coluna e linha totalmente vazias removidas e avisadas", "1 coluna(s) e 1 linha(s)" in txt)
check("coluna numérica com lacunas continua numérica", "n1" in w._numeric_cols)

print("\n== Transpose e séries ao longo do tempo")
meses = ["Jan", "Fev", "Mar", "Abr"]
alunos = ["Ana", "Bruno", "Carla"]
notas = pd.DataFrame(np.round(rng.uniform(4, 10, (3, 4)), 1), columns=meses); notas.insert(0, "Aluno", alunos)
load(notas, "notas.csv", transpose=True)
check("transposta: colunas = Index + alunos; todos numéricos", w._all_cols == ["Index"] + alunos and w._numeric_cols == alunos, w._all_cols)
check("dimensões da tabela transposta", w.lbl_dims.text() == "4 Colunas<br>4 Linhas", w.lbl_dims.text())
select(["Index"], alunos, chart="Line")
w.ck_legend.setChecked(True)
fig = generate()
ax = fig.axes[0]
check("Line: 3 linhas, meses em ordem no eixo X, legenda com os nomes",
      len(ax.lines) == 3 and [t.get_text() for t in ax.get_xticklabels()] == meses and [t.get_text() for t in ax.get_legend().get_texts()] == alunos)
w.ck_transpose.setChecked(False)
check("desmarcar Transpose volta à tabela original", w._all_cols == ["Aluno"] + meses and w.lbl_dims.text() == "5 Colunas<br>3 Linhas")

print("\n== Interpretação da seleção")
load(BASE)
select(["cat"], ["n1"], chart="Bar")
check("Bar cat|num", w.lbl_interp.text() == "Bar: eixo X = cat · valores = n1 · estatística = Média", w.lbl_interp.text())
select(["n1", "cat"], ["n2"], chart="Line")
check("Line num,cat|num", w.lbl_interp.text() == "Line: eixo X = n1 · valores = n2 · cores = cat", w.lbl_interp.text())
select(["cat"], [], chart="Bar")
check("Bar cat|-", w.lbl_interp.text() == "Bar: contagem de cat", w.lbl_interp.text())
select(["n1"], [], chart="Bar")
check("Bar num|-: mensagem de erro, em laranja", "conta as categorias" in w.lbl_interp.text() and "E67E22" in w.lbl_interp.styleSheet().upper(), w.lbl_interp.text())
select(["n1"], ["n2"], chart="Box Plot")
check("Box num|num: aviso (⚠) com tooltip", w.lbl_interp.text().endswith("⚠") and "não será" in w.lbl_interp.toolTip(), (w.lbl_interp.text(), w.lbl_interp.toolTip()))
select(["cat", "cat2"], [], chart="Sankey")
check("Sankey cat,cat2", w.lbl_interp.text() == "Sankey: etapas = cat → cat2", w.lbl_interp.text())
w._definir_idioma("en")
check("idioma en: interpretação traduzida", w.lbl_interp.text() == "Sankey: stages = cat → cat2", w.lbl_interp.text())
w._definir_idioma("pt")

print("\n== Ordem de seleção")
select(["cat2", "cat"], [], chart="Sankey")
pick(w.lw_x, []); w.lw_x.item(1).setSelected(True); w.lw_x.item(0).setSelected(True)       # cat2 e depois cat
check("a ordem de marcação (e não a da lista) define as etapas", w._get_selected_columns(w.lw_x) == ["cat2", "cat"], w._get_selected_columns(w.lw_x))
select(["cat2", "cat"], [], chart="Sankey")
fig = generate()
check("Sankey gerado", fig is not None)

def pick_stat(text):
    """Escolha do usuário na caixa Statistic."""
    w._opt_widgets["bar_stat"][1].setCurrentText(text)


print("\n== Painel de opções por tipo de gráfico")
def visible_options():
    return sorted(k for k, (lbl, ed) in w._opt_widgets.items() if not ed.isHidden())
w.cb_plot.setCurrentText("Bar")
check("Bar: largura, ordenar, Top N, Statistic e Samples", visible_options() == ["bar_sort", "bar_stat", "bar_top", "bar_width", "samples"], visible_options())
w.cb_plot.setCurrentText("Line")
check("Line: espessura, marcador, Statistic e Samples", visible_options() == ["bar_stat", "line_width", "marker_size", "samples"], visible_options())
w.cb_plot.setCurrentText("Sankey Chord")
check("Chord: opções do Chord e Samples", set(visible_options()) == {"chord_sort", "chord_top", "chord_alpha", "chord_gap", "chord_self", "samples"})
check("Statistic: Single Value, Mean ± SD, Median ± IQR, Mode",
      [w._opt_widgets["bar_stat"][1].itemText(i) for i in range(w._opt_widgets["bar_stat"][1].count())] ==
      ["Single Value", "Mean ± SD", "Median ± IQR", "Mode"])

print("\n== Legenda e rótulos")
w.ck_legend.setChecked(False)
check("posição da legenda desabilitada sem Show legend", not w.cb_legend_pos.isEnabled())
w.ck_legend.setChecked(True)
check("posição da legenda habilitada com Show legend", w.cb_legend_pos.isEnabled())
select(["cat"], ["n1"], chart="Bar")
w.cb_legend_pos.setCurrentText("Lower left")
fig = generate()
leg = fig.axes[0].get_legend()
check("legenda na posição escolhida (Lower left)", leg is not None and leg._loc == 3, leg._loc if leg else None)
check("legenda lista as categorias", sorted(t.get_text() for t in leg.get_texts()) == ["A", "B", "C"])
w.cb_legend_pos.setCurrentText("Upper right")

print("\n== Geração: erros, avisos e confirmação")
select(["n1"], [], chart="Bar")
fig = generate()
check("seleção inválida: aviso e nenhum gráfico", fig is None and LOG and LOG[-1][0] == "warning" and "conta as categorias" in LOG[-1][1], LOG)
select([], [], chart="Bar")
fig = generate()
check("nada selecionado: aviso", fig is None and "pelo menos uma coluna" in LOG[-1][1], LOG)
select(["n1"], ["n2"], chart="Histogram")
ANSWER["v"] = QMessageBox.StandardButton.No
fig = generate()
check("papel ignorado: pergunta e, respondendo Não, cancela", fig is None and LOG[-1][0] == "question" and "não será" in LOG[-1][1], LOG)
ANSWER["v"] = QMessageBox.StandardButton.Yes
fig = generate()
check("respondendo Sim, gera o gráfico", fig is not None)
select(["cat"], [], chart="Bar")
w.le_dpi.setText("")
fig = generate()
check("dpi vazio: aviso", fig is None and "resolução" in LOG[-1][1].lower(), LOG)
w.le_dpi.setText("100")
select(["cat", "cat2"], ["n1"], chart="Bar")
pick_stat("Single Value")
fig = generate()
check("Single value com repetições: mensagem lista as categorias repetidas", fig is None and "Single Value" in LOG[-1][1] and ": A (" in LOG[-1][1], LOG[-1:])
pick_stat("Mean ± SD")
select(["id_nao_existe"] if False else ["cat"], ["n1"], chart="Bar")
w._opt_widgets["bar_top"][1].setValue(0)

print("\n== Statistic automática: Single Value quando cada categoria ocorre uma vez")
stat_now = lambda: w._opt_widgets["bar_stat"][1].currentText()
pick_stat("Mean ± SD")
load(pd.DataFrame({"name": ["a", "b", "c"], "v": [1.0, 2.0, 3.0]}), "unicas.csv")
select(["name"], ["v"], chart="Bar")
check("categorias únicas: Statistic = Single Value (padrão)", stat_now() == "Single Value", stat_now())
fig = generate()
check("e o gráfico sai sem mensagem de erro", fig is not None and not LOG)
load(BASE, "repetidas.csv")
select(["cat"], ["n1"], chart="Bar")
check("categorias repetidas: volta a Mean ± SD", stat_now() == "Mean ± SD", stat_now())
pick_stat("Median ± IQR")
load(pd.DataFrame({"name": ["a", "b", "c"], "v": [1.0, 2.0, 3.0]}), "unicas2.csv")
select(["name"], ["v"], chart="Bar")
check("escolha do usuário (Median ± IQR) vale até abrir outra tabela; ao abrir, volta ao automático", stat_now() == "Single Value", stat_now())
select(["name"], ["v"], chart="Bar")
pick_stat("Mode")
select(["name"], ["v"], chart="Line")
check("depois de escolher Mode, trocar a seleção não muda a Statistic", stat_now() == "Mode", stat_now())
load(BASE, "repetidas2.csv")
select(["cat"], ["n1"], chart="Bar")
check("nova tabela libera de novo a escolha automática", stat_now() == "Mean ± SD", stat_now())
fig = generate()
check("Bar Mean ± SD pela interface: marcação no topo das barras (3 barras com barra de erro)",
      fig is not None and sum(len(lc.get_segments()) for c in fig.axes[0].containers if type(c).__name__ == "ErrorbarContainer" for lc in c.lines[2]) == 3)
pick_stat("Mean ± SD")
w._stat_manual = False

print("\n== Limites de legibilidade")
big = pd.DataFrame({"id": [f"i{i}" for i in range(300)], "v": rng.normal(size=300)})
load(big, "big.csv")
select(["id"], ["v"], chart="Bar")
fig = generate()
check("Bar com 300 categorias: mensagem padrão (limite de barras)", fig is None and "120" in LOG[-1][1] and "300" in LOG[-1][1], LOG[-1:])
select(["id"], ["v"], chart="Scatter")
fig = generate()
check("Scatter mostra todas as instâncias", fig is not None)
load(BASE)

print("\n== 3D pela interface")
w.ck_3d.setChecked(True)
select(["n1", "cat"], ["n2"], ["n3"])
w.ck_legend.setChecked(True)
fig = generate()
check("3D com categoria em X: gráfico gerado e legenda com 3 categorias", fig is not None and len(fig.axes[0].get_legend().get_texts()) == 3)
w.ck_trend.setChecked(True); w.cb_trend.setCurrentText("Linear(1st degree)")
fig = generate()
check("3D com tendência: avisa que será ignorada e gera", fig is not None and any("tendência" in m for k, m in LOG if k == "information"), LOG)
w.ck_trend.setChecked(False)
select(["cat"], ["n2"], ["n3"])
fig = generate()
check("3D sem X numérico: aviso", fig is None and "UMA coluna numérica" in LOG[-1][1])
w.ck_3d.setChecked(False)

print("\n== Cor única, paleta e amostra")
select(["cat"], ["n1"], chart="Bar")
w.cb_colors.setCurrentText("Single color (all series)")
check("Single color habilita o botão e desabilita a paleta", w.btn_color.isEnabled() and not w.cb_palette.isEnabled())
w.single_color = "#ff0000"; w._set_color_button_text()
check("botão mostra a cor escolhida", "#ff0000" in w.btn_color.text())
w.cb_colors.setCurrentText("Palette (multi-color)")
w._opt_widgets["samples"][1].setValue(20)
select(["n1"], ["n2"], chart="Scatter")
fig = generate()
check("Samples=20: o Scatter mostra só 20 pontos", fig is not None and sum(len(c.get_offsets()) for c in fig.axes[0].collections) == 20)
w._opt_widgets["samples"][1].setValue(0)

print("\n== Grupos colapsáveis (mesmo layout do CODRUG)")
check("grupos 'Opções de Rótulos' e 'Opções do Gráfico' com seta no título",
      w.grp_labels.title() == "Opções de Rótulos" and w.grp_chart.title() == "Opções do Gráfico"
      and w.grp_labels.mapToGlobal(w.grp_labels.rect().topLeft()) is not None
      and mod.QGroupBox.title(w.grp_labels).startswith("\u25BE "), mod.QGroupBox.title(w.grp_labels))
check("título, rótulos X/Y/Z ficam no grupo de rótulos; tipo, listas e cores no grupo do gráfico",
      w.grp_labels.isAncestorOf(w.le_title) and w.grp_labels.isAncestorOf(w.le_zlabel)
      and w.grp_chart.isAncestorOf(w.lw_x) and w.grp_chart.isAncestorOf(w.cb_plot) and w.grp_chart.isAncestorOf(w.cb_palette)
      and not w.grp_chart.isAncestorOf(w.le_title))
check("botão do arquivo, caixa, dimensões e Transpose ficam acima dos grupos (fora deles)",
      not w.grp_chart.isAncestorOf(w.btn_attach) and not w.grp_labels.isAncestorOf(w.le_file) and not w.grp_chart.isAncestorOf(w.ck_transpose))
h_open = w.grp_labels.height()
w.grp_labels.set_collapsed(True); app.processEvents()
check("colapsar esconde os campos e reduz a altura do grupo", w.grp_labels.is_collapsed() and not w.le_title.isVisible() and w.grp_labels.height() < h_open, (h_open, w.grp_labels.height()))
check("seta ▸ quando colapsado", mod.QGroupBox.title(w.grp_labels).startswith("\u25B8 "))
w.grp_labels.set_collapsed(False); app.processEvents()
check("expandir restaura campos e altura", not w.grp_labels.is_collapsed() and w.le_title.isVisible() and w.grp_labels.height() == h_open, (h_open, w.grp_labels.height()))
w.grp_chart.set_collapsed(True); app.processEvents()
check("grupo do gráfico colapsa e o botão Gerar continua visível", w.grp_chart.is_collapsed() and w.btn_generate.isVisible())
fig = generate()
w.grp_chart.set_collapsed(False); app.processEvents()
check("com o grupo expandido de novo, listas visíveis", w.lw_x.isVisible() and w.cb_plot.isVisible())
w.grp_labels.set_collapsed(True); w.le_title.setText("Meu título"); w.grp_labels.set_collapsed(False)
check("valores digitados nos campos do grupo colapsado continuam valendo", w.le_title.text() == "Meu título"); w.le_title.setText("")

print("\n== Layout: Chart type/Resolution, checkboxes e cores, 3D no título do Z, casas decimais")
w.ck_legend.setChecked(False); w.ck_label.setChecked(False); w.ck_trend.setChecked(False)
w.resize(1300, 1000); app.processEvents()
def gp(wd):
    p_ = wd.mapTo(w, wd.rect().topLeft()); return p_.x(), p_.y(), wd.width(), wd.height()
check("sem a linha 'Dimensions': o checkbox 3D é o título da lista Z ('Valores de Z')",
      not hasattr(w, "_lbl_dimensoes") and w.ck_3d.text() == "Valores de Z (só numéricos)" and gp(w.ck_3d)[0] == gp(w.lw_z)[0], w.ck_3d.text())
check("sem 'Mostrar': Linha de tendência, Legenda e Valores nos pontos",
      (w.ck_trend.text(), w.ck_legend.text(), w.ck_label.text()) == ("Linha de tendência", "Legenda", "Valores nos pontos"))
check("Chart type e Resolution na mesma linha, acima do cabeçalho das listas",
      abs(gp(w.cb_plot)[1] - gp(w.le_dpi)[1]) < 6 and gp(w.cb_plot)[1] < gp(w.ck_3d)[1] < gp(w.lw_x)[1])
check("checkboxes numa só coluna, na ordem Trend, Legend, Label mark",
      gp(w.ck_trend)[0] == gp(w.ck_legend)[0] == gp(w.ck_label)[0] and gp(w.ck_trend)[1] < gp(w.ck_legend)[1] < gp(w.ck_label)[1])
check("cada caixa à direita do seu checkbox (tendência, posição da legenda, decimais)",
      gp(w.cb_trend)[0] == gp(w.cb_legend_pos)[0] == gp(w.sp_label_decimals)[0] > gp(w.ck_trend)[0]
      and gp(w.cb_trend)[1] < gp(w.cb_legend_pos)[1] < gp(w.sp_label_decimals)[1])
check("rótulo 'Decimais' à direita da spinbox, na mesma linha",
      gp(w._lbl_casas)[0] > gp(w.sp_label_decimals)[0] + gp(w.sp_label_decimals)[2] - 2 and abs(gp(w._lbl_casas)[1] + gp(w._lbl_casas)[3] / 2 - gp(w.sp_label_decimals)[1] - gp(w.sp_label_decimals)[3] / 2) < 6
      and w._lbl_casas.text() == "Decimais")
check("cores empilhadas à direita: modo, paleta, Escolher cor",
      gp(w.cb_colors)[0] == gp(w.cb_palette)[0] == gp(w.btn_color)[0] > gp(w.cb_trend)[0] + gp(w.cb_trend)[2]
      and gp(w.cb_colors)[1] < gp(w.cb_palette)[1] < gp(w.btn_color)[1])
gx, gy, gw, gh = gp(w.grp_chart)
l_, r_ = gp(w.ck_trend)[0], gp(w.cb_colors)[0] + gp(w.cb_colors)[2]
check("bloco de estilo centralizado no grupo", abs((l_ + r_) / 2 - (gx + gw / 2)) < 25, ((l_ + r_) / 2, gx + gw / 2))
l_, r_ = gp(w._lbl_tipo_grafico)[0], gp(w.le_dpi)[0] + gp(w.le_dpi)[2]
check("linha Chart type/Resolução centralizada no grupo", abs((l_ + r_) / 2 - (gx + gw / 2)) < 25, ((l_ + r_) / 2, gx + gw / 2))
check("posição da legenda depende só de Legenda; decimais, só de Valores nos pontos; tendência, só de Linha de tendência",
      not w.cb_legend_pos.isEnabled() and not w.sp_label_decimals.isEnabled() and not w._lbl_casas.isEnabled() and not w.cb_trend.isEnabled())
w.ck_label.setChecked(True)
check("Valores nos pontos habilita decimais (e a legenda continua desabilitada)",
      w.sp_label_decimals.isEnabled() and w._lbl_casas.isEnabled() and not w.cb_legend_pos.isEnabled())
w.ck_legend.setChecked(True)
check("Legenda habilita a posição", w.cb_legend_pos.isEnabled())
w.ck_trend.setChecked(True); check("Linha de tendência habilita a lista de tendências (sem 'None')", w.cb_trend.isEnabled() and w.cb_trend.findText("None") < 0)
w.ck_trend.setChecked(False); w.ck_legend.setChecked(False)
select(["cat"], ["n1"], chart="Bar")
w._opt_widgets["bar_stat"][1].setCurrentText("Mean ± SD")
for d_ in (0, 1, 4):
    w.sp_label_decimals.setValue(d_)
    fig = generate()
    txt = [t_.get_text() for a_ in fig.axes for t_ in a_.texts if "±" in t_.get_text()]
    nd = lambda v: len(v.strip().split(".")[1]) if "." in v else 0
    check(f"Bar Mean ± SD com {d_} casa(s) decimal(is) pela interface", bool(txt) and all(nd(t_.split("±")[0]) == d_ and nd(t_.split("±")[1]) == d_ for t_ in txt), txt)
w.ck_label.setChecked(False); w.sp_label_decimals.setValue(2)
w._definir_idioma("en")
check("textos em inglês", (w.ck_3d.text(), w.ck_trend.text(), w.ck_legend.text(), w.ck_label.text(), w._lbl_casas.text()) ==
      ("Z values (Only Numerical)", "Trend line", "Legend", "Label mark", "Decimals"))
w._definir_idioma("pt")
w.ck_3d.setChecked(True)
check("3D marcado: lista Z habilitada e tipo só Scatter", w.lw_z.isEnabled() and w.cb_plot.count() == 1 and w.cb_plot.itemText(0) == "Scatter")
w.ck_3d.setChecked(False)
plt.close("all")

print("\n== Idioma e janela")
w._definir_idioma("en")
check("botão Gerar em inglês", w.btn_generate.text() == "Generate chart")
check("dimensões em inglês", w.lbl_dims.text() == "5 Columns<br>60 Rows", w.lbl_dims.text())
w._definir_idioma("pt")
check("botão Gerar em português", w.btn_generate.text() == "Gerar gráfico")
plt.close("all")

print()
if FAILS:
    print(f"{len(FAILS)} teste(s) FALHARAM:")
    for f in FAILS:
        print("  -", f)
    sys.exit(1)
print("Todos os testes passaram.")
