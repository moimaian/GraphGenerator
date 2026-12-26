# GraphGenerator

**GraphGenerator** is a desktop tool (Python + PySide6/Qt) that turns a
**CSV or XLSX table into a chart**: bar, line, scatter, stacked/overlapped
area, box plot, violin, histogram, density (KDE), heatmap, **Sankey** and
**Sankey Chord**, plus **3D scatter**. What each selected column *does* is
decided by what the column *is* — numeric or categorical — and where you
select it (X, Y or Z), the same way in every chart (see *Column roles*
below). Trendlines (linear/quadratic/cubic, moving average, logarithmic,
exponential) with R² and equation, legends, color palettes, value labels and
per-chart options are all optional. It runs on **Linux and Windows**, has
**light / dark themes** and a **Portuguese / English** switch.

Version: [`versao.py`](versao.py) is the single source of truth (shown in
the app header as "Version X.Y.Z-N"). Bump rules — MAJOR / MINOR / PATCH
plus the `-N` packaging revision — are in
[`installer/VERSIONING.md`](installer/VERSIONING.md); every bump also needs
a matching top entry in
[`installer/linux/changelog.Debian`](installer/linux/changelog.Debian)
(`build_deb.sh` refuses to package if the two disagree).

---

## Install

### Linux — `GraphGenerator.deb`

A ready-to-use package sits at the repository root, next to this README:

```bash
sudo apt install ./GraphGenerator.deb
#  or:  sudo dpkg -i ./GraphGenerator.deb && sudo apt -f install
```

Installs the app under `/usr/share/graphgenerator/`, a
`/usr/bin/graphgenerator` launcher, the menu entry with icons, and a Desktop
shortcut. **It needs internet access once, during installation:** the
`postinst` builds a private virtual environment in
`/usr/lib/graphgenerator/venv` and downloads `PySide6`, `numpy`, `pandas`,
`matplotlib`, `seaborn` and `openpyxl` into it from PyPI. The system Python
is never touched, so it works on distros that block global `pip install`
(PEP 668: Ubuntu 23.04+/24.04, Debian 12+). Requires `python3 >= 3.10` and
`python3-venv` (pulled in automatically, along with the Qt system libraries
such as `libxcb-cursor0`).

If you installed offline (or that download failed), the app tells you when
you try to open it; fix it later, with internet, by running:

```bash
sudo graphgenerator-setup
```

To rebuild the package yourself: `installer/build_deb.sh` (writes
`./GraphGenerator.deb`).

### Run from source

Requires **Python 3.10+**:

```bash
pip install --user -r requirements.txt
python3 GraphGenerator.py
```

Double-clicking [`GraphGenerator.py`](GraphGenerator.py) (or running it with
any Python 3) also works standalone, without `requirements.txt`: the script
**bootstraps its own virtual environment** on first run — it creates a
`GraphGenerator/` venv next to itself (needs Python **3.10** available as
`python3.10`), installs every dependency into it, and re-executes itself
inside that venv. This only happens when the script's own folder is
writable (e.g. running straight from a git checkout). The `.deb` doesn't
rely on it: its launcher already runs the app from the venv built at
install time, and the script detects it is inside a venv and does nothing.

### Windows

Run from source the same way (`pip install -r requirements.txt` then
`python3 GraphGenerator.py`), or just double-click `GraphGenerator.py` with
Python installed — the self-bootstrap described above creates its own venv
and installs everything automatically on first launch.

---

## Interface

One window: a header (icon · `GraphGenerator` · version · light/dark toggle
· 🇧🇷 / 🇬🇧) and, below it, the chart form — the same layout as the PLOT tab
of CODRUG: the file row on top and two collapsible groups, **Labels Options**
and **Chart Options** (click a group title to collapse or expand it).

1. **Input file** (CSV/XLSX, via *Select data file…*), above the groups. Next to
   the file box, a small blue text shows the table's columns and rows, and
   **Transpose** swaps rows and columns (if the first column of the file is
   text with one label per row — student names, sample names… — it names the
   columns of the transposed table, so a table with one student per row and
   one month per column becomes one line per student over the months).
   On loading, a message lists how many empty values each column has and
   which completely empty columns/rows were dropped.
2. **Labels Options** group — **Title** and the **X / Y / Z axis labels**, all
   optional (empty axes take the column names).
3. **Chart Options** group, from top to bottom:
   - **Chart type** and **Resolution (dpi)**, centered on the first line of
     the group. Only **3D** is a choice of dimension: the checkbox in the
     title of the **Z values** list adds the Z axis (and leaves *Scatter* as
     the only type); everything else comes from the column roles.
   - **Select Columns** — X lists *all* columns, Y only the numeric ones
     (several can be picked) and Z (3D) the numeric ones. The order in which
     you select the columns is the order used in the chart (Sankey stages,
     series, bars, boxes…), unless a *Sort* imposes the order by value.
     The **Interpretation** line under the lists shows, live, the role of
     each selected column — or why the selection is invalid.
   - The chart **options** (one line below the interpretation, depending on
     the type: bar width / sort / Top N / Statistic, line width / marker size,
     point size / opacity, box and violin settings, heatmap normalization,
     histogram bins, KDE bandwidth, Sankey orientation / sort / Top N, Chord
     settings…; plus **Samples**, which draws N random rows).
   - **Statistic** (Bar, Line, Area): *Single Value*, *Mean ± SD*, *Median ±
     IQR* or *Mode*. In the Bar, the SD (or Q1–Q3 for the median) is drawn on
     top of each bar (and as an error bar on each point of the Line) and, with
     *Label mark*, written next to it. It is
     set to *Single Value* automatically when every category occurs once
     (otherwise *Mean ± SD*) until you pick one yourself.
   - At the bottom, centered, a column of checkboxes, each with its box on the
     right: **Trend line** (the type of fit, with the equation + R² in the
     legend), **Legend** (its position) and **Label mark** (a spinbox, labelled
     *Decimals*, with the decimal places — 0 to 10, default 2 — of the values
     written in the chart). To the right of that column, stacked, the
     **Colors**: mode (single color or palette), the named palette and
     *Pick color*.
