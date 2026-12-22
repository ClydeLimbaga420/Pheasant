import sys

from PySide6.QtCore import Qt, QSettings, QThread, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QPushButton,
    QLineEdit,
    QComboBox,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QFrame,
    QTextEdit,
    QMessageBox,
    QAbstractItemView,
    QProgressBar,
    QScrollArea
)

from core.gmail_client import connect_gmail
from core.email_scanner import scan_emails, format_storage_size
from core.email_classifier import classify_emails
from core.cloud_classifier import get_api_key
from core.storage_client import get_storage_quota
from core.cleanup_engine import evaluate_emails
from core.cleanup_actions import trash_messages, untrash_messages
from database.db import initialize_database, save_scan_results


def sort_emails_oldest_first(emails):
    def age_key(email):
        age = email.get("cleanup", {}).get("age_days")
        if isinstance(age, int):
            return age
        return -1

    return sorted(emails, key=age_key, reverse=True)


STORAGE_CATEGORIES = [
    "Important",
    "Updates",
    "Promotions",
    "Newsletters",
    "Social",
    "Potential Spam",
    "Uncertain"
]

DARK_PALETTE = {
    "bg": "#12151C",
    "surface": "#1C212C",
    "surface_alt": "#222936",
    "border": "#2E3645",
    "text": "#ECEFF5",
    "muted": "#9AA3B5",
    "subtle": "#7D8698",
    "accent": "#7C5CFC",
    "accent_hover": "#9279FF",
    "accent_soft": "#342C5C",
    "danger": "#C05261",
    "danger_hover": "#D46574",
    "button": "#2A3140",
    "button_hover": "#364054",
    "disabled_bg": "#2B303B",
    "disabled_text": "#767E8F",
    "table_alt": "#202633",
    "categories": {
        "Important": "#6D9BF1",
        "Updates": "#4FBF8B",
        "Promotions": "#E5A23C",
        "Newsletters": "#A486FF",
        "Social": "#4CC4D4",
        "Potential Spam": "#DE6B6B",
        "Uncertain": "#929BB0"
    }
}

LIGHT_PALETTE = {
    "bg": "#F4F6FA",
    "surface": "#FFFFFF",
    "surface_alt": "#EDF0F6",
    "border": "#DCE2EC",
    "text": "#1E2430",
    "muted": "#5C667A",
    "subtle": "#7C8699",
    "accent": "#5B45D6",
    "accent_hover": "#4A36BE",
    "accent_soft": "#E2DCFA",
    "danger": "#C43E50",
    "danger_hover": "#AC3243",
    "button": "#E9EDF5",
    "button_hover": "#DBE2EE",
    "disabled_bg": "#E8EBF1",
    "disabled_text": "#98A1B0",
    "table_alt": "#F8F9FC",
    "categories": {
        "Important": "#2E62C4",
        "Updates": "#21835B",
        "Promotions": "#B8730B",
        "Newsletters": "#6C4BD6",
        "Social": "#137C8C",
        "Potential Spam": "#B93B45",
        "Uncertain": "#6D778A"
    }
}

