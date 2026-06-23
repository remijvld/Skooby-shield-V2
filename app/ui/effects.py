"""
Skooby Shield - Effets visuels (theme cyberpunk neon)
Widgets dessines a la main (QPainter) pour obtenir un rendu "neon glow"
coherent avec le logo (bleu electrique, motifs circuits), plus des aides
d'animation reutilisables (pulsation de glow, chiffres qui s'animent).
"""
from __future__ import annotations

import math
import random
from datetime import datetime

from PySide6.QtCore import (
    Qt, QTimer, QPropertyAnimation, QEasingCurve, Property, QObject, QPointF, QRectF,
)
from PySide6.QtGui import (
    QPainter, QPen, QColor, QConicalGradient, QRadialGradient, QLinearGradient,
    QPainterPath, QFont,
)
from PySide6.QtWidgets import QWidget, QLabel, QGraphicsDropShadowEffect

NEON_BLUE = QColor("#2ea3ff")
NEON_BLUE_BRIGHT = QColor("#7fd0ff")
NEON_RED = QColor("#ff5070")
NEON_AMBER = QColor("#f0b94e")
NEON_GREEN = QColor("#4ee08a")
PANEL_BORDER = QColor("#1c2538")


def attach_glow(widget: QWidget, color: str = "#2ea3ff", blur: int = 28, alpha: int = 90, y_offset: int = 0):
    effect = QGraphicsDropShadowEffect()
    effect.setBlurRadius(blur)
    c = QColor(color)
    c.setAlpha(alpha)
    effect.setColor(c)
    effect.setOffset(0, y_offset)
    widget.setGraphicsEffect(effect)
    return effect


def pulse_glow(effect: QGraphicsDropShadowEffect, low: int = 18, high: int = 46, duration: int = 1800, parent=None) -> QPropertyAnimation:
    """Anime le rayon de flou d'une ombre pour creer un effet de respiration lumineuse continue.
    IMPORTANT : conservez une reference a l'animation retournee (sinon le GC l'arrete)."""
    anim = QPropertyAnimation(effect, b"blurRadius", parent)
    anim.setStartValue(low)
    anim.setKeyValueAt(0.5, high)
    anim.setEndValue(low)
    anim.setDuration(duration)
    anim.setEasingCurve(QEasingCurve.InOutSine)
    anim.setLoopCount(-1)
    anim.start()
    return anim


# ---------------------------------------------------------------- Circuit backdrop
def paint_circuit_pattern(painter: QPainter, rect: QRectF, color: QColor, density: int = 14, seed: int = 7):
    """Dessine un motif de circuit imprime discret (traces orthogonales + 'vias'),
    en echo au logo. Determinisme via seed pour un rendu stable entre repaints."""
    rng = random.Random(seed)
    painter.save()
    painter.setClipRect(rect)
    pen = QPen(color)
    pen.setWidthF(1.1)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)

    step_x = max(36, int(rect.width() / density))
    step_y = max(36, int(rect.height() / density))
    nodes = []
    y = rect.top() + rng.uniform(0, step_y)
    while y < rect.bottom():
        x = rect.left() + rng.uniform(0, step_x)
        while x < rect.right():
            nodes.append(QPointF(x, y))
            x += step_x * rng.uniform(0.8, 1.3)
        y += step_y * rng.uniform(0.8, 1.3)

    for i, n in enumerate(nodes):
        if rng.random() < 0.55 and i + 1 < len(nodes):
            target = nodes[(i + 1) % len(nodes)]
            mid = QPointF(target.x(), n.y())
            path = QPainterPath(n)
            path.lineTo(mid)
            path.lineTo(target)
            painter.drawPath(path)
        if rng.random() < 0.4:
            r = rng.uniform(1.5, 2.8)
            painter.setBrush(color)
            painter.drawEllipse(n, r, r)
            painter.setBrush(Qt.NoBrush)
    painter.restore()


class CircuitBackdropMixin:
    """A melanger avec un QFrame/QWidget : dessine un motif de circuit en fond,
    sous le contenu normal (a appeler en tout debut de paintEvent surchargee)."""

    def paint_backdrop(self, painter: QPainter, alpha: int = 26):
        color = QColor(NEON_BLUE)
        color.setAlpha(alpha)
        paint_circuit_pattern(painter, QRectF(self.rect()), color, density=10, seed=hash(self.objectName()) % 1000 or 3)