4. **Generate chart** opens the result in a separate window (matplotlib's
   Qt canvas + toolbar), from which it can be exported as
   PNG/JPG/TIFF/PDF/EPS/SVG at the chosen DPI. If the selection is invalid,
   or the chart would be unreadable (too many bars, series or boxes), a
   standard message says what to change; if a selected column would not be
   used by the chart, you are asked before it is ignored.

### Column roles

| Chart | Numeric X | Categorical X | Y | Y empty |
|---|---|---|---|---|
| Bar, Line, Area (S/O) | axis (a repeated X is summarized by *Statistic* in the Bar) | categories on the axis, summarized by *Statistic*; other categorical columns become colors | values | count of the categories |
| Scatter | axis | categories on the axis; other categorical columns become colors | values (every instance is drawn) | count of the categories |
| Box Plot, Violin | not used (you are asked) | groups (several columns = combined groups, up to 30) | values (required) | the numeric X columns are the values |
| Histogram, Density | not used (you are asked) | one curve per category | values | the numeric X columns are the values |
| Heatmap | not used (you are asked) | not used (you are asked) | values (matrix) | the numeric X columns are the values |
| Sankey, Sankey Chord | stage | stage | optional weight (one column) | count of rows |
| 3D Scatter | the X axis (exactly one) | colors the points | Y axis (one) | — (Z axis: one) |

A selection that the table above does not allow (for example a numeric X
with an empty Y in a Bar, or two numeric columns in X of a Line) is not
plotted: the message explains the role of each column. If the file has a
`Class`/`Classes`/`Group`/`Groups` column, a Scatter with a single Y series
and no categorical X colors and labels points by that column
automatically (the Interpretation line says so).

---

## Data loading

[`load_xy_table`](GraphGenerator.py) reads CSV (auto-detects `pt-BR`
`;`-separated, comma-decimal files and converts them to clean `en-US` CSV)
and XLSX/XLS (via `openpyxl`). Blank texts count as empty values, and
completely empty columns and rows are dropped. Column classification
([`column_is_numeric`](graph_core.py)) treats a column as numeric when at
least half of its *filled* values parse as a number (comma or dot decimal) —
empty values do not count against it; everything else (text, `True`/`False`,
dates) is categorical.

---

## Project layout

```
GraphGenerator.py    app: bootstrap, data loading, Qt UI (GraphGeneratorUI), chart window
graph_core.py         Qt-free core: column roles (resolve_roles / execute_plan) and
                      every matplotlib plotter
versao.py             single source of truth for the version
i18n.py                PT/EN strings for the header and form — t(key, lang)
preferencias.py       ~/.config/graphgenerator/config.json (language, theme)
estilo.py              light/dark palettes + class-based QSS
Midia/
  GraphGenerator_Icon.png   app icon (header, window, Menu/Desktop shortcut)
Test/
  test_papeis.py                  core tests: the role table (12 charts x selections), limits, labels
  test_ui.py                      interface tests (PySide6, offscreen)
installer/                        scripts that BUILD the installer (not the installer itself)
  build_deb.sh, linux/            Linux .deb packaging (linux/graphgenerator-setup builds the venv)
  VERSIONING.md                   MAJOR/MINOR/PATCH rules + changelog sync
GraphGenerator.deb                ready-to-use Linux installer (built by installer/build_deb.sh)
requirements.txt                  pip dependencies for running from source
```

Language and theme are saved to `~/.config/graphgenerator/config.json` and
restored on the next launch. Set `GRAPHGENERATOR_CONFIG_DIR` to use an
isolated config (handy for testing); set `QT_QPA_PLATFORM=offscreen` to run
headless.

### Tests

```bash
GraphGenerator/bin/python Test/test_papeis.py     # core: roles, limits, labels (no Qt)
GraphGenerator/bin/python Test/test_ui.py         # interface (offscreen Qt)
```

(or use any Python with the dependencies of `requirements.txt` installed).
`test_papeis.py` holds the table of expected results — the specification of
the column roles; change a rule there on purpose when the behavior changes.

---

## License

GraphGenerator is free software licensed under the **GNU General Public
License v3.0 or later** (GPL-3.0-or-later). See [`LICENSE`](LICENSE) for the
full text.

Copyright © 2026 Moisés Maia Neto &lt;moimaian@gmail.com&gt;

This program is distributed in the hope that it will be useful, but WITHOUT
ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS
FOR A PARTICULAR PURPOSE.
