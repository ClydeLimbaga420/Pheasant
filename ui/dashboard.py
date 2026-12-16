
import sys

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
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
    QProgressBar
)

from core.gmail_client import connect_gmail
from core.email_scanner import scan_emails
from core.email_classifier import classify_emails
from core.cleanup_engine import evaluate_emails
from database.db import initialize_database, save_scan_results


# ==========================================================
# SCAN WORKER
# ==========================================================

class ScanWorker(QThread):

    finished = Signal(list)
    error = Signal(str)
    status = Signal(str)
    progress = Signal(int, int, str)

    def __init__(self, max_results=50):
        super().__init__()

        self.max_results = max_results
        self.cancelled = False

    def cancel(self):
        self.cancelled = True

        # Also request interruption for the worker thread.
        self.requestInterruption()

    def should_cancel(self):
        return self.cancelled or self.isInterruptionRequested()

    def report_progress(self, current, total, subject):
        self.progress.emit(current, total, subject)

    def run(self):

        try:
            self.status.emit("Connecting to Gmail...")

            service = connect_gmail()

            if self.should_cancel():
                self.error.emit("Scan cancelled.")
                return

            profile = service.users().getProfile(
                userId="me"
            ).execute()

            account_email = profile.get("emailAddress")

            self.status.emit("Scanning your inbox...")

            emails = scan_emails(
                service,
                max_results=self.max_results,
                progress_callback=self.report_progress,
                should_cancel=self.should_cancel
            )

            if self.should_cancel():
                self.error.emit("Scan cancelled. Results were not saved.")
                return

            self.status.emit("Classifying emails...")

            emails = classify_emails(emails)

            if self.should_cancel():
                self.error.emit("Scan cancelled. Results were not saved.")
                return

            self.status.emit("Evaluating cleanup recommendations...")

            emails = evaluate_emails(emails)

            if self.should_cancel():
                self.error.emit("Scan cancelled. Results were not saved.")
                return

            self.status.emit("Saving results to database...")

            save_scan_results(
                emails,
                account_email=account_email
            )

            self.finished.emit(emails)

        except Exception as error:
            self.error.emit(str(error))


# ==========================================================
# MAIN DASHBOARD
# ==========================================================

