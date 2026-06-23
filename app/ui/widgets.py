"""
Skooby Shield - Widgets reutilisables
"""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal, QPropertyAnimation, QEasingCurve, QPoint
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QVBoxLayout, QLabel, QPushButton, QGraphicsDropShadowEffect,
    QDialog,
)
from PySide6.QtGui import QColor

from .effects import animate_label_number, attach_glow, pulse_glow


def card(object_name: str = "Card") -> QFrame:
    f = QFrame()
    f.setObjectName(object_name)
    f.setAttribute(Qt.WA_StyledBackground, True)
    return f


def add_shadow(widget, blur=24, alpha=80, color="#2ea3ff", y_offset=0):
    effect = QGraphicsDropShadowEffect()
    effect.setBlurRadius(blur)
    c = QColor(color)
    c.setAlpha(alpha)
    effect.setColor(c)
    effect.setOffset(0, y_offset)
    widget.setGraphicsEffect(effect)


class StatCard(QFrame):
    def __init__(self, label: str, value: str, accent: str = "#2ea3ff", parent=None):
        super().__init__(parent)
        self.setObjectName("Card")
        self.setMinimumHeight(92)
        self._accent = accent
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 14)
        layout.setSpacing(4)

        self.value_label = QLabel(value)
        self.value_label.setObjectName("StatCardValue")
        self.value_label.setStyleSheet(f"color: {accent};")

        self.label_label = QLabel(label)
        self.label_label.setObjectName("StatCardLabel")

        layout.addWidget(self.value_label)
        layout.addWidget(self.label_label)
        layout.addStretch()

        self._glow = attach_glow(self, color=accent, blur=0, alpha=70)
        self._anim_holder = {}

    def set_value(self, value: str):
        digits = value.replace(" ", "").replace("\u202f", "")
        if digits.isdigit():
            animate_label_number(self.value_label, self._anim_holder, "v", int(digits))
        else:
            self.value_label.setText(value)

    def enterEvent(self, event):
        self._animate_glow(26)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._animate_glow(0)
        super().leaveEvent(event)

    def _animate_glow(self, target_blur: int):
        anim = QPropertyAnimation(self._glow, b"blurRadius", self)
        anim.setStartValue(self._glow.blurRadius())
        anim.setEndValue(target_blur)
        anim.setDuration(220)
        anim.setEasingCurve(QEasingCurve.OutCubic)
        anim.start()
        self._hover_anim = anim


def verdict_badge(verdict_text: str) -> QLabel:
    lbl = QLabel(verdict_text)
    mapping = {
        "Securise": "BadgeSafe",
        "Suspect": "BadgeSuspect",
        "Dangereux": "BadgeDanger",
    }
    lbl.setObjectName(mapping.get(verdict_text, "BadgeSafe"))
    lbl.setAlignment(Qt.AlignCenter)
    return lbl


class ActionTile(QPushButton):
    def __init__(self, icon_emoji: str, title: str, subtitle: str, parent=None):
        super().__init__(parent)
        self.setObjectName("ActionTile")
        self.setMinimumHeight(76)
        self.setCursor(Qt.PointingHandCursor)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(2)
        top = QHBoxLayout()
        icon_lbl = QLabel(icon_emoji)
        icon_lbl.setStyleSheet("font-size: 18px; background: transparent;")
        title_lbl = QLabel(title)
        title_lbl.setStyleSheet("font-size: 14px; font-weight: 600; color: #f4f7fb; background: transparent;")
        top.addWidget(icon_lbl)
        top.addWidget(title_lbl)
        top.addStretch()
        layout.addLayout(top)
        sub_lbl = QLabel(subtitle)
        sub_lbl.setObjectName("MutedLabel")
        sub_lbl.setStyleSheet("background: transparent;")
        sub_lbl.setWordWrap(True)
        layout.addWidget(sub_lbl)

        self._glow = attach_glow(self, color="#2ea3ff", blur=0, alpha=120)

    def enterEvent(self, event):
        self._animate_glow(30)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._animate_glow(0)
        super().leaveEvent(event)

    def _animate_glow(self, target_blur: int):
        anim = QPropertyAnimation(self._glow, b"blurRadius", self)
        anim.setStartValue(self._glow.blurRadius())
        anim.setEndValue(target_blur)
        anim.setDuration(200)
        anim.setEasingCurve(QEasingCurve.OutCubic)
        anim.start()
        self._hover_anim = anim


