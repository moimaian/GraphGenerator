#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
#
# CODRUG – Computational Drug Discovery Platform
# Copyright (C) 2024–2026 Moisés Maia
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.

# =================================================================================================
# BOOTSTRAP GraphGenerator (stdlib-only)
# - Cria/usa venv "GraphGenerator" com Python 3.10.x (preferência: 3.10.12)
# - Instala dependências necessárias no venv (interface em PySide6/Qt6)
# - Cria atalhos (Menu + Desktop) usando GraphGenerator.png como ícone
# - Reexecuta o script dentro do venv
# - Exibe splash screen (2s) antes de abrir a UI
# =================================================================================================

import os
import sys
import subprocess
import shutil
import platform
import time
import csv
import re

# ---------------------------------------------
# Configurações do bootstrap
# ---------------------------------------------
APP_NAME = "GraphGenerator"
VENV_DIRNAME = "GraphGenerator"
MIDIA_DIRNAME = "Midia"
ICON_FILENAME = "GraphGenerator_Icon.png"

# Dependências mínimas do GraphGenerator
REQUIRED_PIP = [
    "pip>=23.2",
    "setuptools>=65",
    "wheel>=0.41",
    "numpy",
    "pandas",
    "matplotlib",
    "PySide6",
    "openpyxl",
    "seaborn",
]

# ---------------------------------------------
# Utilitários stdlib-only
# ---------------------------------------------
def _is_windows() -> bool:
    return os.name == "nt" or platform.system().lower().startswith("win")

def _is_linux() -> bool:
    return platform.system().lower() == "linux"

def _script_dir() -> str:
    return os.path.dirname(os.path.abspath(__file__))

def _venv_paths(venv_dir: str):
    if _is_windows():
        py = os.path.join(venv_dir, "Scripts", "python.exe")
        pip = os.path.join(venv_dir, "Scripts", "pip.exe")
    else:
        py = os.path.join(venv_dir, "bin", "python3")
        pip = os.path.join(venv_dir, "bin", "pip")
    return py, pip

def _running_inside_venv() -> bool:
    # sys.prefix != sys.base_prefix é o teste mais robusto para venv
    return getattr(sys, "base_prefix", sys.prefix) != sys.prefix

def _python_version_tuple(exe: str) -> tuple[int, int, int] | None:
    try:
        out = subprocess.check_output([exe, "-c", "import sys; print('%d.%d.%d'%sys.version_info[:3])"], text=True).strip()
        parts = out.split(".")
        return int(parts[0]), int(parts[1]), int(parts[2])
    except Exception:
        return None

def _pick_python_310() -> list[str] | None:
    if _is_windows():
        # Preferência: py launcher com 3.10
        if shutil.which("py"):
            # Testa se py -3.10 funciona
            try:
                subprocess.check_output(["py", "-3.10", "-c", "import sys; print(sys.version_info[:2])"], text=True)
                return ["py", "-3.10"]
            except Exception:
                pass

        # fallback: python no PATH (checa se é 3.10)
        if shutil.which("python"):
            ver = _python_version_tuple("python")
            if ver and ver[0] == 3 and ver[1] == 10:
                return ["python"]
        return None

    # Linux
    if shutil.which("python3.10"):
        return ["python3.10"]

    # fallback: python3 (checa se é 3.10)
    if shutil.which("python3"):
        ver = _python_version_tuple("python3")
        if ver and ver[0] == 3 and ver[1] == 10:
            return ["python3"]

    return None

def _ensure_venv(venv_dir: str) -> tuple[bool, str, str, str]:
    venv_python, venv_pip = _venv_paths(venv_dir)
    if os.path.exists(venv_python) and os.path.exists(venv_pip):
        return True, venv_dir, venv_python, venv_pip

    py_cmd = _pick_python_310()
    if not py_cmd:
        # Sem python 3.10 detectável
        return False, venv_dir, venv_python, venv_pip

    try:
        os.makedirs(venv_dir, exist_ok=True)
        # Cria o venv
        subprocess.check_call(py_cmd + ["-m", "venv", venv_dir])
        # pip upgrade básico
        subprocess.check_call([venv_python, "-m", "pip", "install", "--upgrade", "pip", "setuptools", "wheel"])
        return True, venv_dir, venv_python, venv_pip
    except Exception:
        return False, venv_dir, venv_python, venv_pip

def _pip_install(venv_python: str, packages: list[str]) -> bool:
    try:
        subprocess.check_call([venv_python, "-m", "pip", "install", "--upgrade"] + packages)
        return True
    except Exception:
        return False

def _create_shortcuts_linux(script_path: str, icon_path: str, venv_python: str):
    home = os.path.expanduser("~")
    apps_dir = os.path.join(home, ".local", "share", "applications")
    desk_dir = os.path.join(home, "Desktop")
    os.makedirs(apps_dir, exist_ok=True)
    os.makedirs(desk_dir, exist_ok=True)

    desktop_entry = f"""[Desktop Entry]
Type=Application
Name=Graph Generator
Comment=Generate charts from CSV/XLSX
Exec="{venv_python}" "{script_path}"
Icon={icon_path}
Terminal=false
Categories=Science;Education;Utility;
StartupNotify=true
"""

    menu_file = os.path.join(apps_dir, "graphgenerator.desktop")
    desk_file = os.path.join(desk_dir, "graphgenerator.desktop")

    for p in (menu_file, desk_file):
        try:
            with open(p, "w", encoding="utf-8") as f:
                f.write(desktop_entry)
            # Torna executável
            try:
                os.chmod(p, 0o755)
            except Exception:
                pass
        except Exception:
            pass

def _create_shortcuts_windows(script_path: str, icon_path: str, venv_python: str):
    # Caminhos
    desktop = os.path.join(os.path.expanduser("~"), "Desktop")
    start_menu = os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs")
    os.makedirs(desktop, exist_ok=True)
    os.makedirs(start_menu, exist_ok=True)

    lnk_desktop = os.path.join(desktop, "Graph Generator.lnk")
    lnk_menu = os.path.join(start_menu, "Graph Generator.lnk")

    # Observação: ícone ideal em Windows é .ico, mas vamos tentar usar o .png mesmo.
    # Alguns sistemas aceitam; se não aceitar, o atalho continua funcionando sem ícone correto.
    ps = r"""
param(
  [string]$LnkPath,
  [string]$TargetPath,
  [string]$Arguments,
  [string]$IconLocation,
  [string]$WorkingDirectory
)
$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut($LnkPath)
$Shortcut.TargetPath = $TargetPath
$Shortcut.Arguments = $Arguments
$Shortcut.WorkingDirectory = $WorkingDirectory
if (Test-Path $IconLocation) { $Shortcut.IconLocation = $IconLocation }
$Shortcut.Save()
"""
    # Argumentos do script
    args = f"\"{script_path}\""
    workdir = os.path.dirname(script_path)

    for lnk in (lnk_desktop, lnk_menu):
        try:
            subprocess.check_call([
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy", "Bypass",
                "-Command", ps,
                "-LnkPath", lnk,
                "-TargetPath", venv_python,
                "-Arguments", args,
                "-IconLocation", icon_path,
                "-WorkingDirectory", workdir
            ])
        except Exception:
            pass

def _maybe_create_shortcuts(script_path: str, icon_path: str, venv_python: str):
    if _is_linux():
        _create_shortcuts_linux(script_path, icon_path, venv_python)
    elif _is_windows():
        _create_shortcuts_windows(script_path, icon_path, venv_python)

def _reexec_in_venv(venv_python: str):
    # Evita loop
    if os.environ.get("GRAPHGENERATOR_BOOTSTRAP") == "1":
        return

    env = os.environ.copy()
    env["GRAPHGENERATOR_BOOTSTRAP"] = "1"

    # Reexecuta usando o python do venv
    subprocess.Popen([venv_python, os.path.abspath(__file__)] + sys.argv[1:], env=env)
    raise SystemExit(0)

