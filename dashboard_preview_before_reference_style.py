import sys
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QPainter, QPixmap
from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QFrame, QTableWidget,
    QTableWidgetItem, QHeaderView, QMessageBox, QStackedWidget,
)

from connection import SessionLocal
from models import Prisoner, Employee
from modules.prisoners_ui import PrisonerManagementPage
from pathlib import Path


class DashboardBackground(QWidget):
    """Draws the prison photo behind real, interactive Qt widgets."""
    def __init__(self, parent=None):
        super().__init__(parent)
        image_path = Path(__file__).resolve().parent / "assets" / "images" / "prison_dashboard_bg.jpg"
        self.background_pixmap = QPixmap(str(image_path))

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        if not self.background_pixmap.isNull():
            scaled = self.background_pixmap.scaled(
                self.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation
            )
            x = (scaled.width() - self.width()) // 2
            y = (scaled.height() - self.height()) // 2
            painter.drawPixmap(0, 0, scaled, x, y, self.width(), self.height())
        else:
            painter.fillRect(self.rect(), QColor("#09271D"))
        painter.fillRect(self.rect(), QColor(3, 20, 14, 105))
        painter.end()


class DashboardPreview(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Prison Management System")
        self.setMinimumSize(1100, 700)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        self.central = DashboardBackground()
        self.central.setObjectName("dashboardCentral")
        self.setCentralWidget(self.central)

        self.root = QHBoxLayout(self.central)
        self.root.setContentsMargins(24, 22, 24, 22)
        self.root.setSpacing(20)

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
            QMainWindow { background: #061A14; }
            QWidget {
                font-family: Tahoma;
                color: #F5F1E7;
            }
            QStackedWidget#pages { background: transparent; border: none; }

            QFrame#sidebar {
                background: rgba(5, 27, 19, 245);
                border: 1px solid #786744;
                border-radius: 20px;
            }
            QFrame#brandPanel {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #123F2E, stop:1 #0B2C21);
                border: 1px solid #92794D;
                border-radius: 15px;
            }
            QLabel#brand {
                color: #E8C98F;
                font-size: 19px;
                font-weight: bold;
                padding: 5px;
            }
            QLabel#brandSub {
                color: #B9C9BC;
                font-size: 11px;
                letter-spacing: 1px;
            }
            QLabel#sideCaption {
                color: #8EA99A;
                font-size: 11px;
                font-weight: bold;
                padding: 12px 8px 3px 8px;
            }
            QPushButton#nav {
                color: #E9E8DE;
                background: transparent;
                border: 1px solid transparent;
                border-radius: 11px;
                padding: 13px 15px;
                min-height: 24px;
                text-align: right;
                font-size: 14px;
            }
            QPushButton#nav:hover {
                background: #123B2C;
                border-color: #45664F;
            }
            QPushButton#nav:checked {
                color: #FFE9BE;
                background: #18523A;
                border: 1px solid #C7A66D;
                font-weight: bold;
            }
            QPushButton#exit {
                color: #D9C9A8;
                background: #102D22;
                border: 1px solid #65583D;
                border-radius: 10px;
                padding: 12px;
                min-height: 22px;
            }
            QPushButton#exit:hover {
                background: #4A2925;
                border-color: #B77A68;
                color: #FFF0E9;
            }

            QLabel#pageTitle {
                color: #F0D5A2;
                font-size: 29px;
                font-weight: bold;
            }
            QLabel#pageSubtitle {
                color: #AFC2B5;
                font-size: 12px;
            }
            QFrame#stat {
                background: rgba(8, 42, 29, 238);
                border: 1px solid #6F6448;
                border-radius: 16px;
            }
            QFrame#statAccent {
                background: #C6A66D;
                border: none;
                border-radius: 2px;
                max-width: 4px;
            }
            QLabel#statTitle {
                color: #D8DFD5;
                font-size: 13px;
                font-weight: bold;
            }
            QLabel#statValue {
                color: #F0D09A;
                font-size: 37px;
                font-weight: bold;
            }
            QLabel#statNote {
                color: #91AA9A;
                font-size: 11px;
            }
            QFrame#hero {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #164A35, stop:1 #0B3023);
                border: 1px solid #A78B59;
                border-radius: 18px;
            }
            QLabel#heroEyebrow {
                color: #D7B879;
                font-size: 12px;
                font-weight: bold;
            }
            QLabel#heroTitle {
                color: #FFF2D7;
                font-size: 24px;
                font-weight: bold;
            }
            QLabel#heroText {
                color: #C3D2C7;
                font-size: 13px;
            }
            QFrame#infoPanel {
                background: rgba(7, 35, 25, 238);
                border: 1px solid #5D6549;
                border-radius: 16px;
            }
            QLabel#panelTitle {
                color: #E6C58D;
                font-size: 16px;
                font-weight: bold;
                padding-bottom: 5px;
            }
            QLabel#panelText {
                color: #B7C9BC;
                font-size: 12px;
            }
            QLabel#miniValue {
                color: #F0D09A;
                font-size: 22px;
                font-weight: bold;
            }
            QPushButton#quickAction, QPushButton#action {
                color: #FFF8E9;
                background: #176344;
                border: 1px solid #C5A66D;
                border-radius: 10px;
                padding: 11px 17px;
                min-height: 22px;
                font-weight: bold;
            }
            QPushButton#quickAction:hover, QPushButton#action:hover {
                background: #207A53;
                border-color: #E5C58D;
            }
            QTableWidget#dataTable {
                background: rgba(8, 42, 29, 238);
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
                background: #09251B;
                color: #E1C18A;
                padding: 12px 8px;
                border: none;
                border-bottom: 1px solid #806B43;
                font-weight: bold;
                font-size: 13px;
            }
            QScrollBar:vertical {
                background: #08231A; width: 10px; margin: 3px; border-radius: 5px;
            }
            QScrollBar::handle:vertical {
                background: #806B43; min-height: 28px; border-radius: 5px;
            }
            QScrollBar::handle:vertical:hover { background: #D0AE72; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
            QScrollBar:horizontal {
                background: #08231A; height: 10px; margin: 3px; border-radius: 5px;
            }
            QScrollBar::handle:horizontal {
                background: #806B43; min-width: 28px; border-radius: 5px;
            }
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
        """)

        self.show_home()

    def build_sidebar(self):
        frame = QFrame()
        frame.setObjectName("sidebar")
        frame.setFixedWidth(258)

        layout = QVBoxLayout(frame)
        layout.setContentsMargins(15, 17, 15, 16)
        layout.setSpacing(9)

        brand_panel = QFrame()
        brand_panel.setObjectName("brandPanel")
        brand_layout = QVBoxLayout(brand_panel)
        brand_layout.setContentsMargins(8, 16, 8, 16)
        brand_layout.setSpacing(6)

        brand = QLabel("PRISON MANAGEMENT\nSYSTEM")
        brand.setObjectName("brand")
        brand.setAlignment(Qt.AlignmentFlag.AlignCenter)
        brand_sub = QLabel("ADMINISTRATION")
        brand_sub.setObjectName("brandSub")
        brand_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        brand_layout.addWidget(brand)
        brand_layout.addWidget(brand_sub)
        layout.addWidget(brand_panel)

        caption = QLabel("القائمة الرئيسية")
        caption.setObjectName("sideCaption")
        layout.addWidget(caption)

        self.home_button = self.nav_button("⌂   الرئيسية", self.show_home)
        self.prisoners_button = self.nav_button("▣   إدارة النزلاء", self.show_prisoners)
        self.employees_button = self.nav_button("♙   إدارة الموظفين", self.show_employees)

        layout.addWidget(self.home_button)
        layout.addWidget(self.prisoners_button)
        layout.addWidget(self.employees_button)
        layout.addStretch()

        footer = QLabel("نظام إدارة السجن")
        footer.setObjectName("brandSub")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(footer)

        logout = QPushButton("إغلاق لوحة التحكم")
        logout.setObjectName("exit")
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

    def build_home_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(3, 3, 3, 3)
        layout.setSpacing(17)

        header = QVBoxLayout()
        header.setSpacing(5)
        title = QLabel("لوحة التحكم الرئيسية")
        title.setObjectName("pageTitle")
        subtitle = QLabel("نظرة عامة على بيانات وإحصائيات نظام إدارة السجن")
        subtitle.setObjectName("pageSubtitle")
        header.addWidget(title)
        header.addWidget(subtitle)
        layout.addLayout(header)

        stats = self.load_statistics()
        row = QHBoxLayout()
        row.setSpacing(13)
        cards = [
            ("إجمالي النزلاء", stats[0], "كل السجلات المسجلة"),
            ("النزلاء النشطون", stats[1], "بحالة نشطة"),
            ("إجمالي الموظفين", stats[2], "كل الموظفين المسجلين"),
            ("الموظفون النشطون", stats[3], "بحالة نشطة"),
        ]

        for name, value, note in cards:
            card = QFrame()
            card.setObjectName("stat")
            box = QHBoxLayout(card)
            box.setContentsMargins(15, 15, 15, 15)
            box.setSpacing(12)

            accent = QFrame()
            accent.setObjectName("statAccent")
            accent.setFixedWidth(4)
            box.addWidget(accent)

            content = QVBoxLayout()
            content.setSpacing(7)
            label = QLabel(name)
            label.setObjectName("statTitle")
            number = QLabel(str(value))
            number.setObjectName("statValue")
            note_label = QLabel(note)
            note_label.setObjectName("statNote")
            content.addWidget(label)
            content.addWidget(number)
            content.addWidget(note_label)
            content.addStretch()
            box.addLayout(content, 1)
            card.setMinimumHeight(150)
            row.addWidget(card, 1)

        layout.addLayout(row)

        hero = QFrame()
        hero.setObjectName("hero")
        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(25, 22, 25, 22)
        hero_layout.setSpacing(10)

        eyebrow = QLabel("مرحباً بك")
        eyebrow.setObjectName("heroEyebrow")
        welcome = QLabel("إدارة أكثر وضوحاً وتنظيماً")
        welcome.setObjectName("heroTitle")
        description = QLabel(
            "يمكنك من خلال لوحة التحكم الوصول إلى سجلات النزلاء والموظفين "
            "ومتابعة البيانات المسجلة في النظام."
        )
        description.setObjectName("heroText")
        description.setWordWrap(True)
        hero_layout.addWidget(eyebrow)
        hero_layout.addWidget(welcome)
        hero_layout.addWidget(description)

        actions = QHBoxLayout()
        actions.setSpacing(10)
        prisoners_action = QPushButton("فتح إدارة النزلاء")
        prisoners_action.setObjectName("quickAction")
        prisoners_action.setCursor(Qt.CursorShape.PointingHandCursor)
        prisoners_action.clicked.connect(self.show_prisoners)
        employees_action = QPushButton("فتح إدارة الموظفين")
        employees_action.setObjectName("quickAction")
        employees_action.setCursor(Qt.CursorShape.PointingHandCursor)
        employees_action.clicked.connect(self.show_employees)
        actions.addWidget(prisoners_action)
        actions.addWidget(employees_action)
        actions.addStretch()
        hero_layout.addLayout(actions)
        layout.addWidget(hero)

        lower = QHBoxLayout()
        lower.setSpacing(13)

        summary = QFrame()
        summary.setObjectName("infoPanel")
        summary_layout = QVBoxLayout(summary)
        summary_layout.setContentsMargins(20, 18, 20, 18)
        summary_layout.setSpacing(9)
        summary_title = QLabel("ملخص النظام")
        summary_title.setObjectName("panelTitle")
        summary_text = QLabel("إحصائيات السجلات الحالية")
        summary_text.setObjectName("panelText")
        summary_layout.addWidget(summary_title)
        summary_layout.addWidget(summary_text)

        values = QHBoxLayout()
        for label_text, value in (
            ("النزلاء", stats[0]),
            ("الموظفون", stats[2]),
        ):
            item = QVBoxLayout()
            value_label = QLabel(str(value))
            value_label.setObjectName("miniValue")
            caption = QLabel(label_text)
            caption.setObjectName("panelText")
            item.addWidget(value_label)
            item.addWidget(caption)
            values.addLayout(item)
        values.addStretch()
        summary_layout.addLayout(values)
        lower.addWidget(summary, 1)

        note_panel = QFrame()
        note_panel.setObjectName("infoPanel")
        note_layout = QVBoxLayout(note_panel)
        note_layout.setContentsMargins(20, 18, 20, 18)
        note_layout.setSpacing(9)
        note_title = QLabel("تنقّل سريع")
        note_title.setObjectName("panelTitle")
        note_text = QLabel(
            "استخدم القائمة الجانبية أو أزرار الوصول السريع للانتقال بين أقسام النظام."
        )
        note_text.setObjectName("panelText")
        note_text.setWordWrap(True)
        note_layout.addWidget(note_title)
        note_layout.addWidget(note_text)
        note_layout.addStretch()
        lower.addWidget(note_panel, 1)

        layout.addLayout(lower)
        layout.addStretch()
        return page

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
        refresh.setCursor(Qt.CursorShape.PointingHandCursor)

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
