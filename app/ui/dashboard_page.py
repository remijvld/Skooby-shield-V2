"""
Skooby Shield - Page Tableau de bord (theme cyberpunk neon)
"""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QGridLayout, QPushButton, QSizePolicy, QFrame,
)

from .widgets import card, StatCard, ActionTile
from .effects import (
    CircuitBackdropMixin, attach_glow, pulse_glow, DonutGauge, MiniLineChart,
)


class HeroBanner(CircuitBackdropMixin, QFrame):
    """Banniere de statut avec motif de circuit discret en fond, en echo au logo."""

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        self.paint_backdrop(painter, alpha=22)
        painter.end()
        super().paintEvent(event)


class DashboardPage(QWidget):
    navigate = Signal(str)  # nom de page a afficher
    quick_scan_requested = Signal()
    full_scan_requested = Signal()

    def __init__(self, app_ctx, parent=None):
        super().__init__(parent)
        self.app_ctx = app_ctx
        self._banner_glow = None
        self._banner_pulse_anim = None
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 28)
        root.setSpacing(20)

        # ----- Banniere de statut -----
        self.status_banner = HeroBanner()
        self.status_banner.setObjectName("StatusBannerProtected")
        self.status_banner.setMinimumHeight(110)
        banner_layout = QHBoxLayout(self.status_banner)
        banner_layout.setContentsMargins(24, 18, 24, 18)

        icon_lbl = QLabel("\U0001F6E1")
        icon_lbl.setStyleSheet("font-size: 34px; background: transparent;")
        banner_layout.addWidget(icon_lbl)

        text_col = QVBoxLayout()
        text_col.setSpacing(3)
        self.status_title = QLabel("Vous etes protege")
        self.status_title.setObjectName("StatusTitle")
        self.status_title.setStyleSheet("background: transparent;")
        self.status_subtitle = QLabel("Protection en temps reel active - aucune menace detectee")
        self.status_subtitle.setObjectName("StatusSubtitle")
        self.status_subtitle.setStyleSheet("background: transparent;")
        text_col.addWidget(self.status_title)
        text_col.addWidget(self.status_subtitle)
        banner_layout.addLayout(text_col)
        banner_layout.addStretch()

        self.realtime_toggle_btn = QPushButton("Protection active")
        self.realtime_toggle_btn.setObjectName("SecondaryButton")
        self.realtime_toggle_btn.setCursor(Qt.PointingHandCursor)
        self.realtime_toggle_btn.clicked.connect(self._toggle_realtime)
        banner_layout.addWidget(self.realtime_toggle_btn)

        self._set_banner_glow("#2ea3ff")
        root.addWidget(self.status_banner)

        # ----- Cartes de statistiques -----
        stats_grid = QGridLayout()
        stats_grid.setSpacing(14)
        self.stat_files = StatCard("Fichiers analyses", "0", accent="#56b6ff")
        self.stat_threats = StatCard("Menaces detectees", "0", accent="#ff6b7d")
        self.stat_quarantine = StatCard("En quarantaine", "0", accent="#f0b94e")
        self.stat_last_scan = StatCard("Dernier scan", "Aucun", accent="#4ee08a")
        stats_grid.addWidget(self.stat_files, 0, 0)
        stats_grid.addWidget(self.stat_threats, 0, 1)
        stats_grid.addWidget(self.stat_quarantine, 0, 2)
        stats_grid.addWidget(self.stat_last_scan, 0, 3)
        root.addLayout(stats_grid)

        # ----- Graphiques : activite + indice de protection -----
        charts_row = QHBoxLayout()
        charts_row.setSpacing(14)

        activity_card = card()
        activity_layout = QVBoxLayout(activity_card)
        activity_layout.setContentsMargins(18, 14, 18, 14)
        activity_title = QLabel("Activite recente (menaces par analyse)")
        activity_title.setObjectName("SectionLabel")
        activity_layout.addWidget(activity_title)
        self.activity_chart = MiniLineChart(color="#2ea3ff", height=110)
        activity_layout.addWidget(self.activity_chart)
        charts_row.addWidget(activity_card, stretch=2)

        gauge_card = card()
        gauge_layout = QVBoxLayout(gauge_card)
        gauge_layout.setContentsMargins(18, 14, 18, 14)
        gauge_layout.setAlignment(Qt.AlignCenter)
        gauge_title = QLabel("Indice de protection")
        gauge_title.setObjectName("SectionLabel")
        gauge_layout.addWidget(gauge_title, alignment=Qt.AlignHCenter)
        self.security_gauge = DonutGauge(label="securite", color="#4ee08a", size=128)
        gauge_layout.addWidget(self.security_gauge, alignment=Qt.AlignHCenter)
        charts_row.addWidget(gauge_card, stretch=1)

        root.addLayout(charts_row)

        # ----- Actions rapides -----
        section_lbl = QLabel("Actions rapides")
        section_lbl.setObjectName("SectionLabel")
        root.addWidget(section_lbl)

        actions_grid = QGridLayout()
        actions_grid.setSpacing(12)

        self.tile_quick = ActionTile("\u26A1", "Analyse rapide", "Verifie les zones les plus exposees en quelques secondes")
        self.tile_full = ActionTile("\U0001F50D", "Analyse complete", "Examine l'integralite des dossiers selectionnes")
        self.tile_file = ActionTile("\U0001F4C4", "Scanner un fichier", "Analyse un fichier specifique en detail")
        self.tile_history = ActionTile("\U0001F4CA", "Historique", "Consultez vos analyses et rapports precedents")
        self.tile_quarantine = ActionTile("\U0001F512", "Quarantaine", "Gerez les fichiers isoles")
        self.tile_settings = ActionTile("\u2699", "Parametres", "Configurez la protection et les exclusions")

        for tile in (self.tile_quick, self.tile_full, self.tile_file,
                     self.tile_history, self.tile_quarantine, self.tile_settings):
            tile.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        self.tile_quick.clicked.connect(self.quick_scan_requested.emit)
        self.tile_full.clicked.connect(self.full_scan_requested.emit)
        self.tile_file.clicked.connect(lambda: self.navigate.emit("file_scanner"))
        self.tile_history.clicked.connect(lambda: self.navigate.emit("history"))
        self.tile_quarantine.clicked.connect(lambda: self.navigate.emit("quarantine"))
        self.tile_settings.clicked.connect(lambda: self.navigate.emit("settings"))

        actions_grid.addWidget(self.tile_quick, 0, 0)
        actions_grid.addWidget(self.tile_full, 0, 1)
        actions_grid.addWidget(self.tile_file, 0, 2)
        actions_grid.addWidget(self.tile_history, 1, 0)
        actions_grid.addWidget(self.tile_quarantine, 1, 1)
        actions_grid.addWidget(self.tile_settings, 1, 2)
        root.addLayout(actions_grid)

        # ----- Dernieres menaces -----
        recent_lbl = QLabel("Dernieres menaces detectees")
        recent_lbl.setObjectName("SectionLabel")
        root.addWidget(recent_lbl)

        self.recent_threats_card = card()
        self.recent_threats_layout = QVBoxLayout(self.recent_threats_card)
        self.recent_threats_layout.setContentsMargins(18, 14, 18, 14)
        self.recent_threats_layout.setSpacing(8)
        root.addWidget(self.recent_threats_card)

        root.addStretch()

    def _toggle_realtime(self):
        self.app_ctx.toggle_realtime_protection()
        self.refresh()

    def _set_banner_glow(self, color: str):
        if self._banner_pulse_anim:
            self._banner_pulse_anim.stop()
        self._banner_glow = attach_glow(self.status_banner, color=color, blur=20, alpha=70, y_offset=0)
        self._banner_pulse_anim = pulse_glow(self._banner_glow, low=16, high=42, duration=2200, parent=self.status_banner)

    def set_protection_state(self, active: bool, alert_text: str = ""):
        if alert_text:
            self.status_banner.setObjectName("StatusBannerDanger")
            self.status_title.setText("Activite suspecte detectee")
            self.status_subtitle.setText(alert_text)
            self._set_banner_glow("#ff5070")
        elif active:
            self.status_banner.setObjectName("StatusBannerProtected")
            self.status_title.setText("Vous etes protege")
            self.status_subtitle.setText("Protection en temps reel active - aucune menace detectee")
            self._set_banner_glow("#2ea3ff")
        else:
            self.status_banner.setObjectName("StatusBannerWarning")
            self.status_title.setText("Protection en temps reel desactivee")
            self.status_subtitle.setText("Activez la protection pour rester en securite")
            self._set_banner_glow("#f0b94e")
        self.status_banner.style().unpolish(self.status_banner)
        self.status_banner.style().polish(self.status_banner)
        self.realtime_toggle_btn.setText("Protection active" if active else "Protection desactivee")

    def refresh(self):
        history = self.app_ctx.history
        self.stat_files.set_value(f"{history.total_files_scanned()}")
        self.stat_threats.set_value(str(history.total_threats_found()))
        self.stat_quarantine.set_value(str(self.app_ctx.quarantine.count()))
        last = history.last_scan()
        self.stat_last_scan.set_value(last.started_at if last else "Aucun")
        self.set_protection_state(self.app_ctx.settings.settings.realtime_protection_enabled)
        self._refresh_recent_threats()
        self._refresh_charts()

    def _refresh_charts(self):
        scans = self.app_ctx.history.recent_scans(limit=10)
        scans_chrono = list(reversed(scans))
        values = [s.threats_found for s in scans_chrono] or [0]
        labels = [s.started_at.split(" ")[0][:5] for s in scans_chrono] or [""]
        self.activity_chart.set_data(values, labels)

        total_threats = self.app_ctx.history.total_threats_found()
        score = 100.0 if total_threats == 0 else max(15.0, 100.0 - min(total_threats, 17) * 5)
        color = "#4ee08a" if score >= 80 else "#f0b94e" if score >= 50 else "#ff5070"
        self.security_gauge._color = self.security_gauge._color.__class__(color)
        self.security_gauge.set_value(score)

    def _refresh_recent_threats(self):
        # Vide la liste actuelle
        while self.recent_threats_layout.count():
            item = self.recent_threats_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        threats = self.app_ctx.history.recent_threats(limit=5)
        if not threats:
            empty = QLabel("Aucune menace detectee pour le moment. Tout est propre.")
            empty.setObjectName("MutedLabel")
            self.recent_threats_layout.addWidget(empty)
            return

        for t in threats:
            row = QHBoxLayout()
            name_lbl = QLabel(t.file_name)
            name_lbl.setStyleSheet("color: #e8edf5; font-weight: 600; background: transparent;")
            date_lbl = QLabel(t.detected_at)
            date_lbl.setObjectName("MutedLabel")
            date_lbl.setStyleSheet("background: transparent;")
            verdict_lbl = QLabel(t.verdict)
            color = {"Securise": "#4ee08a", "Suspect": "#f0b94e", "Dangereux": "#ff6b7d"}.get(t.verdict, "#9aa7bd")
            verdict_lbl.setStyleSheet(f"color: {color}; font-weight: 600; background: transparent;")
            row.addWidget(name_lbl)
            row.addWidget(date_lbl)
            row.addStretch()
            row.addWidget(verdict_lbl)
            container = QWidget()
            container.setLayout(row)
            self.recent_threats_layout.addWidget(container)