STYLE_TEMPLATE = """
    QMainWindow, QWidget {
        background-color: %(bg)s;
        color: %(text)s;
        font-family: "Segoe UI";
        font-size: 10pt;
    }

    QScrollArea#mainScrollArea {
        background-color: %(bg)s;
        border: none;
    }

    QScrollBar:vertical {
        background-color: %(bg)s;
        width: 10px;
        margin: 0;
    }

    QScrollBar::handle:vertical {
        background-color: %(border)s;
        border-radius: 5px;
        min-height: 30px;
    }

    QScrollBar::add-line:vertical,
    QScrollBar::sub-line:vertical {
        height: 0;
    }

    QScrollBar::add-page:vertical,
    QScrollBar::sub-page:vertical {
        background-color: transparent;
    }

    QLabel#title {
        font-size: 26pt;
        font-weight: bold;
        color: %(text)s;
    }

    QLabel#subtitle,
    QLabel#statusLabel {
        color: %(muted)s;
    }

    QLabel#sectionTitle {
        font-size: 14pt;
        font-weight: bold;
        color: %(text)s;
    }

    QFrame#summaryCard,
    QFrame#quotaFrame,
    QFrame#storageFrame,
    QFrame#detailsFrame,
    QFrame#progressFrame {
        background-color: %(surface)s;
        border: 1px solid %(border)s;
        border-radius: 12px;
    }

    QWidget#storageBar {
        background-color: %(surface_alt)s;
        border-radius: 6px;
    }

    QLabel#cardTitle,
    QLabel#storageMeta {
        color: %(muted)s;
    }

    QLabel#cardValue {
        color: %(text)s;
        font-size: 22pt;
        font-weight: bold;
    }

    QLabel#cardValueAccent {
        color: %(accent)s;
        font-size: 22pt;
        font-weight: bold;
    }

    QLabel#cardValueDanger {
        color: %(danger)s;
        font-size: 22pt;
        font-weight: bold;
    }

    QLabel#storageValue {
        color: %(accent)s;
        font-size: 20pt;
        font-weight: bold;
    }

    QLabel#legendLabel {
        color: %(muted)s;
        font-size: 9pt;
    }

    QLabel#progressLabel {
        color: %(muted)s;
    }

    QPushButton {
        background-color: %(button)s;
        color: %(text)s;
        border: 1px solid %(border)s;
        border-radius: 8px;
        padding: 10px 16px;
    }

    QPushButton:hover {
        background-color: %(button_hover)s;
    }

    QPushButton#primaryButton {
        background-color: %(accent)s;
        border: 1px solid %(accent)s;
        color: #FFFFFF;
        font-weight: bold;
    }

    QPushButton#primaryButton:hover {
        background-color: %(accent_hover)s;
        border: 1px solid %(accent_hover)s;
    }

    QPushButton#dangerButton {
        background-color: %(danger)s;
        border: 1px solid %(danger)s;
        color: #FFFFFF;
        font-weight: bold;
    }

    QPushButton#dangerButton:hover {
        background-color: %(danger_hover)s;
        border: 1px solid %(danger_hover)s;
    }

    QPushButton#themeButton {
        color: %(muted)s;
    }

    QPushButton:disabled {
        background-color: %(disabled_bg)s;
        border: 1px solid %(border)s;
        color: %(disabled_text)s;
    }

    QLineEdit, QComboBox {
        background-color: %(surface)s;
        border: 1px solid %(border)s;
        border-radius: 8px;
        padding: 8px 10px;
        color: %(text)s;
    }

    QLineEdit:focus, QComboBox:focus {
        border: 1px solid %(accent)s;
    }

    QComboBox QAbstractItemView {
        background-color: %(surface)s;
        color: %(text)s;
        selection-background-color: %(accent_soft)s;
        selection-color: %(text)s;
        border: 1px solid %(border)s;
    }

    QTableWidget {
        background-color: %(surface)s;
        alternate-background-color: %(table_alt)s;
        border: 1px solid %(border)s;
        border-radius: 10px;
        gridline-color: transparent;
        selection-background-color: %(accent_soft)s;
        selection-color: %(text)s;
    }

    QTableWidget::item {
        padding: 6px 8px;
        border: none;
    }

    QHeaderView::section {
        background-color: %(surface_alt)s;
        color: %(muted)s;
        padding: 10px 8px;
        min-height: 26px;
        border: none;
        border-bottom: 1px solid %(border)s;
        font-weight: bold;
    }

    QProgressBar {
        background-color: %(surface_alt)s;
        border: 1px solid %(border)s;
        border-radius: 5px;
        height: 12px;
        text-align: center;
        color: %(text)s;
    }

    QProgressBar::chunk {
        background-color: %(accent)s;
        border-radius: 5px;
    }

    QProgressBar#quotaBar {
        height: 10px;
    }

    QProgressBar#quotaBar::chunk {
        background-color: %(accent)s;
    }

    QProgressBar#quotaBar[high="true"]::chunk {
        background-color: %(danger)s;
    }

    QTextEdit {
        background-color: %(surface_alt)s;
        border: 1px solid %(border)s;
        border-radius: 8px;
        padding: 8px;
        color: %(text)s;
    }
"""


class StorageBar(QWidget):

    def __init__(self):
        super().__init__()
        self.setObjectName("storageBar")
        self.setFixedHeight(12)

        self.bar_layout = QHBoxLayout(self)
        self.bar_layout.setContentsMargins(0, 0, 0, 0)
        self.bar_layout.setSpacing(2)

        self.segments = {}

        for category in STORAGE_CATEGORIES:
            segment = QFrame()
            segment.setObjectName(f"storageSegment_{category}")
            segment.setVisible(False)

            self.segments[category] = segment
            self.bar_layout.addWidget(segment)

    def set_values(self, values, colors):
        total = sum(values.values())

        for category, size in values.items():
            segment = self.segments.get(category)
            if not segment:
                continue

            if total <= 0 or size <= 0:
                segment.setVisible(False)
                continue

            color = colors.get(category, "#929BB0")
            segment.setStyleSheet(
                f"background-color: {color}; border-radius: 3px;"
            )
            segment.setVisible(True)
            self.bar_layout.setStretch(
                self.bar_layout.indexOf(segment),
                max(1, int(round(size / total * 1000)))
            )


class ScanWorker(QThread):

    scan_completed = Signal(list)
    scan_error = Signal(str)
    scan_status = Signal(str)
    scan_progress = Signal(int, int, str)
    scan_cancelled = Signal()

    def __init__(self, max_results=50):
        super().__init__()

        self.max_results = max_results
        self.cancelled = False

    def cancel(self):
        self.cancelled = True
        self.requestInterruption()

    def should_cancel(self):
        return (
            self.cancelled
            or self.isInterruptionRequested()
        )

    def report_progress(self, current, total, subject):
        self.scan_progress.emit(
            current,
            total,
            subject
        )

    def run(self):

        try:
            self.scan_status.emit("Connecting to Gmail...")

            service = connect_gmail()

            if self.should_cancel():
                self.scan_cancelled.emit()
                return

            profile = service.users().getProfile(
                userId="me"
            ).execute()

            account_email = profile.get("emailAddress")

            self.scan_status.emit(
                "Retrieving inbox messages..."
            )

            emails = scan_emails(
                service,
                max_results=self.max_results,
                progress_callback=self.report_progress,
                should_cancel=self.should_cancel
            )

            if self.should_cancel():
                self.scan_cancelled.emit()
                return

            self.scan_status.emit(
                "Classifying emails with Claude..."
                if get_api_key()
                else "Classifying emails..."
            )

            emails = classify_emails(emails)

            if self.should_cancel():
                self.scan_cancelled.emit()
                return

            self.scan_status.emit(
                "Evaluating cleanup recommendations..."
            )

            emails = evaluate_emails(emails)

            if self.should_cancel():
                self.scan_cancelled.emit()
                return

            self.scan_status.emit(
                "Saving scan results..."
            )

            save_scan_results(
                emails,
                account_email=account_email
            )

            self.scan_completed.emit(emails)

        except Exception as error:
            self.scan_error.emit(str(error))


