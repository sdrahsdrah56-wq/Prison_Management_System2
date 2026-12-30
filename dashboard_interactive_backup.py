import sys
from pathlib import Path

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QLabel,
    QHBoxLayout,
    QBoxLayout
)

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap, QFont

from connection import SessionLocal
from models import Prisoner, Employee

from ui.components.qt_stat_card import StatCard
from ui.qt_theme import QtTheme


BASE_DIR = Path(__file__).resolve().parent

BACKGROUND_PATH = (
    BASE_DIR / "assets" / "images" / "main_background.png"
)


class DashboardPreview(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("نظام إدارة المؤسسات الإصلاحية")
        self.setMinimumSize(1100, 700)

        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        self.central = QWidget()
        self.setCentralWidget(self.central)

        self.background = QPixmap(str(BACKGROUND_PATH))

        if self.background.isNull():
            raise FileNotFoundError(
                f"Background not found: {BACKGROUND_PATH}"
            )

        self.background_label = QLabel(self.central)
        self.background_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        # Create cards before displaying the window
        self.create_statistics()

        self.update_layers()

    # --------------------------------
    # Database Statistics
    # --------------------------------

    def load_statistics(self):

        db = SessionLocal()

        try:
            prisoners = db.query(Prisoner).count()

            active_prisoners = (
                db.query(Prisoner)
                .filter(Prisoner.status == "Active")
                .count()
            )

            employees = db.query(Employee).count()

            active_employees = (
                db.query(Employee)
                .filter(Employee.status == "Active")
                .count()
            )

            return (
                prisoners,
                active_prisoners,
                employees,
                active_employees
            )

        except Exception as error:
            print("DATABASE ERROR:", error)
            return ("—", "—", "—", "—")

        finally:
            db.close()

    # --------------------------------
    # Statistics Cards
    # --------------------------------

    def create_statistics(self):

        values = self.load_statistics()

        self.cards_overlay = QWidget(self.central)

        self.cards_overlay.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground
        )

        self.cards_overlay.setStyleSheet(
            "background: transparent;"
        )

        layout = QHBoxLayout(self.cards_overlay)

        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)

        layout.setDirection(
            QBoxLayout.Direction.RightToLeft
        )

        cards = [

            StatCard(
                "الموظفون النشطون",
                values[3],
                "الموظفون ذوو الحالة النشطة",
                "✓",
                QtTheme.INFO
            ),

            StatCard(
                "إجمالي الموظفين",
                values[2],
                "جميع الموظفين المسجلين",
                "♟",
                QtTheme.GOLD
            ),

            StatCard(
                "النزلاء النشطون",
                values[1],
                "النزلاء ذوو الحالة النشطة",
                "●",
                QtTheme.SUCCESS
            ),

            StatCard(
                "إجمالي النزلاء",
                values[0],
                "جميع النزلاء المسجلين",
                "♙",
                QtTheme.PRIMARY
            )

        ]

        self.stat_cards = cards

        for card in cards:
            card.setLayoutDirection(
                Qt.LayoutDirection.RightToLeft
            )
            layout.addWidget(card, 1)

    # --------------------------------
    # Background and Card Positions
    # --------------------------------

    def update_layers(self):

        if not hasattr(self, "cards_overlay"):
            return

        width = self.central.width()
        height = self.central.height()

        self.background_label.setGeometry(
            0, 0, width, height
        )

        scaled_image = self.background.scaled(
            self.background_label.size(),
            Qt.AspectRatioMode.IgnoreAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )

        self.background_label.setPixmap(scaled_image)

        # Start cards after the left sidebar
        x = int(width * 0.145)

        # Available dashboard content width
        cards_width = int(width * 0.835)

        y = int(height * 0.19)
        cards_height = int(height * 0.20)

        self.cards_overlay.setGeometry(
            x,
            y,
            cards_width,
            cards_height
        )

        self.background_label.lower()
        self.cards_overlay.raise_()

    # --------------------------------
    # Window Resize
    # --------------------------------

    def resizeEvent(self, event):

        super().resizeEvent(event)
        self.update_layers()


if __name__ == "__main__":

    app = QApplication(sys.argv)
    app.setFont(QFont("Tahoma", 10))

    window = DashboardPreview()
    window.showFullScreen()

    sys.exit(app.exec())