class RealtimeAlertDialog(QDialog):
    """Fenetre de notification 'activite suspecte detectee' avec actions Quarantaine / Autoriser."""

    quarantine_requested = Signal()
    allow_requested = Signal()

    def __init__(self, program_name: str, details: str, risk_score: int, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Skooby Shield")
        self.setFixedSize(380, 230)
        self.setWindowFlags(Qt.Dialog | Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint)
        self.setObjectName("Card")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(22, 20, 22, 20)
        outer.setSpacing(10)

        header = QHBoxLayout()
        warn = QLabel("\u26A0")
        warn.setStyleSheet("font-size: 20px; color: #ff6b7d; background: transparent;")
        title = QLabel("Skooby Shield")
        title.setStyleSheet("font-size: 15px; font-weight: 700; color: #f4f7fb; background: transparent;")
        header.addWidget(warn)
        header.addWidget(title)
        header.addStretch()

        close_btn = QPushButton("\u2715")
        close_btn.setObjectName("GhostButton")
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.setFixedSize(26, 26)
        close_btn.setStyleSheet(
            "QPushButton#GhostButton { font-size: 13px; padding: 0px; border-radius: 13px; }"
        )
        close_btn.setToolTip("Fermer (l'alerte reste consultable dans l'historique)")
        close_btn.clicked.connect(self._dismiss)
        header.addWidget(close_btn)
        outer.addLayout(header)

        msg = QLabel("Une activite suspecte a ete detectee.")
        msg.setWordWrap(True)
        msg.setStyleSheet("color: #e8edf5; font-size: 13px; background: transparent;")
        outer.addWidget(msg)

        prog_label = QLabel("Programme :")
        prog_label.setObjectName("MutedLabel")
        prog_label.setStyleSheet("background: transparent;")
        prog_value = QLabel(program_name)
        prog_value.setStyleSheet("color: #f4f7fb; font-weight: 600; font-size: 13px; background: transparent;")
        prog_value.setWordWrap(True)
        outer.addWidget(prog_label)
        outer.addWidget(prog_value)

        if details:
            detail_lbl = QLabel(details)
            detail_lbl.setObjectName("MutedLabel")
            detail_lbl.setStyleSheet("background: transparent;")
            detail_lbl.setWordWrap(True)
            outer.addWidget(detail_lbl)

        risk_lbl = QLabel(f"Niveau de risque : {risk_score}%")
        risk_lbl.setStyleSheet("color: #ff8a96; font-weight: 600; font-size: 12.5px; background: transparent;")
        outer.addWidget(risk_lbl)

        outer.addStretch()
        btn_row = QHBoxLayout()
        quarantine_btn = QPushButton("Mettre en quarantaine")
        quarantine_btn.setObjectName("PrimaryButton")
        allow_btn = QPushButton("Autoriser")
        allow_btn.setObjectName("SecondaryButton")
        quarantine_btn.clicked.connect(self._quarantine)
        allow_btn.clicked.connect(self._allow)
        btn_row.addWidget(allow_btn)
        btn_row.addWidget(quarantine_btn)
        outer.addLayout(btn_row)

        glow_color = "#ff5070" if risk_score >= 60 else "#f0b94e" if risk_score >= 30 else "#2ea3ff"
        glow_effect = attach_glow(self, color=glow_color, blur=18, alpha=160)
        self._pulse_anim = pulse_glow(glow_effect, low=14, high=38, duration=1400, parent=self)
        self._slide_anim = None

    def showEvent(self, event):
        super().showEvent(event)
        if self._slide_anim is None:
            target_pos = self.pos()
            start_pos = QPoint(target_pos.x() + 60, target_pos.y())
            self.move(start_pos)
            anim = QPropertyAnimation(self, b"pos", self)
            anim.setStartValue(start_pos)
            anim.setEndValue(target_pos)
            anim.setDuration(320)
            anim.setEasingCurve(QEasingCurve.OutCubic)
            anim.start()
            self._slide_anim = anim

    def _quarantine(self):
        self.quarantine_requested.emit()
        self.accept()

    def _allow(self):
        self.allow_requested.emit()
        self.reject()

    def _dismiss(self):
        """Ferme simplement la notification sans prendre d'action - elle reste
        consultable dans l'historique."""
        self.reject()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self._dismiss()
        else:
            super().keyPressEvent(event)

    def mousePressEvent(self, event):
        # Permet de deplacer la fenetre sans bordure en la faisant glisser
        if event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.LeftButton and hasattr(self, "_drag_pos"):
            self.move(event.globalPosition().toPoint() - self._drag_pos)
        super().mouseMoveEvent(event)