def _bootstrap():
    script_path = os.path.abspath(__file__)
    base_dir = _script_dir()
    venv_dir = os.path.join(base_dir, VENV_DIRNAME)

    # Caminho do ícone (dentro da pasta Midia, no mesmo diretório do script)
    icon_path = os.path.join(base_dir, MIDIA_DIRNAME, ICON_FILENAME)

    # Se já estiver no venv, apenas continua
    if _running_inside_venv():
        # Mesmo dentro do venv, tentamos criar atalhos uma vez
        # (não é crítico se falhar)
        venv_python, _ = _venv_paths(venv_dir)
        if os.path.exists(venv_python):
            _maybe_create_shortcuts(script_path, icon_path, venv_python)
        return

    ok, _, venv_python, _venv_pip = _ensure_venv(venv_dir)
    if not ok:
        # Sem python 3.10 detectável ou erro na criação do venv.
        # Aqui optamos por seguir com o python atual (para não “matar” a execução).
        # Você pode trocar para abortar, se preferir.
        return

    # Instala libs no venv
    _pip_install(venv_python, REQUIRED_PIP)

    # Cria atalhos
    _maybe_create_shortcuts(script_path, icon_path, venv_python)

    # Reexecuta no venv
    _reexec_in_venv(venv_python)

_bootstrap()

def _run_with_splash(_main_callable):
    try:
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QPixmap, QRegion
        from PySide6.QtWidgets import QApplication, QSplashScreen, QProgressBar
    except Exception:
        # Se PySide6 falhar por algum motivo, apenas roda o main normal.
        _main_callable()
        return

    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)

    base_dir = _script_dir()
    icon_path = os.path.join(base_dir, MIDIA_DIRNAME, ICON_FILENAME)

    pix = QPixmap(icon_path) if os.path.exists(icon_path) else QPixmap()

    splash = QSplashScreen(pix)
    splash.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
    extra_h = 70  # espaço reservado para a barra e margem

    if not pix.isNull():
        w = max(pix.width(), 260)
        h = max(pix.height() + extra_h, 260)
    else:
        w, h = 500, 350

    splash.resize(w, h)

    # Força forma retangular (evita que PNG com transparência "recorte" a barra)
    splash.setMask(QRegion(splash.rect()))

    splash.show()
    app.processEvents()

    # Barra de progresso
    bar = QProgressBar(splash)
    bar.setStyleSheet("""
QProgressBar {
    border: 1px solid #888;
    border-radius: 8px;
    background-color: #f0f0f0;
    text-align: center;
    font-weight: bold;
}
QProgressBar::chunk {
    background-color: #5DADE2;
    border-radius: 8px;
}
""")
    bar.setRange(0, 100)
    bar.setValue(0)
    bar.setTextVisible(True)
    bar.setFixedHeight(20)

    # Centraliza a barra horizontalmente
    bar_width = int(w)
    bar.setFixedWidth(bar_width)
    x_pos = int((w - bar_width) / 2)

    # Posiciona a barra na faixa inferior (sem sobrepor o ícone)
    y_pos = h - bar.height() - 20
    bar.move(x_pos, y_pos)

    # Garante que a barra esteja visível e "por cima"
    bar.show()
    bar.raise_()
    app.processEvents()

    # Atualiza barra por ~2s SEM iniciar app.exec()
    duration_ms = 2000
    step_ms = 50
    steps = max(1, duration_ms // step_ms)

    for i in range(steps + 1):
        bar.setValue(int(100 * i / steps))
        app.processEvents()
        time.sleep(step_ms / 1000.0)

    splash.close()
    app.processEvents()

    # Agora roda a aplicação normal (que iniciará o event loop apenas uma vez)
    _main_callable()


# ==========================================================================================================================================
# ====================================================== IMPORTING LIBRARY =================================================================
# ==========================================================================================================================================

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("QtAgg")
import matplotlib.pyplot as plt
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QIntValidator, QColor, QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QComboBox, QLineEdit, QPushButton, QFileDialog,
    QCheckBox, QMessageBox, QGroupBox, QColorDialog, QFrame,
    QMainWindow,
    QDialog, QTableWidget, QTableWidgetItem,
    QListWidget, QAbstractItemView, QSizePolicy,
    QSpinBox, QDoubleSpinBox, QAbstractSpinBox
)
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qtagg import NavigationToolbar2QT as NavigationToolbar

# Núcleo de plotagem (sem Qt): papéis das colunas, planos e todos os plotters (ver graph_core.py)
import graph_core as gc

# Módulos irmãos deste script (mesma pasta): versionamento, idioma (PT/EN),
# preferências persistidas (idioma/tema) e o tema claro/escuro — mesmo
# esquema usado no SolarCalc (ver bin/versao.py, bin/i18n.py,
# bin/preferencias.py e ui/estilo.py naquele projeto).
import i18n
import preferencias
import versao
from estilo import add_css_class, aplicar_tema

# ==========================================================================================================================================
# ====================================================== HELPERS METHODS ===================================================================
# ==========================================================================================================================================
def _warn(parent, title, msg):
    QMessageBox.warning(parent, title, msg)

def ensure_openpyxl(parent=None) -> bool:
    """
    Check whether openpyxl is installed.
    If not, ask the user if they want to install it now.
    Returns True if openpyxl is available at the end.
    """
    try:
        import openpyxl
        return True
    except ImportError:
        reply = QMessageBox.question(
            parent,
            "Missing dependency",
            "To open XLSX files you must install the 'openpyxl' library.\n\n"
            "Do you want to install it now?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes
        )

        if reply == QMessageBox.StandardButton.Yes:
            try:
                subprocess.check_call([sys.executable, "-m", "pip", "install", "openpyxl"])
                QMessageBox.information(
                    parent,
                    "Installed",
                    "openpyxl was installed successfully.\n\nPlease try loading the XLSX file again."
                )
                return True
            except Exception as e:
                QMessageBox.critical(
                    parent,
                    "Installation error",
                    f"Failed to install openpyxl.\n\n{e}"
                )
                return False
        else:
            QMessageBox.warning(
                parent,
                "Cancelled",
                "XLSX files cannot be opened without openpyxl."
            )
            return False



# Detecta números pt-BR típicos: 3.456,42 | 14000,32 | 53.000,00 | 12,3 | 10
_PTBR_NUM_RE = re.compile(r"^[\+\-]?\d{1,3}(\.\d{3})*(,\d+)?$|^[\+\-]?\d+(,\d+)?$")

def _ptbr_num_to_enus_clean(text: str) -> str:
    """
    Converte número pt-BR para en-US LIMPO (sem separador de milhar):
    - "3.456,42" -> "3456.42"
    - "53.000,00" -> "53000.00"
    - "14000,32"  -> "14000.32"
    """
    t = (text or "").strip()
    if not t:
        return t

    if not _PTBR_NUM_RE.match(t):
        return t

    sign = ""
    if t[0] in "+-":
        sign = t[0]
        t = t[1:]

    if "," in t:
        int_part, dec_part = t.split(",", 1)
    else:
        int_part, dec_part = t, None

    # remove separador de milhar pt-BR
    int_digits = int_part.replace(".", "")

    if dec_part is not None:
        return f"{sign}{int_digits}.{dec_part}"
    return f"{sign}{int_digits}"

def _looks_like_ptbr_semicolon_csv(path: str, sample_lines: int = 25) -> bool:
    """
    Heurística rápida: ';' + sinais de decimal vírgula (e possivelmente milhar '.').
    """
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            lines = [f.readline() for _ in range(sample_lines)]
    except Exception:
        return False

    if not any(";" in ln for ln in lines):
        return False

    # ex: 3.456,42  OU  14000,32
    ptbr_hint = re.compile(r"\d{1,3}(\.\d{3})+,\d+|\d+,\d+")
    return any(ptbr_hint.search(ln) for ln in lines)

def convert_ptbr_csv_to_enus_clean_csv(input_csv: str, output_csv: str | None = None) -> str:
    """
    Converte CSV pt-BR (delimiter=';') para en-US limpo (delimiter=',', decimal='.')
    - Sem separador de milhar
    - Sem aspas (quote_none) e com escapechar para segurança mínima
    """
    if output_csv is None:
        base, _ = os.path.splitext(input_csv)
        output_csv = base + "_enUS.csv"

    with open(input_csv, "r", encoding="utf-8", errors="replace", newline="") as f_in, \
         open(output_csv, "w", encoding="utf-8", newline="") as f_out:

        reader = csv.reader(f_in, delimiter=";")

        # QUOTE_NONE evita aspas; se aparecer vírgula em texto, ela será escapada com "\"
        writer = csv.writer(
            f_out,
            delimiter=",",
            quoting=csv.QUOTE_NONE,
            escapechar="\\"
        )

        for row in reader:
            new_row = [_ptbr_num_to_enus_clean(cell) for cell in row]
            writer.writerow(new_row)

    return output_csv