class CleanupWorker(QThread):

    cleanup_completed = Signal(dict)
    cleanup_error = Signal(str)
    cleanup_status = Signal(str)

    def __init__(self, action, message_ids):
        super().__init__()
        self.action = action
        self.message_ids = list(message_ids)

    def run(self):
        try:
            self.cleanup_status.emit("Connecting to Gmail...")

            service = connect_gmail()

            if self.action == "trash":
                self.cleanup_status.emit("Moving email to Trash...")
                result = trash_messages(service, self.message_ids)
            elif self.action == "untrash":
                self.cleanup_status.emit("Restoring email from Trash...")
                result = untrash_messages(service, self.message_ids)
            else:
                raise ValueError(f"Unknown cleanup action: {self.action}")

            result["action"] = self.action
            self.cleanup_completed.emit(result)

        except Exception as error:
            self.cleanup_error.emit(str(error))


class StorageWorker(QThread):

    quota_loaded = Signal(dict)
    quota_error = Signal(str)

    def run(self):
        try:
            self.quota_loaded.emit(get_storage_quota())
        except Exception as error:
            self.quota_error.emit(str(error))


class PheasantDashboard(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Pheasant AI")
        self.setMinimumSize(820, 520)

        screen = QApplication.primaryScreen()
        if screen:
            available = screen.availableGeometry()
            width = min(1300, max(820, available.width() - 60))
            height = min(850, max(520, available.height() - 60))
            self.resize(width, height)
        else:
            self.resize(1300, 850)

        self.emails = []
        self.worker = None
        self.cleanup_worker = None
        self.storage_worker = None
        self.last_trashed_ids = []

        self.settings = QSettings("Pheasant", "Pheasant")
        self.theme = self.settings.value("theme", "dark")
        if self.theme not in ("dark", "light"):
            self.theme = "dark"

        self.setup_ui()
        self.apply_styles()
        self.refresh_storage_quota()

    def setup_ui(self):

        scroll_area = QScrollArea()
        scroll_area.setObjectName("mainScrollArea")
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff
        )
        scroll_area.setVerticalScrollBarPolicy(
            Qt.ScrollBarAsNeeded
        )
        self.setCentralWidget(scroll_area)

        central = QWidget()
        central.setObjectName("mainContent")
        scroll_area.setWidget(central)

        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(30, 24, 30, 24)
        main_layout.setSpacing(16)

        # HEADER

        header = QHBoxLayout()
        title_area = QVBoxLayout()

        title = QLabel("Pheasant AI")
        title.setObjectName("title")

        subtitle = QLabel(
            "Intelligent email management and cleanup"
        )
        subtitle.setObjectName("subtitle")
        subtitle.setWordWrap(True)

        title_area.addWidget(title)
        title_area.addWidget(subtitle)

        header.addLayout(title_area)
        header.addStretch()

        fetch_label = QLabel("Fetch:")
        fetch_label.setObjectName("cardTitle")

        self.scan_limit_combo = QComboBox()
        self.scan_limit_combo.setObjectName("scanLimitCombo")
        self.scan_limit_combo.setToolTip(
            "Number of oldest inbox emails to fetch per scan"
        )
        for count in (50, 100, 150):
            self.scan_limit_combo.addItem(f"{count} emails", count)

        saved_limit = self.settings.value("scan_limit", 50)
        try:
            saved_limit = int(saved_limit)
        except (TypeError, ValueError):
            saved_limit = 50

        saved_index = self.scan_limit_combo.findData(saved_limit)
        self.scan_limit_combo.setCurrentIndex(
            saved_index if saved_index >= 0 else 0
        )
        self.scan_limit_combo.currentIndexChanged.connect(
            self.save_scan_limit
        )

        header.addWidget(fetch_label)
        header.addWidget(self.scan_limit_combo)

        self.theme_button = QPushButton("Light Mode")
        self.theme_button.setObjectName("themeButton")
        self.theme_button.clicked.connect(self.toggle_theme)

        self.scan_button = QPushButton("Scan Inbox")
        self.scan_button.setObjectName("primaryButton")
        self.scan_button.clicked.connect(self.start_scan)

        self.cancel_button = QPushButton("Cancel Scan")
        self.cancel_button.setObjectName("dangerButton")
        self.cancel_button.setEnabled(False)
        self.cancel_button.clicked.connect(self.cancel_scan)

        header.addWidget(self.theme_button)
        header.addWidget(self.scan_button)
        header.addWidget(self.cancel_button)

        main_layout.addLayout(header)

        # SUMMARY CARDS

        cards = QHBoxLayout()
        cards.setSpacing(14)

        self.total_card = self.create_card(
            "Total Emails", "0"
        )

        self.cleanup_card = self.create_card(
            "Cleanup Candidates", "0", "cardValueAccent"
        )

        self.review_card = self.create_card(
            "Needs Review", "0", "cardValueDanger"
        )

        self.keep_card = self.create_card(
            "Keep", "0"
        )

        cards.addWidget(self.total_card)
        cards.addWidget(self.cleanup_card)
        cards.addWidget(self.review_card)
        cards.addWidget(self.keep_card)

        main_layout.addLayout(cards)

        # ACCOUNT QUOTA

        quota_frame = QFrame()
        quota_frame.setObjectName("quotaFrame")

        quota_layout = QVBoxLayout(quota_frame)
        quota_layout.setContentsMargins(16, 12, 16, 12)
        quota_layout.setSpacing(8)

        quota_header = QHBoxLayout()
        quota_title = QLabel("Google Account Storage")
        quota_title.setObjectName("sectionTitle")

        self.quota_value_label = QLabel("Loading...")
        self.quota_value_label.setObjectName("storageValue")

        quota_header.addWidget(quota_title)
        quota_header.addStretch()
        quota_header.addWidget(self.quota_value_label)

        self.quota_bar = QProgressBar()
        self.quota_bar.setObjectName("quotaBar")
        self.quota_bar.setRange(0, 100)
        self.quota_bar.setValue(0)
        self.quota_bar.setTextVisible(False)
        self.quota_bar.setFixedHeight(10)

        self.quota_meta_label = QLabel(
            "Checking storage quota..."
        )
        self.quota_meta_label.setObjectName("storageMeta")

        quota_layout.addLayout(quota_header)
        quota_layout.addWidget(self.quota_bar)
        quota_layout.addWidget(self.quota_meta_label)

        main_layout.addWidget(quota_frame)

        # STORAGE

        storage_frame = QFrame()
        storage_frame.setObjectName("storageFrame")

        storage_layout = QVBoxLayout(storage_frame)
        storage_layout.setContentsMargins(16, 12, 16, 12)
        storage_layout.setSpacing(8)

        storage_header = QHBoxLayout()
        storage_title = QLabel("Gmail Storage (Scanned Inbox)")
        storage_title.setObjectName("sectionTitle")

        self.storage_value_label = QLabel("0 B")
        self.storage_value_label.setObjectName("storageValue")

        self.storage_meta_label = QLabel(
            "0 scanned messages"
        )
        self.storage_meta_label.setObjectName("storageMeta")

        storage_header.addWidget(storage_title)
        storage_header.addStretch()
        storage_header.addWidget(self.storage_value_label)

        self.storage_bar = StorageBar()

        self.storage_legend = QGridLayout()
        self.storage_legend.setContentsMargins(0, 2, 0, 0)
        self.storage_legend.setHorizontalSpacing(16)
        self.storage_legend.setVerticalSpacing(4)

        self.legend_labels = {}

        for index, category in enumerate(STORAGE_CATEGORIES):
            cell = QWidget()
            cell_layout = QHBoxLayout(cell)
            cell_layout.setContentsMargins(0, 0, 0, 0)
            cell_layout.setSpacing(6)

            swatch = QFrame()
            swatch.setFixedSize(9, 9)
            swatch.setObjectName(f"legendSwatch_{category}")
            self.legend_labels[category] = {
                "swatch": swatch,
                "label": QLabel(f"{category}: 0 B")
            }
            self.legend_labels[category]["label"].setObjectName(
                "legendLabel"
            )

            cell_layout.addWidget(swatch)
            cell_layout.addWidget(
                self.legend_labels[category]["label"]
            )
            cell_layout.addStretch()

            self.storage_legend.addWidget(
                cell,
                index // 4,
                index % 4
            )

        storage_layout.addLayout(storage_header)
        storage_layout.addWidget(self.storage_meta_label)
        storage_layout.addWidget(self.storage_bar)
        storage_layout.addLayout(self.storage_legend)

        main_layout.addWidget(storage_frame)

        # PROGRESS

        progress_frame = QFrame()
        progress_frame.setObjectName("progressFrame")

        progress_layout = QVBoxLayout(progress_frame)
        progress_layout.setContentsMargins(16, 10, 16, 10)
        progress_layout.setSpacing(8)

        self.progress_label = QLabel("Ready to scan")
        self.progress_label.setObjectName("progressLabel")
        self.progress_label.setWordWrap(True)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)

        progress_layout.addWidget(self.progress_label)
        progress_layout.addWidget(self.progress_bar)

        main_layout.addWidget(progress_frame)

        # EMAIL SECTION

        section_header = QHBoxLayout()

        section_title = QLabel("Inbox Analysis (Oldest First)")
        section_title.setObjectName("sectionTitle")

        section_header.addWidget(section_title)
        section_header.addStretch()

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search emails...")
        self.search_input.setFixedWidth(230)
        self.search_input.textChanged.connect(
            self.filter_emails
        )

        self.category_filter = QComboBox()
        self.category_filter.addItems([
            "All Categories",
            "Important",
            "Promotions",
            "Social",
            "Updates",
            "Newsletters",
            "Potential Spam",
            "Uncertain"
        ])

        self.category_filter.currentTextChanged.connect(
            self.filter_emails
        )

        self.recommendation_filter = QComboBox()
        self.recommendation_filter.addItems([
            "All Recommendations",
            "Cleanup Candidate",
            "Review",
            "Manual Review",
            "Keep"
        ])

        self.recommendation_filter.currentTextChanged.connect(
            self.filter_emails
        )

        section_header.addWidget(self.search_input)
        section_header.addWidget(self.category_filter)
        section_header.addWidget(self.recommendation_filter)

        main_layout.addLayout(section_header)

        # TABLE

        self.table = QTableWidget(0, 5)

        self.table.setHorizontalHeaderLabels([
            "Sender",
            "Subject",
            "Category",
            "Recommendation",
            "Age"
        ])

        table_header = self.table.horizontalHeader()
        table_header.setMinimumSectionSize(90)
        table_header.setSectionResizeMode(
            0, QHeaderView.ResizeToContents
        )
        table_header.setSectionResizeMode(
            1, QHeaderView.Stretch
        )
        table_header.setSectionResizeMode(
            2, QHeaderView.ResizeToContents
        )
        table_header.setSectionResizeMode(
            3, QHeaderView.ResizeToContents
        )
        table_header.setSectionResizeMode(
            4, QHeaderView.ResizeToContents
        )

        self.table.setSelectionBehavior(
            QAbstractItemView.SelectRows
        )

        self.table.setSelectionMode(
            QAbstractItemView.ExtendedSelection
        )

        self.table.setEditTriggers(
            QAbstractItemView.NoEditTriggers
        )

        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setMinimumHeight(200)

        self.table.itemSelectionChanged.connect(
            self.show_email_details
        )

        main_layout.addWidget(self.table, 1)

        cleanup_actions = QHBoxLayout()

        self.select_candidates_button = QPushButton(
            "Select All Cleanup Candidates"
        )
        self.select_candidates_button.clicked.connect(
            self.select_all_cleanup_candidates
        )

        self.clear_selection_button = QPushButton("Clear Selection")
        self.clear_selection_button.clicked.connect(
            self.clear_table_selection
        )

        self.trash_button = QPushButton("Move Selected to Trash")
        self.trash_button.setObjectName("dangerButton")
        self.trash_button.setEnabled(False)
        self.trash_button.clicked.connect(
            self.trash_selected_email
        )

        self.undo_button = QPushButton("Undo Last Trash")
        self.undo_button.setEnabled(False)
        self.undo_button.clicked.connect(
            self.undo_last_trash
        )

        cleanup_actions.addWidget(self.select_candidates_button)
        cleanup_actions.addWidget(self.clear_selection_button)
        cleanup_actions.addStretch()
        cleanup_actions.addWidget(self.undo_button)
        cleanup_actions.addWidget(self.trash_button)

        main_layout.addLayout(cleanup_actions)

        # DETAILS

        details_frame = QFrame()
        details_frame.setObjectName("detailsFrame")

        details_layout = QVBoxLayout(details_frame)
        details_layout.setContentsMargins(16, 12, 16, 12)
        details_layout.setSpacing(8)

        details_title = QLabel("Email Details")
        details_title.setObjectName("sectionTitle")

        self.details = QTextEdit()
        self.details.setReadOnly(True)
        self.details.setMinimumHeight(80)
        self.details.setMaximumHeight(120)

        self.details.setPlaceholderText(
            "Select an email to view its details."
        )

        details_layout.addWidget(details_title)
        details_layout.addWidget(self.details)

        main_layout.addWidget(details_frame)

        # STATUS

        self.status_label = QLabel("Ready.")
        self.status_label.setObjectName("statusLabel")
        self.status_label.setWordWrap(True)

        main_layout.addWidget(self.status_label)

    def create_card(self, title, value, value_style="cardValue"):

        card = QFrame()
        card.setObjectName("summaryCard")

        layout = QVBoxLayout(card)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(4)

        name = QLabel(title)
        name.setObjectName("cardTitle")

        number = QLabel(value)
        number.setObjectName(value_style)

        layout.addWidget(name)
        layout.addWidget(number)

        card.value_label = number

        return card

    def get_palette(self):
        return DARK_PALETTE if self.theme == "dark" else LIGHT_PALETTE

    def apply_styles(self):

        palette = self.get_palette()
        self.setStyleSheet(STYLE_TEMPLATE % palette)
        self.theme_button.setText(
            "Light Mode" if self.theme == "dark" else "Dark Mode"
        )

        if hasattr(self, "legend_labels"):
            self.update_storage_display()
            self.refresh_table_colors()

    def toggle_theme(self):

        self.theme = "light" if self.theme == "dark" else "dark"
        self.settings.setValue("theme", self.theme)
        self.apply_styles()

    def save_scan_limit(self, index):
        limit = self.scan_limit_combo.itemData(index)
        if limit:
            self.settings.setValue("scan_limit", int(limit))

    def refresh_storage_quota(self):

        if self.storage_worker and self.storage_worker.isRunning():
            return

        self.quota_meta_label.setText("Checking storage quota...")
        self.storage_worker = StorageWorker()
        self.storage_worker.quota_loaded.connect(self.quota_loaded)
        self.storage_worker.quota_error.connect(self.quota_failed)
        self.storage_worker.start()

    def quota_loaded(self, quota):

        usage = max(0, int(quota.get("usage", 0) or 0))
        limit = max(0, int(quota.get("limit", 0) or 0))
        free = quota.get("free")

        self.quota_bar.setProperty("high", False)
        self.quota_bar.setRange(0, 100)

        if limit > 0:
            percent = min(100, int(round(usage / limit * 100)))
            self.quota_bar.setValue(percent)
            self.quota_bar.setProperty("high", percent >= 85)
            self.quota_value_label.setText(
                f"{format_storage_size(usage)} / "
                f"{format_storage_size(limit)}"
            )
            free_text = (
                format_storage_size(free)
                if free is not None
                else "Unknown"
            )
            self.quota_meta_label.setText(
                f"{percent}% used • {free_text} free "
                "(Gmail, Drive & Photos)"
            )
        else:
            self.quota_bar.setValue(0)
            self.quota_value_label.setText(
                format_storage_size(usage)
            )
            self.quota_meta_label.setText(
                "Unlimited storage • Gmail, Drive & Photos"
            )

        style = self.quota_bar.style()
        style.unpolish(self.quota_bar)
        style.polish(self.quota_bar)

    def quota_failed(self, message):

        self.quota_bar.setProperty("high", False)
        self.quota_bar.setRange(0, 100)
        self.quota_bar.setValue(0)
        self.quota_value_label.setText("Unavailable")
        self.quota_meta_label.setText(
            "Could not load storage quota. "
            "Enable the Drive API and sign in again."
        )
        print(f"[PHEASANT] Storage quota unavailable: {message}")

    # SCANNING

    def start_scan(self):

        if (
            (self.worker and self.worker.isRunning())
            or (self.cleanup_worker and self.cleanup_worker.isRunning())
        ):
            return

        self.scan_button.setEnabled(False)
        self.cancel_button.setEnabled(True)
        self.trash_button.setEnabled(False)
        self.undo_button.setEnabled(False)
        self.select_candidates_button.setEnabled(False)
        self.clear_selection_button.setEnabled(False)
        self.scan_button.setText("Scanning...")

        self.progress_bar.setRange(0, 0)
        self.progress_label.setText("Connecting to Gmail...")
        self.status_label.setText("Starting email scan...")

        max_results = self.scan_limit_combo.currentData() or 50
        self.worker = ScanWorker(max_results=max_results)

        self.worker.scan_status.connect(
            self.update_status
        )

        self.worker.scan_progress.connect(
            self.update_scan_progress
        )

        self.worker.scan_completed.connect(
            self.scan_completed
        )

        self.worker.scan_error.connect(
            self.scan_failed
        )

        self.worker.scan_cancelled.connect(
            self.scan_was_cancelled
        )

        self.worker.finished.connect(
            self.reset_scan_controls
        )

        self.worker.start()

    def cancel_scan(self):

        if not self.worker or not self.worker.isRunning():
            return

        self.cancel_button.setEnabled(False)

        self.status_label.setText(
            "Cancellation requested. Waiting for the current batch..."
        )

        self.progress_label.setText("Cancelling scan...")

        self.worker.cancel()

    def reset_scan_controls(self):

        self.scan_button.setEnabled(True)
        self.cancel_button.setEnabled(False)
        self.trash_button.setEnabled(bool(self.emails))
        self.undo_button.setEnabled(bool(self.last_trashed_ids))
        self.select_candidates_button.setEnabled(True)
        self.clear_selection_button.setEnabled(True)

        self.scan_button.setText("Scan Inbox")

        self.progress_bar.setRange(0, 100)

    def update_status(self, message):

        self.status_label.setText(message)
        self.progress_label.setText(message)

    def update_scan_progress(self, current, total, subject):

        percentage = int(
            current / total * 100
        ) if total else 0

        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(percentage)

        self.progress_label.setText(
            f"Scanning {current}/{total}: {subject}"
        )

        self.status_label.setText(
            f"Processing email {current} of {total}"
        )

    # RESULTS

    def scan_completed(self, emails):

        self.emails = sort_emails_oldest_first(emails)

        self.update_summary()
        self.populate_table(self.emails)
        self.trash_button.setEnabled(bool(self.emails))

        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(100)

        self.progress_label.setText(
            "Scan completed successfully."
        )

        self.status_label.setText(
            f"Scan completed. {len(emails)} emails analyzed. "
            "Oldest emails shown first. Nothing was modified or deleted."
        )

        self.details.clear()
        self.refresh_storage_quota()

    def scan_failed(self, message):

        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)

        self.progress_label.setText("Scan failed.")
        self.status_label.setText("An error occurred during scanning.")

        QMessageBox.critical(
            self,
            "Pheasant Error",
            message
        )

    def scan_was_cancelled(self):

        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)

        self.progress_label.setText("Scan cancelled.")

        self.status_label.setText(
            "Scan cancelled. Incomplete results were not saved."
        )

    # SUMMARY

    def update_summary(self):

        total = len(self.emails)

        cleanup = sum(
            email.get("cleanup", {}).get("recommendation")
            == "Cleanup Candidate"
            for email in self.emails
        )

        review = sum(
            email.get("cleanup", {}).get("recommendation")
            in ["Review", "Manual Review"]
            for email in self.emails
        )

        keep = sum(
            email.get("cleanup", {}).get("recommendation")
            == "Keep"
            for email in self.emails
        )

        self.total_card.value_label.setText(str(total))
        self.cleanup_card.value_label.setText(str(cleanup))
        self.review_card.value_label.setText(str(review))
        self.keep_card.value_label.setText(str(keep))

        self.update_storage_display()

    def update_storage_display(self):

        palette = self.get_palette()
        colors = palette["categories"]
        values = {
            category: 0 for category in STORAGE_CATEGORIES
        }

        for email in self.emails:
            category = email.get("category", "Uncertain")
            if category not in values:
                category = "Uncertain"
            values[category] += max(
                0,
                int(email.get("size_estimate", 0) or 0)
            )

        total = sum(values.values())

        self.storage_value_label.setText(
            format_storage_size(total)
        )
        self.storage_meta_label.setText(
            f"{len(self.emails)} scanned messages • "
            "estimated from Gmail message sizes"
        )

        for category in STORAGE_CATEGORIES:
            entry = self.legend_labels[category]
            entry["label"].setText(
                f"{category}: {format_storage_size(values[category])}"
            )
            entry["swatch"].setStyleSheet(
                f"background-color: "
                f"{colors.get(category, '#929BB0')}; "
                "border-radius: 2px;"
            )

        self.storage_bar.set_values(values, colors)

    def refresh_table_colors(self):

        palette = self.get_palette()
        colors = palette["categories"]
        recommendation_colors = {
            "Cleanup Candidate": palette["accent"],
            "Review": palette["muted"],
            "Manual Review": palette["danger"],
            "Keep": colors["Updates"]
        }

        for row in range(self.table.rowCount()):
            category_item = self.table.item(row, 2)
            recommendation_item = self.table.item(row, 3)

            if category_item:
                category_item.setForeground(
                    QColor(
                        colors.get(
                            category_item.text(),
                            palette["text"]
                        )
                    )
                )

            if recommendation_item:
                recommendation_item.setForeground(
                    QColor(
                        recommendation_colors.get(
                            recommendation_item.text(),
                            palette["text"]
                        )
                    )
                )

    # TABLE

    def populate_table(self, emails):

        self.table.setRowCount(0)

        for email in emails:

            row = self.table.rowCount()
            self.table.insertRow(row)

            sender = (
                email.get("sender_name")
                or email.get("sender_email")
                or "Unknown"
            )

            subject = email.get("subject") or "(No Subject)"
            category = email.get("category", "Uncertain")

            cleanup = email.get("cleanup", {})

            recommendation = cleanup.get(
                "recommendation",
                "Keep"
            )

            age = cleanup.get("age_days")

            age_text = (
                f"{age} days"
                if age is not None
                else "Unknown"
            )

            values = [
                sender,
                subject,
                category,
                recommendation,
                age_text
            ]

            for column, value in enumerate(values):

                item = QTableWidgetItem(str(value))
                item.setTextAlignment(
                    Qt.AlignVCenter | Qt.AlignLeft
                )
                item.setToolTip(str(value))

                item.setData(
                    Qt.UserRole,
                    email.get("id")
                )

                self.table.setItem(row, column, item)

            self.table.setRowHeight(row, 34)

        self.refresh_table_colors()
        self.filter_emails()

    # FILTERING

    def filter_emails(self):

        search = self.search_input.text().lower()
        category = self.category_filter.currentText()
        recommendation = self.recommendation_filter.currentText()

        for row in range(self.table.rowCount()):

            sender_item = self.table.item(row, 0)
            subject_item = self.table.item(row, 1)
            category_item = self.table.item(row, 2)
            recommendation_item = self.table.item(row, 3)

            if (
                not sender_item
                or not subject_item
                or not category_item
                or not recommendation_item
            ):
                continue

            sender = sender_item.text().lower()
            subject = subject_item.text().lower()
            email_category = category_item.text()
            email_recommendation = recommendation_item.text()

            matches_search = (
                search in sender or search in subject
            )

            matches_category = (
                category == "All Categories"
                or category == email_category
            )

            matches_recommendation = (
                recommendation == "All Recommendations"
                or recommendation == email_recommendation
            )

            self.table.setRowHidden(
                row,
                not (
                    matches_search
                    and matches_category
                    and matches_recommendation
                )
            )

    # DETAILS

    def show_email_details(self):

        selected = self.table.selectedItems()

        if not selected:
            return

        email_id = selected[0].data(Qt.UserRole)

        email = next(
            (
                item for item in self.emails
                if item.get("id") == email_id
            ),
            None
        )

        if not email:
            return

        cleanup = email.get("cleanup", {})
        reasons = cleanup.get("reason", [])

        details = (
            f"Sender: {email.get('sender_email', 'Unknown')}\n"
            f"Subject: {email.get('subject', '(No Subject)')}\n"
            f"Date: {email.get('date', 'Unknown')}\n"
            f"Category: {email.get('category', 'Uncertain')}\n"
            f"Classifier: {email.get('ai_provider', 'heuristic')}\n"
            f"Recommendation: {cleanup.get('recommendation', 'Keep')}\n"
            f"Age: {cleanup.get('age_days', 'Unknown')} days\n"
            f"Reason: {' '.join(reasons)}\n"
        )

        if email.get("ai_reason"):
            details += f"AI Reason: {email['ai_reason']}\n"

        details += f"\nPreview: {email.get('snippet', '')}"

        self.details.setPlainText(details)

    def get_selected_email(self):

        selected = self.table.selectedItems()

        if not selected:
            return None

        email_id = selected[0].data(Qt.UserRole)

        return next(
            (
                item for item in self.emails
                if item.get("id") == email_id
            ),
            None
        )

    def get_selected_emails(self):

        selected_rows = self.table.selectionModel().selectedRows()
        selected = []
        seen = set()

        for index in selected_rows:
            item = self.table.item(index.row(), 0)
            if not item:
                continue

            email_id = item.data(Qt.UserRole)
            if not email_id or email_id in seen:
                continue

            email = next(
                (entry for entry in self.emails if entry.get("id") == email_id),
                None
            )

            if email:
                seen.add(email_id)
                selected.append(email)

        return selected

    def select_all_cleanup_candidates(self):

        self.table.clearSelection()
        first = None
        count = 0

        for row in range(self.table.rowCount()):
            if self.table.isRowHidden(row):
                continue

            item = self.table.item(row, 3)
            if not item or item.text() != "Cleanup Candidate":
                continue

            for col in range(self.table.columnCount()):
                cell = self.table.item(row, col)
                if cell:
                    cell.setSelected(True)

            count += 1
            if first is None:
                first = row

        if first is not None:
            self.table.scrollToItem(self.table.item(first, 0))
            self.status_label.setText(
                f"Selected {count} cleanup candidate(s)."
            )
        else:
            self.status_label.setText("No visible cleanup candidates to select.")

    def clear_table_selection(self):
        self.table.clearSelection()
        self.status_label.setText("Selection cleared.")

    def trash_selected_email(self):

        if (
            (self.worker and self.worker.isRunning())
            or (self.cleanup_worker and self.cleanup_worker.isRunning())
        ):
            return

        selected = self.get_selected_emails()

        if not selected:
            QMessageBox.information(
                self,
                "Pheasant",
                "Select one or more emails first."
            )
            return

        invalid = [
            email for email in selected
            if email.get("cleanup", {}).get("recommendation", "Keep")
            != "Cleanup Candidate"
        ]

        if invalid:
            QMessageBox.warning(
                self,
                "Pheasant Safety Check",
                "Only emails marked as Cleanup Candidate can be moved to Trash.\n"
                f"{len(invalid)} selected email(s) are not Cleanup Candidates."
            )
            return

        message_ids = [email.get("id") for email in selected if email.get("id")]
        if not message_ids:
            return

        preview = "\n".join(
            "- " + (email.get("subject") or "(No Subject)")
            for email in selected[:5]
        )
        if len(selected) > 5:
            preview += f"\n- ...and {len(selected) - 5} more"

        confirm = QMessageBox.question(
            self,
            "Confirm Move to Trash",
            f"Move {len(message_ids)} selected email(s) to Gmail Trash?\n\n"
            f"{preview}\n\n"
            "This is reversible. Pheasant does not permanently delete emails.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if confirm != QMessageBox.Yes:
            return

        self.start_cleanup_action("trash", message_ids)

    def undo_last_trash(self):

        if (
            (self.worker and self.worker.isRunning())
            or (self.cleanup_worker and self.cleanup_worker.isRunning())
        ):
            return

        if not self.last_trashed_ids:
            return

        confirm = QMessageBox.question(
            self,
            "Confirm Undo",
            f"Restore {len(self.last_trashed_ids)} email(s) "
            "from Gmail Trash?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if confirm != QMessageBox.Yes:
            return

        self.start_cleanup_action(
            "untrash",
            list(self.last_trashed_ids)
        )

    def start_cleanup_action(self, action, message_ids):

        self.scan_button.setEnabled(False)
        self.cancel_button.setEnabled(False)
        self.trash_button.setEnabled(False)
        self.undo_button.setEnabled(False)
        self.select_candidates_button.setEnabled(False)
        self.clear_selection_button.setEnabled(False)

        self.progress_bar.setRange(0, 0)
        self.progress_label.setText("Starting cleanup action...")
        self.status_label.setText("Starting cleanup action...")

        self.cleanup_worker = CleanupWorker(action, message_ids)

        self.cleanup_worker.cleanup_status.connect(
            self.update_status
        )

        self.cleanup_worker.cleanup_completed.connect(
            self.cleanup_completed
        )

        self.cleanup_worker.cleanup_error.connect(
            self.cleanup_failed
        )

        self.cleanup_worker.finished.connect(
            self.reset_cleanup_controls
        )

        self.cleanup_worker.start()

    def reset_cleanup_controls(self):

        self.scan_button.setEnabled(True)
        self.cancel_button.setEnabled(False)
        self.trash_button.setEnabled(bool(self.emails))
        self.undo_button.setEnabled(bool(self.last_trashed_ids))
        self.select_candidates_button.setEnabled(True)
        self.clear_selection_button.setEnabled(True)

        self.progress_bar.setRange(0, 100)

    def cleanup_completed(self, result):

        action = result.get("action")
        trashed = result.get("trashed", [])
        restored = result.get("restored", [])
        failed = result.get("failed", [])

        if action == "trash":

            if trashed:
                trashed_set = set(trashed)

                self.emails = [
                    email for email in self.emails
                    if email.get("id") not in trashed_set
                ]

                self.last_trashed_ids = trashed
                self.update_summary()
                self.populate_table(self.emails)
                self.details.clear()

            message = f"Moved {len(trashed)} email(s) to Trash."

        else:

            if restored:
                restored_set = set(restored)

                self.last_trashed_ids = [
                    message_id for message_id in self.last_trashed_ids
                    if message_id not in restored_set
                ]

            message = (
                f"Restored {len(restored)} email(s) from Trash. "
                "Rescan to refresh the list."
            )

        if failed:
            message += f" {len(failed)} failed."

        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(
            100 if not failed else 0
        )
        self.progress_label.setText("Cleanup action finished.")
        self.status_label.setText(message)

        if failed:
            details = "\n".join(
                f"- {item.get('id')}: {item.get('error')}"
                for item in failed[:10]
            )
            QMessageBox.warning(
                self,
                "Pheasant Cleanup",
                message + "\n\n" + details
            )
        else:
            QMessageBox.information(
                self,
                "Pheasant Cleanup",
                message
            )

    def cleanup_failed(self, message):

        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_label.setText("Cleanup action failed.")
        self.status_label.setText("Cleanup action failed.")

        QMessageBox.critical(
            self,
            "Pheasant Error",
            message
        )

    # CLOSE

    def closeEvent(self, event):

        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.worker.wait(2000)

        if self.cleanup_worker and self.cleanup_worker.isRunning():
            self.cleanup_worker.wait(2000)

        event.accept()


def launch_app():

    initialize_database()

    app = QApplication.instance()

    if app is None:
        app = QApplication(sys.argv)

    window = PheasantDashboard()
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(launch_app())