class PheasantDashboard(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Pheasant AI")
        self.resize(1300, 850)
        self.setMinimumSize(950, 650)

        self.emails = []
        self.worker = None

        self.setup_ui()
        self.apply_styles()

    # ======================================================
    # UI SETUP
    # ======================================================

    def setup_ui(self):

        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(28, 24, 28, 24)
        main_layout.setSpacing(18)

        # HEADER
        header = QHBoxLayout()

        title_area = QVBoxLayout()

        title = QLabel("Pheasant AI")
        title.setObjectName("title")

        subtitle = QLabel(
            "Intelligent email management and cleanup"
        )
        subtitle.setObjectName("subtitle")

        title_area.addWidget(title)
        title_area.addWidget(subtitle)

        header.addLayout(title_area)
        header.addStretch()

        self.scan_button = QPushButton("Scan Inbox")
        self.scan_button.setObjectName("primaryButton")
        self.scan_button.clicked.connect(self.start_scan)

        self.cancel_button = QPushButton("Cancel Scan")
        self.cancel_button.setObjectName("dangerButton")
        self.cancel_button.setEnabled(False)
        self.cancel_button.clicked.connect(self.cancel_scan)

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
            "Cleanup Candidates", "0"
        )

        self.review_card = self.create_card(
            "Needs Review", "0"
        )

        self.keep_card = self.create_card(
            "Keep", "0"
        )

        cards.addWidget(self.total_card)
        cards.addWidget(self.cleanup_card)
        cards.addWidget(self.review_card)
        cards.addWidget(self.keep_card)

        main_layout.addLayout(cards)

        # SCANNING PROGRESS
        progress_frame = QFrame()
        progress_frame.setObjectName("progressFrame")

        progress_layout = QVBoxLayout(progress_frame)
        progress_layout.setContentsMargins(14, 10, 14, 10)

        self.progress_label = QLabel("Ready to scan")
        self.progress_label.setObjectName("progressLabel")

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)

        progress_layout.addWidget(self.progress_label)
        progress_layout.addWidget(self.progress_bar)

        main_layout.addWidget(progress_frame)

        # EMAIL SECTION HEADER
        section_header = QHBoxLayout()

        section_title = QLabel("Inbox Analysis")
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

        section_header.addWidget(self.search_input)
        section_header.addWidget(self.category_filter)

        main_layout.addLayout(section_header)

        # EMAIL TABLE
        self.table = QTableWidget(0, 5)

        self.table.setHorizontalHeaderLabels([
            "Sender",
            "Subject",
            "Category",
            "Recommendation",
            "Age"
        ])

        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )

        self.table.setSelectionBehavior(
            QAbstractItemView.SelectRows
        )

        self.table.setSelectionMode(
            QAbstractItemView.SingleSelection
        )

        self.table.setEditTriggers(
            QAbstractItemView.NoEditTriggers
        )

        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)

        self.table.itemSelectionChanged.connect(
            self.show_email_details
        )

        main_layout.addWidget(self.table, 1)

        # EMAIL DETAILS
        details_frame = QFrame()
        details_frame.setObjectName("detailsFrame")

        details_layout = QVBoxLayout(details_frame)

        details_title = QLabel("Email Details")
        details_title.setObjectName("sectionTitle")

        self.details = QTextEdit()
        self.details.setReadOnly(True)

        self.details.setPlaceholderText(
            "Select an email to view its details."
        )

        self.details.setMaximumHeight(150)

        details_layout.addWidget(details_title)
        details_layout.addWidget(self.details)

        main_layout.addWidget(details_frame)

        # STATUS FOOTER
        self.status_label = QLabel(
            "Ready. Connect your Gmail account by scanning your inbox."
        )

        self.status_label.setObjectName("statusLabel")

        main_layout.addWidget(self.status_label)

    # ======================================================
    # SUMMARY CARDS
    # ======================================================

    def create_card(self, title, value):

        card = QFrame()
        card.setObjectName("summaryCard")

        layout = QVBoxLayout(card)

        name = QLabel(title)
        name.setObjectName("cardTitle")

        number = QLabel(value)
        number.setObjectName("cardValue")

        layout.addWidget(name)
        layout.addWidget(number)

        card.value_label = number

        return card

    # ======================================================
    # STYLING
    # ======================================================

    def apply_styles(self):

        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #111318;
                color: #E8EAF0;
                font-family: Segoe UI;
                font-size: 10pt;
            }

            QLabel#title {
                font-size: 27pt;
                font-weight: bold;
                color: #FFFFFF;
            }

            QLabel#subtitle {
                color: #9298A7;
            }

            QLabel#sectionTitle {
                font-size: 15pt;
                font-weight: bold;
                color: #FFFFFF;
            }

            QLabel#statusLabel {
                color: #9298A7;
            }

            QFrame#summaryCard,
            QFrame#detailsFrame,
            QFrame#progressFrame {
                background-color: #1B1F29;
                border: 1px solid #2B303C;
                border-radius: 12px;
            }

            QLabel#cardTitle {
                color: #A3A9B7;
                font-size: 10pt;
            }

            QLabel#cardValue {
                color: #FFFFFF;
                font-size: 23pt;
                font-weight: bold;
            }

            QLabel#progressLabel {
                color: #C4C9D5;
            }

            QPushButton {
                background-color: #292F3B;
                color: white;
                border: none;
                border-radius: 7px;
                padding: 11px 18px;
            }

            QPushButton:hover {
                background-color: #384253;
            }

            QPushButton#primaryButton {
                background-color: #7C5CFC;
                font-weight: bold;
            }

            QPushButton#primaryButton:hover {
                background-color: #9279FF;
            }

            QPushButton#dangerButton {
                background-color: #A83C4B;
                font-weight: bold;
            }

            QPushButton#dangerButton:hover {
                background-color: #C44B5B;
            }

            QPushButton:disabled {
                background-color: #343743;
                color: #858A96;
            }

            QLineEdit, QComboBox {
                background-color: #1B1F29;
                border: 1px solid #343A49;
                border-radius: 7px;
                padding: 9px;
                color: white;
            }

            QComboBox QAbstractItemView {
                background-color: #1B1F29;
                color: white;
                selection-background-color: #493C83;
            }

            QTableWidget {
                background-color: #1B1F29;
                alternate-background-color: #202531;
                border: 1px solid #2B303C;
                border-radius: 9px;
                gridline-color: #2B303C;
                selection-background-color: #493C83;
                selection-color: white;
            }

            QHeaderView::section {
                background-color: #242936;
                color: #AEB4C2;
                padding: 12px;
                border: none;
                font-weight: bold;
            }

            QProgressBar {
                background-color: #292F3B;
                border: none;
                border-radius: 5px;
                height: 12px;
                text-align: center;
                color: white;
            }

            QProgressBar::chunk {
                background-color: #7C5CFC;
                border-radius: 5px;
            }

            QTextEdit {
                background-color: #151922;
                border: 1px solid #303644;
                border-radius: 7px;
                padding: 8px;
                color: #DDE1EA;
            }
        """)

    # ======================================================
    # SCAN CONTROLS
    # ======================================================

    def start_scan(self):

        if self.worker and self.worker.isRunning():
            return

        self.scan_button.setEnabled(False)
        self.cancel_button.setEnabled(True)

        self.scan_button.setText("Scanning...")

        self.progress_bar.setValue(0)
        self.progress_bar.setRange(0, 0)

        self.progress_label.setText(
            "Connecting to Gmail..."
        )

        self.status_label.setText(
            "Starting email scan..."
        )

        self.worker = ScanWorker(max_results=50)

        self.worker.status.connect(
            self.update_status
        )

        self.worker.progress.connect(
            self.update_scan_progress
        )

        self.worker.finished.connect(
            self.scan_completed
        )

        self.worker.error.connect(
            self.scan_failed
        )

        self.worker.finished.connect(
            lambda _: self.reset_scan_controls()
        )

        self.worker.error.connect(
            lambda _: self.reset_scan_controls()
        )

        self.worker.start()

    def cancel_scan(self):

        if not self.worker or not self.worker.isRunning():
            return

        self.cancel_button.setEnabled(False)

        self.status_label.setText(
            "Cancellation requested. Finishing current operation..."
        )

        self.progress_label.setText(
            "Cancelling scan..."
        )

        self.worker.cancel()

    def reset_scan_controls(self):

        self.scan_button.setEnabled(True)
        self.cancel_button.setEnabled(False)

        self.scan_button.setText("Scan Inbox")

        self.progress_bar.setRange(0, 100)

    # ======================================================
    # PROGRESS
    # ======================================================

    def update_status(self, message):

        self.status_label.setText(message)
        self.progress_label.setText(message)

    def update_scan_progress(
        self,
        current,
        total,
        subject
    ):

        percentage = int(
            (current / total) * 100
        ) if total else 0

        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(percentage)

        self.progress_label.setText(
            f"Scanning {current}/{total}: {subject}"
        )

        self.status_label.setText(
            f"Processing email {current} of {total}"
        )

    # ======================================================
    # SCAN RESULTS
    # ======================================================

    def scan_completed(self, emails):

        self.emails = emails

        self.update_summary()
        self.populate_table(self.emails)

        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(100)

        self.progress_label.setText(
            "Scan completed successfully."
        )

        self.status_label.setText(
            f"Scan completed. {len(emails)} emails analyzed. "
            "Nothing was modified or deleted."
        )

        self.details.clear()

    def scan_failed(self, message):

        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)

        if message == "Scan cancelled." or message.startswith(
            "Scan cancelled."
        ):

            self.progress_label.setText(
                "Scan cancelled."
            )

            self.status_label.setText(
                "Scan cancelled. No results from this scan were saved."
            )

            return

        self.progress_label.setText(
            "Scan failed."
        )

        self.status_label.setText(
            "An error occurred during scanning."
        )

        QMessageBox.critical(
            self,
            "Pheasant Error",
            message
        )

    # ======================================================
    # SUMMARY
    # ======================================================

    def update_summary(self):

        total = len(self.emails)

        cleanup = sum(
            email.get("cleanup", {}).get(
                "recommendation"
            ) == "Cleanup Candidate"
            for email in self.emails
        )

        review = sum(
            email.get("cleanup", {}).get(
                "recommendation"
            ) in ["Review", "Manual Review"]
            for email in self.emails
        )

        keep = sum(
            email.get("cleanup", {}).get(
                "recommendation"
            ) == "Keep"
            for email in self.emails
        )

        self.total_card.value_label.setText(
            str(total)
        )

        self.cleanup_card.value_label.setText(
            str(cleanup)
        )

        self.review_card.value_label.setText(
            str(review)
        )

        self.keep_card.value_label.setText(
            str(keep)
        )

    # ======================================================
    # EMAIL TABLE
    # ======================================================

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

            subject = (
                email.get("subject")
                or "(No Subject)"
            )

            category = email.get(
                "category",
                "Uncertain"
            )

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

                item.setData(
                    Qt.UserRole,
                    email.get("id")
                )

                self.table.setItem(
                    row,
                    column,
                    item
                )

        self.filter_emails()

    # ======================================================
    # SEARCH AND FILTER
    # ======================================================

    def filter_emails(self):

        search = self.search_input.text().lower()

        category = self.category_filter.currentText()

        for row in range(self.table.rowCount()):

            sender_item = self.table.item(row, 0)
            subject_item = self.table.item(row, 1)
            category_item = self.table.item(row, 2)

            if not sender_item or not subject_item or not category_item:
                continue

            sender = sender_item.text().lower()
            subject = subject_item.text().lower()
            email_category = category_item.text()

            matches_search = (
                search in sender
                or search in subject
            )

            matches_category = (
                category == "All Categories"
                or category == email_category
            )

            self.table.setRowHidden(
                row,
                not (
                    matches_search
                    and matches_category
                )
            )

    # ======================================================
    # EMAIL DETAILS
    # ======================================================

    def show_email_details(self):

        selected = self.table.selectedItems()

        if not selected:
            return

        email_id = selected[0].data(
            Qt.UserRole
        )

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
            f"Recommendation: {cleanup.get('recommendation', 'Keep')}\n"
            f"Age: {cleanup.get('age_days', 'Unknown')} days\n"
            f"Reason: {' '.join(reasons)}\n\n"
            f"Preview: {email.get('snippet', '')}"
        )

        self.details.setPlainText(details)

    # ======================================================
    # WINDOW CLOSE
    # ======================================================

    def closeEvent(self, event):

        if self.worker and self.worker.isRunning():

            self.worker.cancel()

            self.status_label.setText(
                "Waiting for scan to stop..."
            )

            self.worker.wait()

        event.accept()


# ==========================================================
# APPLICATION ENTRY POINT
# ==========================================================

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