def load_xy_table(path: str, parent=None) -> pd.DataFrame:
    ext = os.path.splitext(path)[1].lower()

    if ext == ".csv":
        # 0) Se parecer CSV pt-BR com ';' e decimal ',', converte para en-US limpo
        csv_to_load = path
        if _looks_like_ptbr_semicolon_csv(path):
            try:
                csv_to_load = convert_ptbr_csv_to_enus_clean_csv(path)
            except Exception:
                # se a conversão falhar, cai no seu fluxo antigo
                csv_to_load = path

        # 1) tenta ler normal (en-US)
        try:
            df = pd.read_csv(csv_to_load, sep=",", engine="python")
            if df.shape[1] == 1:
                raise ValueError("CSV seems to have a single column (separator mismatch).")
            return df
        except Exception:
            pass

        # 2) fallback: tenta inferir separador automaticamente
        try:
            df = pd.read_csv(path, sep=None, engine="python")
            if df.shape[1] == 1:
                raise ValueError("sep inference likely failed (single column)")
            return df
        except Exception:
            pass

        # 3) fallback: padrão pt-BR comum (sem converter arquivo)
        try:
            return pd.read_csv(path, sep=";", decimal=",", thousands=".", engine="python")
        except Exception:
            pass

        # 4) último fallback
        return pd.read_csv(path, sep=",", engine="python")

    elif ext in (".xlsx", ".xls"):
        if not ensure_openpyxl(parent):
            raise RuntimeError("openpyxl not available")

        # 1) Try default header
        df = pd.read_excel(path, engine="openpyxl")

        # If the XLSX first row is data (not header), pandas may create numeric column names
        # In this case, read without header.
        if any(isinstance(c, (int, float, np.integer, np.floating)) for c in df.columns):
            df = pd.read_excel(path, engine="openpyxl", header=None)
            if df.shape[1] >= 2:
                df = df.rename(columns={0: "X", 1: "Y"})
    else:
        raise ValueError("Unsupported format. Please use CSV or XLSX.")

    if df is None or df.empty:
        raise ValueError("Empty or invalid file.")

    df = df.dropna(axis=1, how="all")
    df = df.dropna(axis=0, how="all")

    if df.empty:
        raise ValueError("No valid data found in the file.")

    return df

# ==========================================================================================================================================
# ====================================================== PLOT METHODS ======================================================================
# ==========================================================================================================================================

class DpiNavigationToolbar(NavigationToolbar):
    def __init__(self, canvas, parent=None, dpi=300):
        self._export_dpi = int(dpi)
        super().__init__(canvas, parent)

    def set_export_dpi(self, dpi: int):
        self._export_dpi = int(dpi)

    def save_figure(self, *args):
        # diálogo igual ao toolbar, mas com dpi garantido
        filetypes = (
            "PNG (*.png);;JPG (*.jpg);;TIFF (*.tiff);;PDF (*.pdf);;EPS (*.eps);;SVG (*.svg);;All files (*.*)"
        )
        path, _ = QFileDialog.getSaveFileName(self.parent(), "Save chart", "chart.png", filetypes)
        if not path:
            return

        ext = os.path.splitext(path)[1].lower().replace(".", "")
        if ext not in ("png", "jpg", "tiff", "pdf", "eps", "svg"):
            # se o usuário não colocou extensão, assume svg (vetorial)
            path = path + ".svg"
            ext = "svg"

        try:
            # dpi só importa para raster
            dpi = self._export_dpi if ext in ("png", "jpg", "tiff") else None
            self.canvas.figure.savefig(path, dpi=dpi)
            QMessageBox.information(self.parent(), "Saved", f"File saved to:\n{path}")
        except Exception as e:
            QMessageBox.critical(self.parent(), "Save error", str(e))

