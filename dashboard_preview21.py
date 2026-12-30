import sys
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QFrame, QTableWidget,
    QTableWidgetItem, QHeaderView, QMessageBox, QStackedWidget,
)

from connection import SessionLocal
from models import Prisoner, Employee
from modules.prisoners_ui import PrisonerManagementPage


class DashboardPreview(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Prison Management System")
        self.setMinimumSize(1100, 700)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        self.central = QWidget()
        self.central.setObjectName("dashboardCentral")
        self.setCentralWidget(self.central)

        # استبدال صورة الخلفية الزرقاء القديمة بخلفية زمردية نظيفة.
        # الصورة القديمة كانت تحتوي عناصر واجهة مرسومة داخلها.
        self.root = QHBoxLayout(self.central)
        self.root.setContentsMargins(18, 18, 18, 18)
        self.root.setSpacing(14)

        self.sidebar = self.build_sidebar()
        self.root.addWidget(self.sidebar)

        self.pages = QStackedWidget()
        self.pages.setObjectName("pages")
        self.root.addWidget(self.pages, 1)

        self.home_page = self.build_home_page()
        self.prisoners_page = PrisonerManagementPage()
        self.employees_page = self.build_table_page("إدارة الموظفين")

        self.pages.addWidget(self.home_page)
        self.pages.addWidget(self.prisoners_page)
        self.pages.addWidget(self.employees_page)

        self.setStyleSheet("""
            QMainWindow {
                background-color: #061B14;
            }

            QWidget {
                font-family: Tahoma;
                color: #FFF4DC;
            }

            QWidget#dashboardCentral {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 1,
                    stop: 0 #061B14,
                    stop: 0.55 #0A2A1E,
                    stop: 1 #103B2B
                );
            }

            QStackedWidget#pages {
                background: transparent;
                border: none;
            }

            QFrame#sidebar,
            QFrame#panel,
            QFrame#stat {
                background-color: #0B291E;
                border: 1px solid #8F7448;
                border-radius: 14px;
            }

            QFrame#sidebar {
                background-color: #09251B;
            }

            QLabel#brand {
                color: #D7B477;
                font-size: 19px;
                font-weight: bold;
                padding: 14px;
            }

            QLabel#pageTitle {
                color: #D7B477;
                font-size: 24px;
                font-weight: bold;
                padding: 8px;
            }

            QLabel#statTitle {
                color: #E7E0CF;
                font-size: 14px;
            }

            QLabel#statValue {
                color: #E2C58E;
                font-size: 30px;
                font-weight: bold;
            }

            QLabel#muted {
                color: #C8D5CA;
                font-size: 12px;
            }

            QPushButton#nav {
                color: #FFF4DC;
                background-color: transparent;
                border: 1px solid transparent;
                border-radius: 9px;
                padding: 13px;
                text-align: right;
                font-size: 14px;
            }

            QPushButton#nav:hover,
            QPushButton#nav:checked {
                color: #FFF4DC;
                background-color: #174A34;
                border: 1px solid #D7B477;
            }

            QPushButton#action {
                color: #FFF4DC;
                background-color: #147A50;
                border: 1px solid #D7B477;
                border-radius: 8px;
                padding: 9px 18px;
                font-weight: bold;
            }

            QPushButton#action:hover {
                background-color: #1B9663;
            }

            QPushButton#action:pressed {
                background-color: #0B5C3B;
            }

            QTableWidget {
                background-color: #103426;
                alternate-background-color: #0B291E;
                color: #FFF4DC;
                gridline-color: #315442;
                border: 1px solid #8F7448;
                border-radius: 8px;
                selection-background-color: #147A50;
                selection-color: #FFF4DC;
            }

            QTableWidget::item {
                padding: 5px;
            }

            QHeaderView::section {
                background-color: #09251B;
                color: #D7B477;
                padding: 9px;
                border: 1px solid #315442;
                font-weight: bold;
            }

            QScrollBar:vertical {
                background: #09251B;
                width: 10px;
                margin: 2px;
                border-radius: 5px;
            }

            QScrollBar::handle:vertical {
                background: #8F7448;
                min-height: 24px;
                border-radius: 5px;
            }

            QScrollBar::handle:vertical:hover {
                background: #D7B477;
            }

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                height: 0;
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

        brand = QLabel("Prison Management\nSystem")
        brand.setObjectName("brand")
        brand.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(brand)

        self.home_button = self.nav_button("الرئيسية", self.show_home)
        self.prisoners_button = self.nav_button("إدارة النزلاء", self.show_prisoners)
        self.employees_button = self.nav_button("إدارة الموظفين", self.show_employees)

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

        title = QLabel("لوحة التحكم الرئيسية")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        stats = self.load_statistics()
        row = QHBoxLayout()

        cards = [
            ("إجمالي النزلاء", stats[0], "جميع النزلاء المسجلين"),
            ("النزلاء النشطون", stats[1], "النزلاء ذوو الحالة النشطة"),
            ("إجمالي الموظفين", stats[2], "جميع الموظفين المسجلين"),
            ("الموظفون النشطون", stats[3], "الموظفون ذوو الحالة النشطة"),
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

        welcome = QLabel("مرحباً بك في نظام إدارة السجن")
        welcome.setStyleSheet("""
            color: #FFF4DC;
            font-size: 20px;
            font-weight: bold;
            padding: 15px;
        """)

        desc = QLabel(
            "استخدم القائمة الجانبية للوصول "
            "إلى بيانات النزلاء والموظفين."
        )
        desc.setStyleSheet("color: #C8D5CA; padding: 10px;")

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

        refresh = QPushButton("تحديث البيانات")
        refresh.setObjectName("action")

        bar = QHBoxLayout()
        bar.addStretch()
        bar.addWidget(refresh)
        layout.addLayout(bar)

        table = QTableWidget()
        table.setAlternatingRowColors(True)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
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
                db.query(Prisoner).filter(Prisoner.status == "Active").count(),
                db.query(Employee).count(),
                db.query(Employee).filter(Employee.status == "Active").count(),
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
                column for column in model.__table__.columns
                if not (model is Employee and column.name == "password")
            ]

            table.clear()
            table.setColumnCount(len(columns))
            table.setHorizontalHeaderLabels([column.name for column in columns])
            table.setRowCount(len(records))

            for row, record in enumerate(records):
                for col, column in enumerate(columns):
                    value = getattr(record, column.name, "")
                    item = QTableWidgetItem("" if value is None else str(value))
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                    table.setItem(row, col, item)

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
            button.setChecked(button is active)

    def show_home(self):
        self.pages.setCurrentWidget(self.home_page)
        self.set_active_nav(self.home_button)

    def show_prisoners(self):
        self.prisoners_page.load_prisoners()
        self.pages.setCurrentWidget(self.prisoners_page)
        self.set_active_nav(self.prisoners_button)

    def show_employees(self):
        self.load_records(Employee, self.employees_page.table)

        try:
            self.employees_page.refresh_button.clicked.disconnect()
        except TypeError:
            pass

        self.employees_page.refresh_button.clicked.connect(
            lambda: self.load_records(Employee, self.employees_page.table)
        )

        self.pages.setCurrentWidget(self.employees_page)
        self.set_active_nav(self.employees_button)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setFont(QFont("Tahoma", 10))

    window = DashboardPreview()
    window.showFullScreen()

    sys.exit(app.exec())
