"""Gráfica cartesiana integrada en Qt, sin navegador ni servidor."""
from __future__ import annotations

import numpy as np
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QSizePolicy
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from matplotlib.figure import Figure

from .engine import sample_curve, evaluate, ExpressionError, format_number


class PlotView(QWidget):
    def __init__(self):
        super().__init__()
        self.figure = Figure(figsize=(5, 4), facecolor="#ffffff", layout="constrained")
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.canvas.setMinimumSize(230, 110)
        self.axes = self.figure.add_subplot(111)
        self.toolbar = NavigationToolbar2QT(self.canvas, self)
        self.toolbar.setMinimumHeight(32)
        self.toolbar.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        translations = {"Home": "Restablecer vista", "Back": "Vista anterior", "Forward": "Vista siguiente", "Pan": "Desplazar gráfica", "Zoom": "Acercar una región", "Subplots": "Configurar ejes", "Customize": "Editar curvas", "Save": "Guardar gráfica"}
        for action in self.toolbar.actions():
            if action.text() in translations:
                translated = translations[action.text()]
                action.setText(translated)
                action.setToolTip(translated)
        self.toolbar.setStyleSheet("QToolBar { border: 0; background: white; spacing: 4px; }")
        self.notice = QLabel()
        self.notice.setWordWrap(True)
        self.notice.setObjectName("muted")
        self.notice.setMinimumHeight(34)
        self.notice.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.canvas, 1)
        layout.addWidget(self.toolbar)
        layout.addWidget(self.notice)
        self.canvas.mpl_connect("motion_notify_event", self.on_motion)
        self.root = None
        self.curve_artist = None
        self.style_axes("x")

    def draw_points(self, x, y, *, prediction=False, label=None):
        """Conserva todos los puntos; reduce tinta y tamaño en nubes densas."""
        count = len(x)
        if count > 3000:
            size, alpha = (1.4, .7) if prediction else (2, .25)
        elif count > 300:
            size, alpha = (4, .8) if prediction else (6, .5)
        else:
            size, alpha = (12, .9) if prediction else (20, .9)
        return self.axes.scatter(x, y, color="#b45b18" if prediction else "#146452",
                                 s=size, alpha=alpha, edgecolors="none", linewidths=0,
                                 zorder=6 if prediction else 3, label=label,
                                 rasterized=count > 3000)

    def update_legend(self, visible=True):
        for legend in list(self.figure.legends): legend.remove()
        if not visible: return
        handles, labels = self.axes.get_legend_handles_labels()
        if not handles: return
        legend = self.figure.legend(handles, labels, loc="outside upper right", ncols=2,
                                     frameon=False, fontsize=9, labelcolor="#24374a")
        # Los símbolos de la clave siguen siendo legibles con marcadores pequeños.
        for handle in legend.legend_handles:
            handle.set_alpha(1)
            if hasattr(handle, "set_sizes"): handle.set_sizes([20])

    def show_observations(self, dataset, xmin, xmax):
        self.axes.clear()
        self.style_axes("x")
        self.root = self.curve_artist = None
        self.dataset_artist = self.draw_points(dataset.x, dataset.y, label="Puntos objetivo")
        self.axes.set_xlim(xmin, xmax)
        self.update_legend()
        self.toolbar.update()
        self.canvas.draw_idle()

    def style_axes(self, variable):
        ax = self.axes
        ax.set_facecolor("#ffffff")
        ax.grid(True, color="#e7edf3", linewidth=0.7)
        ax.axhline(0, color="#8393a5", linewidth=0.9, zorder=2)
        ax.axvline(0, color="#8393a5", linewidth=0.9, zorder=2)
        for spine in ax.spines.values():
            spine.set_color("#d7e0e9")
        ax.set_xlabel(variable, color="#526477", fontsize=10, loc="right")
        ax.set_ylabel(f"f({variable})", color="#526477", fontsize=10, loc="top", rotation=0, labelpad=16)
        ax.tick_params(colors="#526477", labelsize=9)

    def plot(self, root, variable, environment, xmin, xmax, policy, step=0.05, dataset=None,
             *, curve_label=None, curve_color="#3155b5", show_current=True):
        xs, ys = sample_curve(root, variable, environment, xmin, xmax, policy=policy, step=step)
        self.sampled_x, self.sampled_y = xs, ys
        self.root, self.variable, self.environment, self.policy = root, variable, dict(environment), policy
        self.axes.clear()
        self.curve_artist = None
        self.style_axes(variable)
        finite = ys[np.isfinite(ys)]
        if finite.size:
            self.curve_artist, = self.axes.plot(xs, ys, color=curve_color, linewidth=1.6,
                zorder=5, label=curve_label or f"f({variable})", marker="." if len(xs) <= 120 else None, markersize=4)
            low, high = np.percentile(finite, [3, 97])
            span = max(float(high - low), abs(float(high)) * 0.15, 1.0)
            self.axes.set_ylim(low - span * 0.18, high + span * 0.18)
            mode = "√|u|" if policy.protected else "Dominio estricto"
            self.notice.setText(f"{len(xs):,} puntos · Δx={format_number(step)} · {mode}. Cortes en saltos y polos.")
        else:
            self.axes.text(0.5, 0.5, "Sin valores reales en este intervalo", transform=self.axes.transAxes,
                           ha="center", va="center", color="#8b4b18", fontsize=11)
            self.notice.setText("Prueba otro intervalo o modifica los parámetros de la expresión.")
        self.axes.set_xlim(xmin, xmax)
        value = environment.get(variable, 0)
        try:
            y = evaluate(root, environment, policy)
            if show_current and xmin <= value <= xmax:
                self.axes.scatter([value], [y], color="#c2731b", s=38, zorder=5, edgecolors="white", linewidths=1)
        except ExpressionError:
            pass
        self.dataset_artist = None
        if dataset is not None:
            mask = (dataset.x >= xmin) & (dataset.x <= xmax)
            if mask.any():
                self.dataset_artist = self.draw_points(dataset.x[mask], dataset.y[mask], label="Puntos objetivo")
                low, high = self.axes.get_ylim()
                low, high = min(low, float(dataset.y[mask].min())), max(high, float(dataset.y[mask].max()))
                padding = max((high - low) * .06, .1)
                self.axes.set_ylim(low - padding, high + padding)
        self.update_legend(visible=dataset is not None)
        self.toolbar.update()
        self.canvas.draw_idle()

    def on_motion(self, event):
        if self.root is None or event.inaxes != self.axes or event.xdata is None:
            return
        env = dict(self.environment)
        env[self.variable] = event.xdata
        try:
            result = evaluate(self.root, env, self.policy)
            self.notice.setText(f"{'√|u| · ' if self.policy.protected else ''}{self.variable} = {event.xdata:.4f}     f({self.variable}) = {format_number(result)}")
        except ExpressionError:
            self.notice.setText("Punto fuera del dominio real.")

    def export_png(self, path):
        self.figure.savefig(path, dpi=180, facecolor="white")