# ---------------------------------------------------------------- Radar de scan
class RadarScanWidget(QWidget):
    """Radar circulaire anime (balayage + anneaux pulsants), affiche pendant
    qu'une analyse est en cours."""

    def __init__(self, size: int = 132, parent=None):
        super().__init__(parent)
        self._size = size
        self.setFixedSize(size, size)
        self._angle = 0.0
        self._pulse = 0.0
        self._running = False
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)

    def start(self):
        self._running = True
        self._timer.start(16)
        self.show()

    def stop(self):
        self._running = False
        self._timer.stop()

    def _tick(self):
        self._angle = (self._angle + 4.2) % 360
        self._pulse = (self._pulse + 0.018) % 1.0
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        cx, cy = w / 2, h / 2
        radius = min(w, h) / 2 - 6

        # Anneaux statiques discrets
        for i, frac in enumerate((1.0, 0.72, 0.44)):
            pen = QPen(QColor(46, 163, 255, 35))
            pen.setWidthF(1.2)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QPointF(cx, cy), radius * frac, radius * frac)

        # Anneau pulsant (respiration)
        pulse_radius = radius * (0.5 + 0.5 * self._pulse)
        pulse_alpha = int(120 * (1.0 - self._pulse))
        pen = QPen(QColor(127, 208, 255, max(pulse_alpha, 0)))
        pen.setWidthF(2.0)
        p.setPen(pen)
        p.drawEllipse(QPointF(cx, cy), pulse_radius, pulse_radius)

        # Balayage radar (degrade conique)
        sweep = QConicalGradient(QPointF(cx, cy), -self._angle)
        sweep.setColorAt(0.0, QColor(46, 163, 255, 200))
        sweep.setColorAt(0.12, QColor(46, 163, 255, 60))
        sweep.setColorAt(0.30, QColor(46, 163, 255, 0))
        sweep.setColorAt(1.0, QColor(46, 163, 255, 0))
        p.setBrush(sweep)
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(cx, cy), radius, radius)

        # Point central + glow
        glow = QRadialGradient(QPointF(cx, cy), 14)
        glow.setColorAt(0.0, QColor(127, 208, 255, 230))
        glow.setColorAt(1.0, QColor(127, 208, 255, 0))
        p.setBrush(glow)
        p.drawEllipse(QPointF(cx, cy), 14, 14)

        p.setBrush(QColor("#e8edf5"))
        p.drawEllipse(QPointF(cx, cy), 3.5, 3.5)
        p.end()


# ---------------------------------------------------------------- Jauge circulaire
class DonutGauge(QWidget):
    def __init__(self, label: str = "", color: str = "#2ea3ff", size: int = 150, parent=None):
        super().__init__(parent)
        self.setFixedSize(size, size)
        self._value = 0.0
        self._display_value = 0.0
        self._label = label
        self._color = QColor(color)
        self._anim = QPropertyAnimation(self, b"displayValue")
        self._anim.setDuration(900)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)

    def getDisplayValue(self):
        return self._display_value

    def setDisplayValue(self, v):
        self._display_value = v
        self.update()

    displayValue = Property(float, getDisplayValue, setDisplayValue)

    def set_value(self, value: float, animate: bool = True):
        value = max(0.0, min(100.0, value))
        self._value = value
        if animate:
            self._anim.stop()
            self._anim.setStartValue(self._display_value)
            self._anim.setEndValue(value)
            self._anim.start()
        else:
            self.setDisplayValue(value)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        side = min(w, h) - 24
        rect = QRectF((w - side) / 2, (h - side) / 2, side, side)
        thickness = side * 0.12

        # Anneau de fond
        pen_bg = QPen(QColor("#1c2538"))
        pen_bg.setWidthF(thickness)
        pen_bg.setCapStyle(Qt.RoundCap)
        p.setPen(pen_bg)
        p.drawArc(rect.adjusted(thickness / 2, thickness / 2, -thickness / 2, -thickness / 2), 0, 360 * 16)

        # Arc de valeur, avec glow
        sweep_angle = int(self._display_value / 100 * 360 * 16)
        glow_pen = QPen(QColor(self._color.red(), self._color.green(), self._color.blue(), 90))
        glow_pen.setWidthF(thickness * 1.8)
        glow_pen.setCapStyle(Qt.RoundCap)
        p.setPen(glow_pen)
        p.drawArc(rect.adjusted(thickness / 2, thickness / 2, -thickness / 2, -thickness / 2), 90 * 16, -sweep_angle)

        pen_fg = QPen(self._color)
        pen_fg.setWidthF(thickness)
        pen_fg.setCapStyle(Qt.RoundCap)
        p.setPen(pen_fg)
        p.drawArc(rect.adjusted(thickness / 2, thickness / 2, -thickness / 2, -thickness / 2), 90 * 16, -sweep_angle)

        # Texte central
        p.setPen(QColor("#f4f7fb"))
        font = QFont("Segoe UI", int(side * 0.20))
        font.setBold(True)
        p.setFont(font)
        p.drawText(rect, Qt.AlignCenter, f"{int(round(self._display_value))}%")

        if self._label:
            p.setPen(QColor("#7c89a3"))
            font2 = QFont("Segoe UI", max(8, int(side * 0.075)))
            p.setFont(font2)
            label_rect = QRectF(rect.x(), rect.bottom() - side * 0.02, rect.width(), side * 0.18)
            p.drawText(label_rect, Qt.AlignCenter, self._label)
        p.end()