class PlotViewer(QMainWindow):
    def __init__(self, fig, dpi=300, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Chart Preview")
        self.resize(1000, 650)

        self.fig = fig
        self.dpi = int(dpi)

        self.canvas = FigureCanvas(self.fig)
        self.setCentralWidget(self.canvas)

        # Toolbar customizado (salva com dpi correto)
        self.nav = DpiNavigationToolbar(self.canvas, self, dpi=self.dpi)
        self.addToolBar(self.nav)

        self._update_info()

    def _update_info(self):
        w_in = float(self.fig.get_figwidth())
        h_in = float(self.fig.get_figheight())
        w_px = int(round(w_in * self.dpi))
        h_px = int(round(h_in * self.dpi))
        self.statusBar().showMessage(f"DPI = {self.dpi}  /  Resolution = {w_px} x {h_px} px")

    def save_as(self, ext: str):
        suggested = f"chart.{ext}"
        path, _ = QFileDialog.getSaveFileName(
            self,
            f"Save as {ext.upper()}",
            suggested,
            f"{ext.upper()} (*.{ext})"
        )
        if not path:
            return
        if not path.lower().endswith(f".{ext}"):
            path += f".{ext}"

        try:
            self.fig.savefig(path, dpi=self.dpi if ext in ("png", "jpg", "tiff") else None)
            QMessageBox.information(self, "Saved", f"File saved to:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "Save error", str(e))

    def save_as_dialog(self):
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save chart",
            "chart.png",
            "PNG (*.png);;SVG (*.svg);;TIFF (*.tiff);;JPG (*.jpg)"
        )
        if not path:
            return

        ext = os.path.splitext(path)[1].lower().replace(".", "")
        if ext not in ("png", "svg", "tiff", "jpg"):
            QMessageBox.warning(self, "Warning", "Please choose a valid format: png, svg, tiff, or jpg.")
            return

        try:
            self.fig.savefig(path, dpi=self.dpi if ext in ("png", "jpg", "tiff") else None)
            QMessageBox.information(self, "Saved", f"File saved to:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "Save error", str(e))

# ==========================================================================================================================================
# ====================================================== MAIN CLASS ========================================================================
# ==========================================================================================================================================
class CollapsibleGroupBox(QGroupBox):
    """QGroupBox que colapsa/expande ao clicar no título (mesmo comportamento dos grupos do CODRUG). Ao colapsar,
    esconde só os widgets FILHOS DIRETOS do grupo (os aninhados somem junto, com o próprio estado de visibilidade
    preservado) e fixa a altura na do título; ao expandir, reexibe apenas os que estavam visíveis antes e restaura a
    altura mínima/máxima original. Uma seta (▾ / ▸) no título indica o estado; title() devolve o texto sem a seta."""

    _ARROW_OPEN = "\u25BE "
    _ARROW_CLOSED = "\u25B8 "
    userToggled = Signal(bool)      # só quando o USUÁRIO clica no título; o argumento é o novo estado "collapsed"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._collapsed = False
        self._base_title = QGroupBox.title(self)
        self._restore_visible = []
        self._restore_min_h = 0
        self._restore_max_h = 16777215
        self._refresh_title()

    def setTitle(self, title):
        self._base_title = str(title or "")
        self._refresh_title()

    def title(self):
        return self._base_title

    def _refresh_title(self):
        if not self._base_title:
            QGroupBox.setTitle(self, "")
            return
        QGroupBox.setTitle(self, (self._ARROW_CLOSED if self._collapsed else self._ARROW_OPEN) + self._base_title)

    def is_collapsed(self):
        return self._collapsed

    def _direct_child_widgets(self):
        return [c for c in self.children() if isinstance(c, QWidget) and not c.isWindow()]

    def _collapsed_height(self):
        return max(28, self.fontMetrics().height() + 14)

    def set_collapsed(self, collapsed):
        collapsed = bool(collapsed) and bool(self._base_title)
        if collapsed == self._collapsed:
            return
        if collapsed:
            children = self._direct_child_widgets()
            self._restore_visible = [
                w for w in children
                if not (w.isHidden() and w.testAttribute(Qt.WidgetAttribute.WA_WState_ExplicitShowHide))
            ]
            self._restore_min_h = self.minimumHeight()
            self._restore_max_h = self.maximumHeight()
            for w in children:
                w.setVisible(False)
            self._collapsed = True
            self.setFixedHeight(self._collapsed_height())
        else:
            self._collapsed = False
            self.setMinimumHeight(self._restore_min_h)
            self.setMaximumHeight(self._restore_max_h)
            for w in self._restore_visible:
                w.setVisible(True)
            self._restore_visible = []
        self._refresh_title()
        self.updateGeometry()

    def mousePressEvent(self, event):
        if (event.button() == Qt.MouseButton.LeftButton and self._base_title
                and event.position().y() <= self._collapsed_height()):
            self.set_collapsed(not self._collapsed)
            event.accept()
            self.userToggled.emit(self._collapsed)
            return
        super().mousePressEvent(event)


class GraphGeneratorUI(QWidget):
    DF_BOX_WIDTH = 600              # largura da caixa com o nome do arquivo selecionado (igual à do CODRUG)
    DF_DIMS_COLOR = "#4AA3DF"       # azul do texto com as dimensões da tabela
    NOTE_COLOR = "#E67E22"          # laranja: seleção inválida / papel ignorado

    def __init__(self):
        super().__init__()
        self.resize(1100, 940)

        self._idioma = preferencias.idioma_atual
        self._tema_escuro = preferencias.tema_escuro_ativo

        self.file_path = ""
        self.single_color = None  # hex string: "#RRGGBB"

        # tabela lida do arquivo (já limpa) e tabela em uso (a mesma ou a sua transposta)
        self._df_raw = None
        self._last_df = None
        self._dropped = ([], 0)     # (colunas, nº de linhas) removidas por estarem totalmente vazias
        self._all_cols, self._numeric_cols, self._numeric_set = [], [], set()
        self._sel_order = {}        # QListWidget -> colunas na ordem em que foram selecionadas
        self._restoring = False

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self._construir_cabecalho(root)
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        root.addWidget(sep)

        body = QVBoxLayout()
        body.setContentsMargins(14, 12, 14, 8)
        body.setSpacing(10)
        root.addLayout(body)

        # =============================================== USER INTERFACE ==================================================================

        # 1) Arquivo: botão, caixa com o nome, dimensões da tabela (azul) e Transpose - acima dos grupos
        file_row = QHBoxLayout()
        file_row.setContentsMargins(0, 0, 0, 0)
        file_row.addStretch(1)
        self.btn_attach = QPushButton()
        self.btn_attach.setFixedWidth(200)
        self.btn_attach.clicked.connect(self.attach_file)
        file_row.addWidget(self.btn_attach)
        self.le_file = QLineEdit()
        self.le_file.setReadOnly(True)
        self.le_file.setFixedWidth(self.DF_BOX_WIDTH)      # mesma largura da caixa do nome do dataframe no CODRUG
        file_row.addWidget(self.le_file)
        self.lbl_dims = QLabel()
        self.lbl_dims.setStyleSheet(f"color: {self.DF_DIMS_COLOR}; font-size: 10px; font-weight: bold;")
        self.lbl_dims.setMinimumWidth(80)
        file_row.addWidget(self.lbl_dims)
        self.ck_transpose = QCheckBox()
        self.ck_transpose.toggled.connect(self._on_transpose_toggled)
        file_row.addWidget(self.ck_transpose)
        file_row.addStretch(1)
        body.addLayout(file_row)
        self._dims = None           # (linhas, colunas) da tabela em uso

        # 2) Grupo "Labels Options" (colapsável): título e rótulos dos eixos
        self.grp_labels = CollapsibleGroupBox()
        lbl_grid = QGridLayout(self.grp_labels)
        self._lbl_titulo = QLabel(); lbl_grid.addWidget(self._lbl_titulo, 0, 0)
        self.le_title = QLineEdit(); lbl_grid.addWidget(self.le_title, 0, 1)
        self._lbl_rotulo_x = QLabel(); lbl_grid.addWidget(self._lbl_rotulo_x, 1, 0)
        self.le_xlabel = QLineEdit(); lbl_grid.addWidget(self.le_xlabel, 1, 1)
        self._lbl_rotulo_y = QLabel(); lbl_grid.addWidget(self._lbl_rotulo_y, 2, 0)
        self.le_ylabel = QLineEdit(); lbl_grid.addWidget(self.le_ylabel, 2, 1)
        self._lbl_rotulo_z = QLabel(); lbl_grid.addWidget(self._lbl_rotulo_z, 3, 0)
        self.le_zlabel = QLineEdit(); lbl_grid.addWidget(self.le_zlabel, 3, 1)
        lbl_grid.setColumnStretch(0, 0); lbl_grid.setColumnStretch(1, 1)
        lbl_grid.setColumnMinimumWidth(0, 130)
        body.addWidget(self.grp_labels)

        # 3) Grupo "Chart Options" (colapsável): 3D, colunas, interpretação, tipo e opções, tendência, legenda, cores
        self.grp_chart = CollapsibleGroupBox()
        chart_layout = QVBoxLayout(self.grp_chart)
        w_grid = QWidget()
        grid = QGridLayout(w_grid)
        grid.setContentsMargins(0, 0, 0, 0)
        chart_layout.addWidget(w_grid, 1)
        body.addWidget(self.grp_chart, 1)

        # 2) Dimensão: só o 3D é uma escolha (os papéis das colunas decidem o resto). O checkbox é o próprio
        #    título da lista Z ("[ ] Z values"): marcado, o Z entra em uso.
        self.ck_3d = QCheckBox()

        # 3) Seletores de colunas
        self._lbl_selecionar_colunas = QLabel()
        grid.addWidget(self._lbl_selecionar_colunas, 1, 0, 1, 1)
        self._lbl_x = QLabel()
        grid.addWidget(self._lbl_x, 0, 1, 1, 1, alignment=Qt.AlignmentFlag.AlignLeft)
        self.lw_x = QListWidget()
        grid.addWidget(self.lw_x, 1, 1, 1, 1)
        self._lbl_y = QLabel()
        grid.addWidget(self._lbl_y, 0, 2, 1, 1, alignment=Qt.AlignmentFlag.AlignLeft)
        self.lw_y = QListWidget()
        grid.addWidget(self.lw_y, 1, 2, 1, 1)
        grid.addWidget(self.ck_3d, 0, 3, 1, 1, alignment=Qt.AlignmentFlag.AlignLeft)
        self.lw_z = QListWidget()
        grid.addWidget(self.lw_z, 1, 3, 1, 1)
        for lw in (self.lw_x, self.lw_y, self.lw_z):
            lw.setMinimumHeight(150)
            lw.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
            lw.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
            self._sel_order[lw] = []
            lw.itemSelectionChanged.connect(self._on_selection_changed)
        grid.setColumnStretch(0, 1); grid.setColumnStretch(1, 2); grid.setColumnStretch(2, 2); grid.setColumnStretch(3, 2)
        self.lw_z.setEnabled(False)
        self.ck_3d.stateChanged.connect(self._on_dim_changed)

        # 4) Interpretação ao vivo da seleção (papel de cada coluna)
        self._lbl_interp_titulo = QLabel()
        grid.addWidget(self._lbl_interp_titulo, 2, 0, 1, 1, alignment=Qt.AlignmentFlag.AlignTop)
        self.lbl_interp = QLabel()
        self.lbl_interp.setWordWrap(True)
        self.lbl_interp.setMinimumHeight(34)
        grid.addWidget(self.lbl_interp, 2, 1, 1, 3)

        # 5) Tipo de gráfico + resolução: uma linha própria, centralizada, acima do grid das colunas (não depende
        #    das larguras das colunas dele); as opções do tipo vêm numa linha do grid, abaixo da interpretação
        self._lbl_tipo_grafico = QLabel()
        self.cb_plot = QComboBox()
        self.cb_plot.addItems(gc.CHART_TYPES_1D)
        self._lbl_resolucao = QLabel()
        self.le_dpi = QLineEdit("300")
        self.le_dpi.setValidator(QIntValidator(50, 2400, self))
        self.le_dpi.setMaximumWidth(120)
        w_top = QWidget()
        row_top = QHBoxLayout(w_top)
        row_top.setContentsMargins(0, 0, 0, 0); row_top.setSpacing(8)
        row_top.addStretch(1)
        row_top.addWidget(self._lbl_tipo_grafico, alignment=Qt.AlignmentFlag.AlignVCenter)
        row_top.addWidget(self.cb_plot, alignment=Qt.AlignmentFlag.AlignVCenter)
        row_top.addSpacing(30)
        row_top.addWidget(self._lbl_resolucao, alignment=Qt.AlignmentFlag.AlignVCenter)
        row_top.addWidget(self.le_dpi, alignment=Qt.AlignmentFlag.AlignVCenter)
        row_top.addStretch(1)
        chart_layout.insertWidget(0, w_top)        # acima do grid

        self._opt_widgets = {}
        for spec in gc.all_option_specs():
            key, kind, default = spec[0], spec[1], spec[2]
            if kind == "int":
                ed = QSpinBox(); ed.setRange(int(spec[3]), int(spec[4])); ed.setSingleStep(int(spec[5])); ed.setValue(int(default))
                ed.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.PlusMinus); ed.setFixedWidth(100)
            elif kind == "float":
                ed = QDoubleSpinBox(); ed.setRange(float(spec[3]), float(spec[4])); ed.setSingleStep(float(spec[5]))
                ed.setDecimals(2 if float(spec[5]) < 0.1 else 1); ed.setValue(float(default))
                ed.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.PlusMinus); ed.setFixedWidth(100)
            elif kind == "choice":
                ed = QComboBox(); ed.addItems(list(spec[3])); ed.setCurrentText(str(default)); ed.setFixedWidth(160)
            else:
                ed = QCheckBox(); ed.setChecked(bool(default))
            lbl = None if kind == "bool" else QLabel()
            self._opt_widgets[key] = (lbl, ed)
            if key == "bar_stat":           # qualquer troca que não seja a automática (blockSignals) é escolha do usuário
                ed.currentTextChanged.connect(lambda *_: setattr(self, "_stat_manual", True))
            if isinstance(ed, QComboBox):
                ed.currentTextChanged.connect(self._update_interpretation)
        self.w_options = QWidget()
        self.row_options = QHBoxLayout(self.w_options)
        self.row_options.setContentsMargins(0, 0, 0, 0)
        self.row_options.setSpacing(8)
        self.w_options.setMinimumHeight(34)
        grid.addWidget(self.w_options, 3, 0, 1, 4)

        # 6) Trend line, Legend, Label mark (coluna de checkboxes, cada um com a sua caixa à direita) e, ao lado,
        #    as cores (Colors + combo, paleta, Pick color), empilhadas. Bloco à parte do grid das colunas,
        #    centralizado na janela.
        self.ck_trend = QCheckBox()
        self.cb_trend = QComboBox()
        self.cb_trend.addItems([m for m in gc.TREND_MODES if m != "None"])
        self.cb_trend.setEnabled(False)                    # habilita ao marcar "Trend line"
        self.ck_trend.toggled.connect(self.cb_trend.setEnabled)

        self.ck_legend = QCheckBox()
        self.cb_legend_pos = QComboBox()
        self.cb_legend_pos.addItems(list(gc.LEGEND_POSITIONS))
        self.cb_legend_pos.setEnabled(False)
        self.ck_legend.toggled.connect(self.cb_legend_pos.setEnabled)

        self.ck_label = QCheckBox()
        # Casas decimais dos valores escritos por "Label mark" (spinbox + rótulo "Decimals" à direita dela)
        self.sp_label_decimals = QSpinBox()
        self.sp_label_decimals.setRange(0, 10)
        self.sp_label_decimals.setValue(2)
        self.sp_label_decimals.setFixedWidth(70)
        self.sp_label_decimals.setEnabled(False)
        self._lbl_casas = QLabel()
        self._lbl_casas.setEnabled(False)
        self.ck_label.toggled.connect(self.sp_label_decimals.setEnabled)
        self.ck_label.toggled.connect(self._lbl_casas.setEnabled)
        w_dec = QWidget()
        row_dec = QHBoxLayout(w_dec)
        row_dec.setContentsMargins(0, 0, 0, 0); row_dec.setSpacing(8)
        row_dec.addWidget(self.sp_label_decimals); row_dec.addWidget(self._lbl_casas); row_dec.addStretch(1)

        # Cores: combo de modo (Single color / Palette), combo de paletas e botão Pick color
        self._lbl_cores = QLabel()
        self.cb_colors = QComboBox()
        self.cb_colors.addItems([gc.COLOR_MODE_SINGLE, gc.COLOR_MODE_PALETTE])
        self.cb_colors.setCurrentText(gc.COLOR_MODE_PALETTE)
        self.btn_color = QPushButton()
        self.btn_color.clicked.connect(self.pick_single_color)
        self.cb_palette = QComboBox()
        self.cb_palette.addItems(gc.PALETTES)

        w_style = QWidget()
        row_style = QHBoxLayout(w_style)
        row_style.setContentsMargins(0, 0, 0, 0)
        sg = QGridLayout()
        sg.setHorizontalSpacing(8); sg.setVerticalSpacing(6)
        sg.addWidget(self.ck_trend, 0, 0);  sg.addWidget(self.cb_trend, 0, 1)
        sg.addWidget(self.ck_legend, 1, 0); sg.addWidget(self.cb_legend_pos, 1, 1)
        sg.addWidget(self.ck_label, 2, 0);  sg.addWidget(w_dec, 2, 1)
        sg.setColumnMinimumWidth(2, 36)                    # respiro entre as duas colunas
        sg.addWidget(self._lbl_cores, 0, 3, alignment=Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        sg.addWidget(self.cb_colors, 0, 4)
        sg.addWidget(self.cb_palette, 1, 4)
        sg.addWidget(self.btn_color, 2, 4)
        row_style.addStretch(1)
        row_style.addLayout(sg)
        row_style.addStretch(1)
        chart_layout.addWidget(w_style)                    # abaixo do grid, centralizado
        self.cb_colors.currentIndexChanged.connect(self._update_color_mode_ui)
        self._update_color_mode_ui()

        bottom = QHBoxLayout()
        bottom.setContentsMargins(14, 0, 14, 14)
        self.btn_generate = QPushButton()
        self.btn_generate.setStyleSheet("""
    QPushButton {
        background-color: #B7E4C7;   /* Verde pastel claro */
        color: #333333;              /* Cinza escuro */
        font-size: 12pt;
        font-weight: bold;
        border: 1px solid #222;
        border-radius: 4px;
    }
    QPushButton:hover {
        background-color: #74C69D;   /* Verde pastel médio ao passar o mouse */
        color: #000000;  /* Preto */
    }
    QPushButton:pressed {
        background-color: #40916C;   /* Verde pastel escuro ao clicar */
        color: #000000;  /* Preto */
    }
    """)
        self.btn_generate.setMinimumHeight(40)
        self.btn_generate.setFixedWidth(200)
        self.btn_generate.clicked.connect(self.generate_chart)
        bottom.addStretch(1)
        bottom.addWidget(self.btn_generate)
        bottom.addStretch(1)
        root.addLayout(bottom)

        self.cb_plot.currentTextChanged.connect(self._on_chart_changed)
        self._atualizar_textos()
        self._update_option_panel()
        self._update_interpretation()

    # --- Barra superior (ícone, versão, tema, idioma) -----------------------
    def _construir_cabecalho(self, root):
        cabecalho = QHBoxLayout()
        cabecalho.setContentsMargins(14, 10, 14, 10)
        cabecalho.setSpacing(10)
        root.addLayout(cabecalho)

        icon_path = os.path.join(_script_dir(), MIDIA_DIRNAME, ICON_FILENAME)
        pixmap = QPixmap(icon_path) if os.path.exists(icon_path) else QPixmap()
        if not pixmap.isNull():
            pixmap = pixmap.scaled(
                32, 32,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        icon_label = QLabel()
        icon_label.setPixmap(pixmap)
        icon_label.setFixedSize(32, 32)
        cabecalho.addWidget(icon_label)

        self._titulo_label = QLabel()
        add_css_class(self._titulo_label, "title-2")
        cabecalho.addWidget(self._titulo_label)

        self._versao_label = QLabel()
        add_css_class(self._versao_label, "versao-cabecalho")
        cabecalho.addWidget(self._versao_label)

        cabecalho.addStretch(1)

        self._toggle_tema = QCheckBox()
        self._toggle_tema.setCursor(Qt.CursorShape.PointingHandCursor)
        self._toggle_tema.setChecked(self._tema_escuro)
        self._toggle_tema.toggled.connect(self._on_toggle_tema)
        cabecalho.addWidget(self._toggle_tema)

        self._btn_pt = QPushButton("🇧🇷")
        add_css_class(self._btn_pt, "flat", "bandeira-btn")
        self._btn_pt.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_pt.clicked.connect(lambda: self._definir_idioma("pt"))
        cabecalho.addWidget(self._btn_pt)

        self._btn_en = QPushButton("🇬🇧")
        add_css_class(self._btn_en, "flat", "bandeira-btn")
        self._btn_en.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_en.clicked.connect(lambda: self._definir_idioma("en"))
        cabecalho.addWidget(self._btn_en)

    def _definir_idioma(self, idioma):
        if idioma == self._idioma:
            return
        self._idioma = idioma
        preferencias.definir_idioma(idioma)
        self._atualizar_textos()
        self._render_dims()
        self._update_interpretation()

    def _on_toggle_tema(self, ativo):
        self._tema_escuro = ativo
        preferencias.definir_tema_escuro(ativo)
        aplicar_tema(ativo)

    def _t(self, chave, **kw):
        return i18n.t(chave, self._idioma, **kw)

    def _atualizar_textos(self):
        t = self._t
        self.setWindowTitle(t("app_titulo"))
        self._titulo_label.setText(t("app_titulo"))
        self._versao_label.setText(t("app_versao", versao=versao.VERSAO))
        self._toggle_tema.setText(t("tema_escuro"))
        self._btn_pt.setToolTip(t("tooltip_bandeira_pt"))
        self._btn_en.setToolTip(t("tooltip_bandeira_en"))

        self.grp_labels.setTitle(t("grp_rotulos"))
        self.grp_chart.setTitle(t("grp_grafico"))
        self._lbl_titulo.setText(t("campo_titulo"))
        self.le_title.setPlaceholderText(t("opcional"))
        self.btn_attach.setText(t("botao_selecionar_arquivo"))
        self.ck_transpose.setText(t("plot_chk_transpose"))
        self.ck_transpose.setToolTip(t("plot_tip_transpose"))
        self.ck_3d.setToolTip(t("rl_tip_3d"))
        self._refresh_3d_tooltip()
        self._lbl_selecionar_colunas.setText(t("campo_selecionar_colunas"))
        self._lbl_x.setText(t("campo_x"))
        self._lbl_y.setText(t("campo_y"))
        self.ck_3d.setText(t("campo_z"))
        for lw in (self.lw_x, self.lw_y, self.lw_z):
            lw.setToolTip(t("rl_tip_lists"))
        self._lbl_interp_titulo.setText(t("rl_interp"))

        self._lbl_tipo_grafico.setText(t("campo_tipo_grafico"))
        self.cb_plot.setToolTip(t("rl_tip_chart_type"))
        self._lbl_resolucao.setText(t("campo_resolucao"))
        self.ck_trend.setText(t("check_tendencia"))
        self.ck_legend.setText(t("check_legenda"))
        self.ck_label.setText(t("check_rotulo"))
        self._lbl_casas.setText(t("campo_casas_decimais"))
        self.sp_label_decimals.setToolTip(t("plot_tip_label_decimals"))
        self._lbl_casas.setToolTip(t("plot_tip_label_decimals"))
        self.cb_legend_pos.setToolTip(t("plot_tip_legend_pos"))
        for key, (lbl, ed) in self._opt_widgets.items():
            tip = t(f"plot_opt_{key}_tip")
            ed.setToolTip(tip)
            if lbl is not None:
                lbl.setText(t(f"plot_opt_{key}"))
                lbl.setToolTip(tip)
            else:
                ed.setText(t(f"plot_opt_{key}"))
        samples = self._opt_widgets["samples"][1]
        samples.setSpecialValueText(t("plot_opt_samples_all"))

        self._lbl_cores.setText(t("campo_cores"))
        # o botão de cor mostra o hex escolhido (não é texto traduzível);
        # só usa o texto padrão enquanto nenhuma cor foi escolhida ainda.
        self._set_color_button_text()

        self._lbl_rotulo_x.setText(t("campo_rotulo_x"))
        self.le_xlabel.setPlaceholderText(t("opcional"))
        self._lbl_rotulo_y.setText(t("campo_rotulo_y"))
        self.le_ylabel.setPlaceholderText(t("opcional"))
        self._lbl_rotulo_z.setText(t("campo_rotulo_z"))
        self.le_zlabel.setPlaceholderText(t("opcional"))

        self.btn_generate.setText(t("botao_gerar"))

    def _set_color_button_text(self):
        if self.single_color:
            self.btn_color.setText(self._t("rl_btn_color_chosen", color=self.single_color))
        else:
            self.btn_color.setText(self._t("botao_escolher_cor"))

    # =============================================== METHODS FOR GUI =========================================================
    def _is_num(self, colname) -> bool:
        return colname in self._numeric_set

    def _refresh_3d_tooltip(self):
        n = len(self._numeric_cols)
        if self._last_df is not None and n < 3:
            self.ck_3d.setToolTip(self._t("plot_tip_dim_disabled", need=3, found=n))
        else:
            self.ck_3d.setToolTip(self._t("rl_tip_3d"))

    def _update_chart_type_options(self):
        """3D: só Scatter; nos demais, todos os tipos. Mantém o tipo atual quando continua válido."""
        options = gc.CHART_TYPES_3D if self.ck_3d.isChecked() else gc.CHART_TYPES_1D
        cur = self.cb_plot.currentText()
        self.cb_plot.blockSignals(True)
        self.cb_plot.clear()
        self.cb_plot.addItems(options)
        self.cb_plot.setCurrentText(cur if cur in options else options[0])
        self.cb_plot.blockSignals(False)
        self._update_option_panel()

    def _on_chart_changed(self, _text=""):
        self._update_option_panel()
        self._update_interpretation()

    def _update_option_panel(self):
        """Mostra, numa única linha centralizada abaixo do "Tipo de gráfico", as opções do tipo escolhido (catálogo
        gc.CHART_OPTIONS) mais "Samples", que vale para todos. As dos demais tipos ficam ocultas e guardam o valor."""
        row = self.row_options
        while row.count():
            row.takeAt(0)
        for lbl, ed in self._opt_widgets.values():
            for w_ in (lbl, ed):
                if w_ is not None:
                    w_.hide()
        row.addStretch(1)
        for n, key in enumerate(gc.chart_option_keys(self.cb_plot.currentText())):
            lbl, ed = self._opt_widgets[key]
            if n:
                row.addSpacing(14)
            if lbl is not None:
                row.addWidget(lbl, alignment=Qt.AlignmentFlag.AlignVCenter)
                lbl.show()
            row.addWidget(ed, alignment=Qt.AlignmentFlag.AlignVCenter)
            ed.show()
        row.addStretch(1)

    def _collect_options(self, chart):
        out = {}
        for key in gc.chart_option_keys(chart):
            ed = self._opt_widgets[key][1]
            if isinstance(ed, QCheckBox):
                out[key] = ed.isChecked()
            elif isinstance(ed, QComboBox):
                out[key] = ed.currentText()
            else:
                out[key] = ed.value()
        return out

    def _update_color_mode_ui(self):
        is_single = self.cb_colors.currentText().startswith("Single")
        self.btn_color.setEnabled(is_single)       # Single => habilita "Pick color"
        self.cb_palette.setEnabled(not is_single)  # Palette => habilita a paleta

    # ---- seleção de colunas (a ordem de seleção é a ordem no gráfico) ------------------------------------------------------
    def _sync_order(self, lw):
        sel = [lw.item(i).text() for i in range(lw.count()) if lw.item(i).isSelected()]
        keep = [c for c in self._sel_order.get(lw, []) if c in set(sel)]
        have = set(keep)
        self._sel_order[lw] = keep + [c for c in sel if c not in have]

    def _get_selected_columns(self, lw: QListWidget):
        """Colunas selecionadas em `lw`, na ORDEM EM QUE FORAM SELECIONADAS."""
        self._sync_order(lw)
        return list(self._sel_order[lw])

    def _on_selection_changed(self):
        lw = self.sender()
        if lw is not None:
            self._sync_order(lw)
        self._update_interpretation()

    def _refresh_column_lists(self):
        """X lista TODAS as colunas e Y só as numéricas (várias seleções); Z (só no 3D) as numéricas, uma por vez."""
        if self._last_df is None:
            return
        is_3d = self.ck_3d.isChecked()
        lists = (self.lw_x, self.lw_y, self.lw_z)
        for lw in lists:
            lw.blockSignals(True)
            lw.clear()
            self._sel_order[lw] = []
        self.lw_x.addItems(self._all_cols)
        self.lw_y.addItems(self._numeric_cols)
        self.lw_z.addItems(self._numeric_cols if is_3d else [])
        self.lw_x.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        mode_single = QAbstractItemView.SelectionMode.SingleSelection
        mode_multi = QAbstractItemView.SelectionMode.ExtendedSelection
        self.lw_y.setSelectionMode(mode_single if is_3d else mode_multi)
        self.lw_z.setSelectionMode(mode_single)
        self.lw_z.setEnabled(is_3d)
        for lw in lists:
            lw.blockSignals(False)

        # seleções padrão: 3D = 1ª numérica em X, 2ª em Y, 3ª em Z; senão, a 1ª coluna em X
        if is_3d and self._numeric_cols:
            self.lw_x.setCurrentRow(self._all_cols.index(self._numeric_cols[0]))
            if len(self._numeric_cols) > 1:
                self.lw_y.setCurrentRow(1)
            if len(self._numeric_cols) > 2:
                self.lw_z.setCurrentRow(2)
        elif self.lw_x.count() > 0:
            self.lw_x.setCurrentRow(0)
        for lw in lists:
            self._sync_order(lw)
        self._update_interpretation()

    def _on_dim_changed(self, _state=None):
        self._update_chart_type_options()
        self._refresh_column_lists()

    # ---- interpretação da seleção --------------------------------------------------------------------------------------------
    def _current_plan(self):
        """RolePlan da seleção atual (ou PlanError)."""
        chart = "Scatter" if self.ck_3d.isChecked() else self.cb_plot.currentText().strip()
        return gc.resolve_roles(
            chart, self._get_selected_columns(self.lw_x), self._get_selected_columns(self.lw_y),
            self._get_selected_columns(self.lw_z), self._is_num, dim3=self.ck_3d.isChecked(),
            auto_group=gc._find_group_column(self._last_df) if self._last_df is not None else None)

    def _format_error(self, err) -> str:
        p = dict(err.params)
        for k in ("what", "tip"):
            if k in p:
                p[k] = self._t(p[k])
        for k in ("n", "max"):
            if k in p and isinstance(p[k], int):
                p[k] = f"{p[k]:,}".replace(",", " ")
        return self._t(err.key, **p)

    def _summary_text(self, plan) -> str:
        parts = []
        for role, value in plan.summary:
            if role == "count":
                parts.append(f"{self._t('rl_role_count')} {value}")
            elif role == "stat":
                stat = self._opt_widgets["bar_stat"][1].currentText()
                parts.append(f"{self._t('rl_role_stat')} = {self._t('plot_ylabel_stat_' + gc.bar_stat_slug(stat))}")
            else:
                parts.append(f"{self._t('rl_role_' + role)} = {value}")
        return f"{plan.chart}: " + " · ".join(parts)

    def _auto_stat(self, plan):
        """Statistic padrão da seleção: "Single Value" quando cada categoria (ou valor de X) ocorre uma só vez, "Mean ± SD"
        quando alguma se repete. Vale só até o usuário escolher uma estatística; abrir outro arquivo volta ao automático."""
        ed = self._opt_widgets["bar_stat"][1]
        if getattr(self, "_stat_manual", False):
            return
        try:
            stat = gc.suggest_bar_stat(plan, self._last_df)
        except Exception:
            return
        if stat and ed.currentText() != stat:
            ed.blockSignals(True)
            ed.setCurrentText(stat)
            ed.blockSignals(False)

    def _update_interpretation(self, *_):
        if not hasattr(self, "lbl_interp"):
            return
        if self._last_df is None:
            self.lbl_interp.setText("")
            self.lbl_interp.setToolTip("")
            return
        try:
            plan = self._current_plan()
        except gc.PlanError as e:
            self.lbl_interp.setStyleSheet(f"color: {self.NOTE_COLOR};")
            self.lbl_interp.setText(self._format_error(e))
            self.lbl_interp.setToolTip("")
            return
        self._auto_stat(plan)
        text = self._summary_text(plan)
        note = "\n".join(self._t(k, **p) for k, p in plan.notices)
        if note:
            self.lbl_interp.setStyleSheet(f"color: {self.DF_DIMS_COLOR};")
            self.lbl_interp.setText(text + "  ⚠")
            self.lbl_interp.setToolTip(note)
        else:
            self.lbl_interp.setStyleSheet(f"color: {self.DF_DIMS_COLOR};")
            self.lbl_interp.setText(text)
            self.lbl_interp.setToolTip("")

    # ---- tabela, colunas e dimensões ----------------------------------------------------------------------------------------
    def _render_dims(self):
        if not self._dims:
            self.lbl_dims.clear()
            return
        fmt = (lambda n: f"{n:,}".replace(",", ".")) if self._idioma == "pt" else (lambda n: f"{n:,}")
        rows, cols = self._dims
        self.lbl_dims.setText(f"{self._t('df_dims_cols', n=fmt(cols))}<br>{self._t('df_dims_rows', n=fmt(rows))}")

    def _current_table(self):
        """Tabela em uso: a lida do arquivo ou, com "Transpose" marcado, a sua transposta."""
        if self._df_raw is None:
            return None
        return gc.transpose_table(self._df_raw) if self.ck_transpose.isChecked() else self._df_raw.copy()

    def _on_transpose_toggled(self, _checked=False):
        if self._df_raw is None:
            return
        self._set_table(self._current_table())

    def _set_table(self, df: pd.DataFrame):
        """Define a tabela em uso e repopula listas, dimensões e tipos de gráfico."""
        self._last_df = df
        self._dims = (len(df), df.shape[1])
        self._render_dims()
        self._all_cols = [str(c) for c in df.columns]
        self._numeric_cols = [c for c in self._all_cols if gc.column_is_numeric(df[c])]
        self._numeric_set = set(self._numeric_cols)
        n_num = len(self._numeric_cols)
        # 3D precisa de >= 3 colunas numéricas
        self.ck_3d.setEnabled(n_num >= 3)
        if self.ck_3d.isChecked() and not self.ck_3d.isEnabled():
            self.ck_3d.setChecked(False)
        self._refresh_3d_tooltip()
        self._update_chart_type_options()
        self._refresh_column_lists()

    def _populate_column_lists(self, df: pd.DataFrame):
        self._set_table(df)

    def pick_single_color(self):
        c = QColorDialog.getColor(parent=self)
        if c and c.isValid():
            self.single_color = c.name()
            self._set_color_button_text()

    def show_dataframe(self, df: pd.DataFrame):
        dialog = QDialog(self)
        dialog.setWindowTitle("Selected file preview")
        layout = QVBoxLayout(dialog)

        table = QTableWidget()
        max_rows = min(200, len(df))
        max_cols = min(100, len(df.columns))          # tabelas transpostas podem ter milhares de colunas
        table.setRowCount(max_rows)
        table.setColumnCount(max_cols)
        table.setHorizontalHeaderLabels([str(c) for c in df.columns[:max_cols]])

        for i in range(max_rows):
            for j in range(max_cols):
                val = df.iloc[i, j]
                table.setItem(i, j, QTableWidgetItem("" if pd.isna(val) else str(val)))

        table.resizeColumnsToContents()
        layout.addWidget(table)

        btn_layout = QHBoxLayout()
        btn_save = QPushButton("Save")
        btn_save.setFixedSize(200, 30)
        btn_close = QPushButton("Close")
        btn_close.setFixedSize(200, 30)

        row_count_label = QLabel(f"Rows: {len(df)}")
        row_count_label.setStyleSheet("font-size: 10pt; font-weight: bold; color: #333; margin-left: 20px;")
        row_count_label.setFixedSize(150, 30)

        column_count_label = QLabel(f"Columns: {len(df.columns)}")
        column_count_label.setStyleSheet("font-size: 10pt; font-weight: bold; color: #333; margin-left: 20px;")
        column_count_label.setFixedSize(170, 30)

        btn_layout.addWidget(btn_save, alignment=Qt.AlignmentFlag.AlignCenter)
        btn_layout.addStretch(1)
        btn_layout.addWidget(btn_close, alignment=Qt.AlignmentFlag.AlignCenter)
        btn_layout.addStretch(1)
        btn_layout.addWidget(row_count_label, alignment=Qt.AlignmentFlag.AlignCenter)
        btn_layout.addStretch(1)
        btn_layout.addWidget(column_count_label, alignment=Qt.AlignmentFlag.AlignCenter)

        layout.addLayout(btn_layout)

        def save_dialog():
            initial_dir = os.path.dirname(self.file_path) if self.file_path else os.path.expanduser("~")
            file_path, _ = QFileDialog.getSaveFileName(
                dialog,
                "Save data",
                os.path.join(initial_dir, "exported_data.csv"),
                "CSV (*.csv);;Excel (*.xlsx)"
            )
            if file_path:
                try:
                    if file_path.lower().endswith(".xlsx"):
                        if not ensure_openpyxl(dialog):
                            return
                        df.to_excel(file_path, index=False)
                    else:
                        df.to_csv(file_path, index=False)
                    QMessageBox.information(dialog, "Saved", f"Data saved to:\n{file_path}")
                except Exception as e:
                    QMessageBox.critical(dialog, "Save error", str(e))

        btn_save.clicked.connect(save_dialog)
        btn_close.clicked.connect(dialog.accept)

        dialog.resize(900, 500)
        dialog.exec()

    def _msg(self, kind, key, **kw):
        """Mostra uma mensagem traduzida (kind: "warning", "information" ou "critical")."""
        titulo = {"warning": "msg_titulo_aviso", "information": "msg_titulo_info", "critical": "msg_titulo_erro"}[kind]
        getattr(QMessageBox, kind)(self, self._t(titulo), self._t(key, **kw))

    def _report_empty_values(self):
        """Ao carregar a tabela, informa quantos valores vazios/nulos há em cada coluna (da tabela em uso) e o que
        saiu por estar totalmente vazio. Sem vazios nem remoções, não mostra nada."""
        df = self._last_df
        if df is None:
            return
        dropped_cols, dropped_rows = self._dropped
        parts = []
        counts = gc.empty_value_counts(df)
        if counts:
            n_rows, limit = len(df), 25
            fmt = lambda n: f"{n:,}".replace(",", " ")
            lines = "\n".join(f"  • {c}: {fmt(n)} ({100.0 * n / n_rows:.1f}%)" for c, n in counts[:limit])
            if len(counts) > limit:
                lines += "\n" + self._t("plot_msg_empty_more", n=len(counts) - limit)
            parts.append(self._t("plot_msg_empty_values", ncols=len(counts), total=fmt(sum(n for _, n in counts)),
                                 rows=fmt(n_rows), lines=lines))
        if dropped_cols or dropped_rows:
            parts.append(self._t("plot_msg_empty_removed", cols=len(dropped_cols), rows=dropped_rows))
        if parts:
            QMessageBox.information(self, self._t("msg_titulo_info"), "\n\n".join(parts))

    def attach_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select a file",
            "",
            "Data (*.csv *.xlsx *.xls);;CSV (*.csv);;Excel (*.xlsx *.xls)"
        )
        if not path:
            return
        self.load_file(path)

    def load_file(self, path: str):
        """Lê o arquivo, limpa os valores vazios, preenche as listas e mostra a tabela e o resumo de vazios."""
        try:
            df = load_xy_table(path, parent=self)
            df, dropped_cols, dropped_rows = gc.clean_empty_values(df)
            if df.empty:
                self._msg("warning", "rl_msg_df_empty")
                return
        except Exception as e:
            self._msg("critical", "rl_msg_read_error", e=e)
            return
        self.file_path = path
        self.le_file.setText(path)
        self._df_raw = df
        self._stat_manual = False                   # outra tabela: a Statistic volta a ser escolhida pelos dados
        self._dropped = (dropped_cols, dropped_rows)
        self._set_table(self._current_table())      # já transposta se "Transpose" estiver marcado
        self.show_dataframe(self._last_df)
        self._report_empty_values()

    def generate_chart(self):
        if self._last_df is None or not self.file_path:
            self._msg("warning", "rl_msg_no_file")
            return

        dpi_txt = (self.le_dpi.text() or "").strip()
        if not dpi_txt:
            self._msg("warning", "rl_msg_no_dpi")
            return
        try:
            dpi = int(dpi_txt)
            if dpi <= 0:
                raise ValueError
        except Exception:
            self._msg("warning", "rl_msg_bad_dpi")
            return

        is_3d = self.ck_3d.isChecked()
        plot_type = "Scatter" if is_3d else self.cb_plot.currentText().strip()
        if plot_type not in gc.PLOTTERS:
            return

        # 1) papéis das colunas: erro (seleção inválida) ou avisos (papel que o gráfico não usa)
        try:
            plan = self._current_plan()
        except gc.PlanError as e:
            QMessageBox.warning(self, self._t("msg_titulo_aviso"), self._format_error(e))
            return
        if plan.notices:
            text = "\n\n".join(self._t(k, **p) for k, p in plan.notices) + "\n\n" + self._t("rl_notice_question")
            yes = QMessageBox.StandardButton.Yes
            if QMessageBox.question(self, self._t("rl_notice_title"), text,
                                    yes | QMessageBox.StandardButton.No, yes) != yes:
                return

        trend_mode = self.cb_trend.currentText().strip() if self.ck_trend.isChecked() else "None"
        if is_3d and trend_mode != "None":
            QMessageBox.information(self, self._t("msg_titulo_info"), self._t("rl_msg_3d_trend_ignored"))
        color_mode = self.cb_colors.currentText()
        single_color = self.single_color
        if color_mode.startswith("Single") and not single_color:
            single_color = "#1f77b4"
        opts = self._collect_options(plot_type)
        opts["legend_loc"] = self.cb_legend_pos.currentText()
        style = dict(
            dpi=dpi, trend_mode=trend_mode, show_legend=self.ck_legend.isChecked(), label_mark=self.ck_label.isChecked(),
            label_decimals=self.sp_label_decimals.value(), title=(self.le_title.text() or "").strip(), xlabel=(self.le_xlabel.text() or "").strip(),
            ylabel=(self.le_ylabel.text() or "").strip(), zlabel=(self.le_zlabel.text() or "").strip(),
            color_mode=color_mode, palette_name=self.cb_palette.currentText(), single_color=single_color)

        # 2) dados + desenho
        try:
            fig = gc.execute_plan(plan, self._last_df, opts, style, tr=self._t)
        except gc.PlanError as e:
            QMessageBox.warning(self, self._t("msg_titulo_aviso"), self._format_error(e))
            return
        except Exception as e:
            self._msg("warning", "rl_msg_chart_error", chart=plot_type, e=e)
            return

        self.viewer = PlotViewer(fig, dpi=dpi, parent=self)
        self.viewer.show()



# ==========================================================================================================================================
# ====================================================== MAIN FUNCTION =====================================================================
# ==========================================================================================================================================

def main():
    app = QApplication.instance() or QApplication(sys.argv)
    # "Fusion" é um estilo autocontido do Qt: não herda o tema claro/escuro
    # do sistema operacional, então o toggle do GraphGenerator é quem manda
    # (mesma razão de uso no SolarCalc).
    app.setStyle("Fusion")
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_NAME)
    # liga a janela ao graphgenerator.desktop (ícone na barra de tarefas/dock,
    # principalmente em Wayland)
    app.setDesktopFileName("graphgenerator")

    icon_path = os.path.join(_script_dir(), MIDIA_DIRNAME, ICON_FILENAME)
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    preferencias.carregar()
    aplicar_tema(preferencias.tema_escuro_ativo)

    w = GraphGeneratorUI()
    w.show()
    screen = app.primaryScreen()
    screen_geometry = screen.availableGeometry()
    window_geometry = w.frameGeometry()

    x = int((screen_geometry.width() - window_geometry.width()) / 2)
    y = int((screen_geometry.height() - window_geometry.height()) / 2)

    w.move(x, y)

    sys.exit(app.exec())

if __name__ == "__main__":
    _run_with_splash(main)
