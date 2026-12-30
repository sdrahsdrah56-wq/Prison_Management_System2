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
        self.root.setContentsMargins(22, 20, 22, 20)
        self.root.setSpacing(18)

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
                color: #F7F3E8;
            }

            QWidget#dashboardCentral {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 1,
                    stop: 0 #061B14,
                    stop: 0.58 #09271D,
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
                background-color: #0B2A20;
                border: 1px solid #806B43;
                border-radius: 15px;
            }

            QFrame#sidebar {
                background-color: #08231A;
                border: 1px solid #6F6040;
            }

            QLabel#brand {
                color: #E1C18A;
                font-size: 18px;
                font-weight: bold;
                letter-spacing: 1px;
                padding: 12px 8px;
                border-bottom: 1px solid #344D3D;
            }

            QLabel#pageTitle {
                color: #E1C18A;
                font-size: 27px;
                font-weight: bold;
                padding: 8px 4px 10px 4px;
            }

            QLabel#statTitle {
                color: #E8E2D4;
                font-size: 14px;
                font-weight: bold;
            }

            QLabel#statValue {
                color: #E5C58D;
                font-size: 34px;
                font-weight: bold;
            }

            QLabel#muted {
                color: #B9C9BE;
                font-size: 12px;
            }

            QPushButton#nav {
                color: #EDE9DD;
                background-color: transparent;
                border: 1px solid transparent;
                border-radius: 10px;
                padding: 12px 14px;
                text-align: right;
                font-size: 14px;
            }

            QPushButton#nav:hover {
                background-color: #123D2D;
                border: 1px solid #526C50;
            }

            QPushButton#nav:checked {
                color: #F8E9C9;
                background-color: #174A34;
                border: 1px solid #D0AE72;
                font-weight: bold;
            }

            QPushButton#action {
                color: #FFF8E9;
                background-color: #147A50;
                border: 1px solid #C6A66D;
                border-radius: 9px;
                padding: 10px 20px;
                min-height: 20px;
                font-weight: bold;
            }

            QPushButton#action:hover {
                background-color: #19865A;
                border-color: #E1C18A;
            }

            QPushButton#action:pressed {
                background-color: #0B5C3B;
            }

            QTableWidget#dataTable {
                background-color: #0D3023;
                alternate-background-color: #102D22;
                color: #F7F3E8;
                gridline-color: #294B38;
                border: 1px solid #806B43;
                border-radius: 10px;
                selection-background-color: #1A6546;
                selection-color: #FFFFFF;
                outline: 0;
            }

            QTableWidget#dataTable::item {
                padding: 8px 6px;
                border-bottom: 1px solid #244533;
            }

            QHeaderView::section {
                background-color: #09251B;
                color: #E1C18A;
                padding: 12px 8px;
                border: none;
                border-bottom: 1px solid #806B43;
                font-weight: bold;
                font-size: 13px;
            }

            QScrollBar:vertical {
                background: #08231A;
                width: 10px;
                margin: 3px;
                border-radius: 5px;
            }

            QScrollBar::handle:vertical {
                background: #806B43;
                min-height: 28px;
                border-radius: 5px;
            }

            QScrollBar::handle:vertical:hover {
                background: #D0AE72;
            }

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                height: 0;
            }

            QScrollBar:horizontal {
                background: #08231A;
                height: 10px;
                margin: 3px;
                border-radius: 5px;
            }

            QScrollBar::handle:horizontal {
                background: #806B43;
                min-width: 28px;
                border-radius: 5px;
            }

            QScrollBar::add-line:horizontal,
            QScrollBar::sub-line:horizontal {
                width: 0;
            }
        """)

        self.show_home()

    # --------------------------------
    # Sidebar
    # --------------------------------

    def build_sidebar(self):
        frame = QFrame()
        frame.setObjectName("sidebar")
        frame.setFixedWidth(248)

        layout = QVBoxLayout(frame)
        layout.setContentsMargins(14, 18, 14, 16)
        layout.setSpacing(10)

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
        logout.setMinimumHeight(46)
        logout.setCursor(Qt.CursorShape.PointingHandCursor)
        logout.clicked.connect(self.close)
        layout.addWidget(logout)

        return frame

    def nav_button(self, text, callback):
        button = QPushButton(text)
        button.setObjectName("nav")
        button.setCheckable(True)
        button.setMinimumHeight(48)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(callback)
        return button

    # --------------------------------
    # Home Page
    # --------------------------------

    def build_home_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(16)

        title = QLabel("لوحة التحكم الرئيسية")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        stats = self.load_statistics()
        row = QHBoxLayout()
        row.setSpacing(12)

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
            box.setContentsMargins(18, 16, 18, 16)
            box.setSpacing(8)
            card.setMinimumHeight(132)

            a = QLabel(name)
            a.setObjectName("statTitle")
            b = QLabel(str(value))
            b.setObjectName("statValue")
            b.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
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
        panel_layout.setContentsMargins(22, 18, 22, 18)
        panel_layout.setSpacing(8)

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
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(14)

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
        table.setObjectName("dataTable")
        table.setAlternatingRowColors(True)
        table.setShowGrid(False)
        table.setWordWrap(False)
        table.setCornerButtonEnabled(False)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table.verticalHeader().setVisible(False)
        table.verticalHeader().setDefaultSectionSize(46)
        table.horizontalHeader().setMinimumHeight(48)
        table.horizontalHeader().setHighlightSections(False)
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
            arabic_headers = {
                "id": "الرقم",
                "full_name": "الاسم الكامل",
                "name": "الاسم",
                "national_number": "الرقم الوطني",
                "national_id": "الرقم الوطني",
                "username": "اسم المستخدم",
                "job_title": "المسمى الوظيفي",
                "phone": "رقم الهاتف",
                "status": "الحالة",
                "crime": "الجريمة",
                "age": "العمر",
                "sentence": "الحكم",
                "prison_number": "رقم الزنزانة",
                "cell_number": "رقم الزنزانة",
            }
            table.setHorizontalHeaderLabels([
                arabic_headers.get(column.name, column.name.replace("_", " ").title())
                for column in columns
            ])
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