# ---------------------------------------------------------------- Mini graphique en courbe
class MiniLineChart(QWidget):
    def __init__(self, color: str = "#2ea3ff", height: int = 90, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(height)
        self._values: list[float] = []
        self._labels: list[str] = []
        self._color = QColor(color)

    def set_data(self, values: list[float], labels: list[str] | None = None):
        self._values = values or []
        self._labels = labels or []
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        margin_b = 18

        if not self._values:
            p.setPen(QColor("#5b6780"))
            p.drawText(self.rect(), Qt.AlignCenter, "Pas encore de donnees")
            p.end()
            return

        vmax = max(self._values) or 1
        vmin = min(self._values)
        span = (vmax - vmin) or 1
        n = len(self._values)
        plot_h = h - margin_b
        step_x = w / max(n - 1, 1)

        points = []
        for i, v in enumerate(self._values):
            x = i * step_x
            y = plot_h - ((v - vmin) / span) * (plot_h - 8) - 4
            points.append(QPointF(x, y))

        # Degrade sous la courbe
        fill_path = QPainterPath(QPointF(points[0].x(), plot_h))
        for pt in points:
            fill_path.lineTo(pt)
        fill_path.lineTo(points[-1].x(), plot_h)
        fill_path.closeSubpath()
        grad = QLinearGradient(0, 0, 0, plot_h)
        c_top = QColor(self._color)
        c_top.setAlpha(80)
        c_bot = QColor(self._color)
        c_bot.setAlpha(0)
        grad.setColorAt(0, c_top)
        grad.setColorAt(1, c_bot)
        p.setPen(Qt.NoPen)
        p.setBrush(grad)
        p.drawPath(fill_path)

        # Ligne (avec halo glow simule par double trait)
        line_path = QPainterPath(points[0])
        for pt in points[1:]:
            line_path.lineTo(pt)

        glow_pen = QPen(QColor(self._color.red(), self._color.green(), self._color.blue(), 70))
        glow_pen.setWidthF(6)
        glow_pen.setCapStyle(Qt.RoundCap)
        glow_pen.setJoinStyle(Qt.RoundJoin)
        p.setPen(glow_pen)
        p.setBrush(Qt.NoBrush)
        p.drawPath(line_path)

        core_pen = QPen(self._color)
        core_pen.setWidthF(2.2)
        core_pen.setCapStyle(Qt.RoundCap)
        core_pen.setJoinStyle(Qt.RoundJoin)
        p.setPen(core_pen)
        p.drawPath(line_path)

        # Points
        p.setBrush(QColor("#0a0e16"))
        for pt in points:
            p.setPen(core_pen)
            p.drawEllipse(pt, 3, 3)

        # Labels (x-axis)
        if self._labels:
            p.setPen(QColor("#5b6780"))
            font = QFont("Segoe UI", 8)
            p.setFont(font)
            for i, lbl in enumerate(self._labels):
                if n > 8 and i % max(1, n // 6) != 0:
                    continue
                x = i * step_x
                p.drawText(QRectF(x - 20, plot_h + 2, 40, margin_b - 2), Qt.AlignCenter, lbl)
        p.end()


# ---------------------------------------------------------------- Histogramme
class BarChart(QWidget):
    def __init__(self, height: int = 140, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(height)
        self._items: list[tuple[str, float, QColor]] = []

    def set_data(self, items: list[tuple[str, float, str]]):
        self._items = [(label, value, QColor(color)) for label, value, color in items]
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        if not self._items:
            p.setPen(QColor("#5b6780"))
            p.drawText(self.rect(), Qt.AlignCenter, "Pas encore de donnees")
            p.end()
            return

        margin_b = 22
        plot_h = h - margin_b
        vmax = max((v for _, v, _ in self._items), default=1) or 1
        n = len(self._items)
        gap = 18
        bar_w = (w - gap * (n + 1)) / n

        for i, (label, value, color) in enumerate(self._items):
            x = gap + i * (bar_w + gap)
            bar_h = (value / vmax) * (plot_h - 10)
            rect = QRectF(x, plot_h - bar_h, bar_w, bar_h)

            grad = QLinearGradient(0, rect.top(), 0, rect.bottom())
            top_c = QColor(color)
            top_c.setAlpha(230)
            bot_c = QColor(color)
            bot_c.setAlpha(110)
            grad.setColorAt(0, top_c)
            grad.setColorAt(1, bot_c)
            p.setPen(Qt.NoPen)
            p.setBrush(grad)
            p.drawRoundedRect(rect, 6, 6)

            glow_pen = QPen(QColor(color.red(), color.green(), color.blue(), 90))
            glow_pen.setWidthF(2)
            p.setPen(glow_pen)
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(rect, 6, 6)

            p.setPen(QColor("#f4f7fb"))
            font = QFont("Segoe UI", 10)
            font.setBold(True)
            p.setFont(font)
            p.drawText(QRectF(x, rect.top() - 18, bar_w, 16), Qt.AlignCenter, str(int(value)))

            p.setPen(QColor("#7c89a3"))
            font2 = QFont("Segoe UI", 9)
            p.setFont(font2)
            p.drawText(QRectF(x, plot_h + 2, bar_w, margin_b - 2), Qt.AlignCenter, label)
        p.end()


def fade_in_widget(widget: QWidget, duration: int = 240, holder: dict | None = None, key: str = "_fade") -> QPropertyAnimation:
    """Fait apparaitre un widget en fondu (opacite 0 -> 1). Conservez une reference
    (holder/key) pour eviter que le GC interrompe l'animation en cours.
    ATTENTION : n'utilisez jamais ceci sur un widget dont des ENFANTS portent deja
    leur propre QGraphicsEffect (ex: cartes avec lueur) - les effets Qt imbriques
    se court-circuitent entre eux et peuvent faire disparaitre le contenu rendu.
    Pour des pages complexes, preferez slide_in_widget (anime la geometrie, sans effet)."""
    from PySide6.QtWidgets import QGraphicsOpacityEffect
    effect = QGraphicsOpacityEffect(widget)
    widget.setGraphicsEffect(effect)
    anim = QPropertyAnimation(effect, b"opacity")
    anim.setStartValue(0.0)
    anim.setEndValue(1.0)
    anim.setDuration(duration)
    anim.setEasingCurve(QEasingCurve.OutCubic)
    if holder is not None:
        holder[key] = (effect, anim)
    anim.start()
    return anim


def slide_in_widget(widget: QWidget, dx: int = 0, dy: int = 14, duration: int = 240, holder: dict | None = None, key: str = "_slide") -> QPropertyAnimation:
    """Fait glisser un widget vers sa position finale (sans QGraphicsEffect, donc
    sans risque de conflit avec les effets de lueur portes par ses enfants).
    A utiliser pour les transitions de page complexes (tableau de bord, etc.),
    uniquement une fois la fenetre a sa taille definitive (pas pendant la
    construction initiale, ou la geometrie capturee serait obsolete)."""
    if holder is not None and key in holder:
        old_anim = holder[key]
        old_anim.stop()
    target = widget.geometry()
    start = target.translated(dx, dy)
    widget.setGeometry(start)
    anim = QPropertyAnimation(widget, b"geometry")
    anim.setStartValue(start)
    anim.setEndValue(target)
    anim.setDuration(duration)
    anim.setEasingCurve(QEasingCurve.OutCubic)
    if holder is not None:
        holder[key] = anim
    anim.start()
    return anim


# ---------------------------------------------------------------- Chiffres animes
class _NumberAnimBridge(QObject):
    def __init__(self, label: QLabel, suffix: str = "", thousands_sep: bool = True):
        super().__init__()
        self.label = label
        self.suffix = suffix
        self.thousands_sep = thousands_sep
        self._value = 0.0

    def getValue(self):
        return self._value

    def setValue(self, v):
        self._value = v
        n = int(round(v))
        text = f"{n:,}".replace(",", " ") if self.thousands_sep else str(n)
        self.label.setText(text + self.suffix)

    value = Property(float, getValue, setValue)


def animate_label_number(label: QLabel, bridge_holder: dict, key: str, target: int, suffix: str = "", duration: int = 650):
    """Anime un QLabel d'un nombre vers un autre (effet 'compteur qui tourne').
    bridge_holder/key : dict appartenant a l'appelant pour garder une reference
    vivante au bridge + a l'animation (sinon le GC les libere en plein vol)."""
    existing = bridge_holder.get(key)
    if existing and existing[0].label is label:
        bridge, anim = existing
        start = bridge.getValue()
    else:
        bridge = _NumberAnimBridge(label, suffix=suffix)
        start = 0
        anim = None

    if anim:
        anim.stop()
    new_anim = QPropertyAnimation(bridge, b"value")
    new_anim.setStartValue(start)
    new_anim.setEndValue(target)
    new_anim.setDuration(duration)
    new_anim.setEasingCurve(QEasingCurve.OutCubic)
    new_anim.start()
    bridge_holder[key] = (bridge, new_anim)
