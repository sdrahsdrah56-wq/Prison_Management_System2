import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QFrame,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QMessageBox,
    QStackedWidget,
)

from connection import SessionLocal
from models import Prisoner, Employee
from modules.prisoners_ui import PrisonerManagementPage


BASE_DIR = Path(__file__).resolve().parent

BACKGROUND_PATH = (
    BASE_DIR / "assets" / "images" / "main_background.png"
)


class DashboardPreview(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Prison Management System")
        self.setMinimumSize(1100, 700)

        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        self.central = QWidget()
        self.setCentralWidget(self.central)

        self.background = QPixmap(str(BACKGROUND_PATH))

        self.background_label = QLabel(self.central)
        self.background_label.setScaledContents(True)

        self.root = QHBoxLayout(self.central)
        self.root.setContentsMargins(18, 18, 18, 18)
        self.root.setSpacing(14)

        self.sidebar = self.build_sidebar()
        self.root.addWidget(self.sidebar)

        self.pages = QStackedWidget()
        self.root.addWidget(self.pages, 1)

        self.home_page = self.build_home_page()

        # صفحة إدارة السجناء الجديدة
        self.prisoners_page = PrisonerManagementPage()

        # صفحة إدارة الموظفين القديمة
        self.employees_page = self.build_table_page(
            "إدارة الموظفين"
        )

        self.pages.addWidget(self.home_page)
        self.pages.addWidget(self.prisoners_page)
        self.pages.addWidget(self.employees_page)

        self.setStyleSheet("""
            QMainWindow {
                background: #101b2b;
            }

            QWidget {
                font-family: Tahoma;
            }

            QFrame#sidebar,
            QFrame#panel,
            QFrame#stat {
                background: rgba(12, 25, 42, 238);
                border: 1px solid #b88a43;
                border-radius: 14px;
            }

            QLabel#brand {
                color: #e5bd75;
                font-size: 19px;
                font-weight: bold;
                padding: 14px;
            }

            QLabel#pageTitle {
                color: #f5e5c6;
                font-size: 24px;
                font-weight: bold;
                padding: 8px;
            }

            QLabel#statTitle {
                color: #d8dce3;
                font-size: 14px;
            }

            QLabel#statValue {
                color: #e5bd75;
                font-size: 30px;
                font-weight: bold;
            }

            QLabel#muted {
                color: #c4cbd4;
                font-size: 12px;
            }

            QPushButton#nav {
                color: #f5f1e9;
                background: transparent;
                border: 1px solid transparent;
                border-radius: 9px;
                padding: 13px;
                text-align: right;
                font-size: 14px;
            }

            QPushButton#nav:hover,
            QPushButton#nav:checked {
                background: rgba(184, 138, 67, 55);
                border: 1px solid #b88a43;
            }

            QPushButton#action {
                color: #172235;
                background: #d2a65e;
                border: none;
                border-radius: 8px;
                padding: 9px 18px;
                font-weight: bold;
            }

            QPushButton#action:hover {
                background: #e3bd7d;
            }

            QTableWidget {
                background: #f8f8f8;
                alternate-background-color: #edf0f4;
                color: #1b2635;
                gridline-color: #d6dbe2;
                border: 1px solid #b88a43;
                border-radius: 8px;
            }

            QHeaderView::section {
                background: #172a42;
                color: #f3dfbd;
                padding: 9px;
                border: none;
                font-weight: bold;
            }
        """)

        self.show_home()

    # --------------------------------
    # Sidebar
    # --------------------------------

    def build_sidebar(self):

        frame = QFrame()
        frame.setObjectName("sidebar")
        frame.setFixedWidth(220)

        layout = QVBoxLayout(frame)

        brand = QLabel(
            "Prison Management\nSystem"
        )

        brand.setObjectName("brand")

        brand.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        layout.addWidget(brand)

        self.home_button = self.nav_button(
            "الرئيسية",
            self.show_home
        )

        self.prisoners_button = self.nav_button(
            "إدارة النزلاء",
            self.show_prisoners
        )

        self.employees_button = self.nav_button(
            "إدارة الموظفين",
            self.show_employees
        )

        layout.addWidget(self.home_button)
        layout.addWidget(self.prisoners_button)
        layout.addWidget(self.employees_button)

        layout.addStretch()

        logout = QPushButton("إغلاق لوحة التحكم")
        logout.setObjectName("nav")
        logout.clicked.connect(self.close)

        layout.addWidget(logout)

        return frame

    def nav_button(self, text, callback):

        button = QPushButton(text)

        button.setObjectName("nav")
        button.setCheckable(True)

        button.clicked.connect(callback)

        return button

    # --------------------------------
    # Home Page
    # --------------------------------

    def build_home_page(self):

        page = QWidget()

        layout = QVBoxLayout(page)

        title = QLabel(
            "لوحة التحكم الرئيسية"
        )

        title.setObjectName("pageTitle")

        layout.addWidget(title)

        stats = self.load_statistics()

        row = QHBoxLayout()

        cards = [
            (
                "إجمالي النزلاء",
                stats[0],
                "جميع النزلاء المسجلين"
            ),
            (
                "النزلاء النشطون",
                stats[1],
                "النزلاء ذوو الحالة النشطة"
            ),
            (
                "إجمالي الموظفين",
                stats[2],
                "جميع الموظفين المسجلين"
            ),
            (
                "الموظفون النشطون",
                stats[3],
                "الموظفون ذوو الحالة النشطة"
            ),
        ]

        for name, value, note in cards:

            card = QFrame()
            card.setObjectName("stat")

            box = QVBoxLayout(card)

            a = QLabel(name)
            a.setObjectName("statTitle")

            b = QLabel(str(value))
            b.setObjectName("statValue")

            c = QLabel(note)
            c.setObjectName("muted")

            box.addWidget(a)
            box.addWidget(b)
            box.addWidget(c)

            row.addWidget(card, 1)

        layout.addLayout(row)

        panel = QFrame()
        panel.setObjectName("panel")

        panel_layout = QVBoxLayout(panel)

        welcome = QLabel(
            "مرحباً بك في نظام إدارة السجن"
        )

        welcome.setStyleSheet("""
            color: #f5e5c6;
            font-size: 20px;
            font-weight: bold;
            padding: 15px;
        """)

        desc = QLabel(
            "استخدم القائمة الجانبية للوصول "
            "إلى بيانات النزلاء والموظفين."
        )

        desc.setStyleSheet("""
            color: #ffffff;
            padding: 10px;
        """)

        panel_layout.addWidget(welcome)
        panel_layout.addWidget(desc)

        layout.addWidget(panel)
        layout.addStretch()

        return page

    # --------------------------------
    # Data Pages
    # --------------------------------

    def build_table_page(self, title_text):

        page = QWidget()

        layout = QVBoxLayout(page)

        title = QLabel(title_text)
        title.setObjectName("pageTitle")

        layout.addWidget(title)

        refresh = QPushButton(
            "تحديث البيانات"
        )

        refresh.setObjectName("action")

        bar = QHBoxLayout()

        bar.addStretch()
        bar.addWidget(refresh)

        layout.addLayout(bar)

        table = QTableWidget()

        table.setAlternatingRowColors(True)

        table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )

        table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        table.verticalHeader().setVisible(False)

        layout.addWidget(table)

        page.table = table
        page.refresh_button = refresh

        return page

    # --------------------------------
    # Database Statistics
    # --------------------------------

    def load_statistics(self):

        db = SessionLocal()

        try:

            return (
                db.query(Prisoner).count(),

                db.query(Prisoner)
                .filter(Prisoner.status == "Active")
                .count(),

                db.query(Employee).count(),

                db.query(Employee)
                .filter(Employee.status == "Active")
                .count(),
            )

        except Exception as error:

            print("DATABASE ERROR:", error)

            return ("—", "—", "—", "—")

        finally:

            db.close()

    # --------------------------------
    # Load Records
    # --------------------------------

    def load_records(self, model, table):

        db = SessionLocal()

        try:

            records = db.query(model).all()

            columns = [
                column
                for column in model.__table__.columns
                if not (
                    model is Employee
                    and column.name == "password"
                )
            ]

            table.clear()

            table.setColumnCount(
                len(columns)
            )

            table.setHorizontalHeaderLabels([
                column.name
                for column in columns
            ])

            table.setRowCount(
                len(records)
            )

            for row, record in enumerate(records):

                for col, column in enumerate(columns):

                    value = getattr(
                        record,
                        column.name,
                        ""
                    )

                    item = QTableWidgetItem(
                        "" if value is None else str(value)
                    )

                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignCenter
                    )

                    table.setItem(
                        row,
                        col,
                        item
                    )

        except Exception as error:

            QMessageBox.critical(
                self,
                "خطأ في قاعدة البيانات",
                f"تعذّر تحميل البيانات:\n{error}"
            )

        finally:

            db.close()

    # --------------------------------
    # Navigation
    # --------------------------------

    def set_active_nav(self, active):

        for button in (
            self.home_button,
            self.prisoners_button,
            self.employees_button
        ):

            button.setChecked(
                button is active
            )

    def show_home(self):

        self.pages.setCurrentWidget(
            self.home_page
        )

        self.set_active_nav(
            self.home_button
        )

    # --------------------------------
    # Prisoners Page
    # --------------------------------

    def show_prisoners(self):

        # تحديث بيانات السجناء
        self.prisoners_page.load_prisoners()

        # عرض صفحة إدارة السجناء الجديدة
        self.pages.setCurrentWidget(
            self.prisoners_page
        )

        # تفعيل زر إدارة السجناء
        self.set_active_nav(
            self.prisoners_button
        )

    # --------------------------------
    # Employees Page
    # --------------------------------

    def show_employees(self):

        self.load_records(
            Employee,
            self.employees_page.table
        )

        try:
            self.employees_page.refresh_button.clicked.disconnect()
        except TypeError:
            pass

        self.employees_page.refresh_button.clicked.connect(
            lambda: self.load_records(
                Employee,
                self.employees_page.table
            )
        )

        self.pages.setCurrentWidget(
            self.employees_page
        )

        self.set_active_nav(
            self.employees_button
        )

    # --------------------------------
    # Resize
    # --------------------------------

    def resizeEvent(self, event):

        super().resizeEvent(event)

        if not self.background.isNull():

            self.background_label.setGeometry(
                self.central.rect()
            )

            self.background_label.setPixmap(
                self.background.scaled(
                    self.central.size(),
                    Qt.AspectRatioMode.IgnoreAspectRatio,
                    Qt.TransformationMode.SmoothTransformation
                )
            )

            self.background_label.lower()


if __name__ == "__main__":

    app = QApplication(sys.argv)

    app.setFont(
        QFont("Tahoma", 10)
    )

    window = DashboardPreview()

    window.showFullScreen()

    sys.exit(app.exec())