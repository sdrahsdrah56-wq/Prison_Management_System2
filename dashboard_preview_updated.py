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
from modules.archive_ui import ArchiveManagementPage
from modules.medical_ui import MedicalManagementPage
from modules.military_ui import MilitaryManagementPage
from pathlib import Path
from modules.employees_ui import EmployeeManagementPage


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
        self.employees_page = EmployeeManagementPage()
        self.archive_page = ArchiveManagementPage()
        self.medical_page = MedicalManagementPage()
        self.military_page = MilitaryManagementPage()
        

        self.pages.addWidget(self.home_page)
        self.pages.addWidget(self.prisoners_page)
        self.pages.addWidget(self.employees_page)
        self.pages.addWidget(self.archive_page)
        self.pages.addWidget(self.medical_page)
        self.pages.addWidget(self.military_page)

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
                color: #F0D19A;
                font-size: 29px;
                font-weight: bold;
                padding: 2px 4px 4px 4px;
            }
            QLabel#pageSubtitle {
                color: #AFC2B5;
                font-size: 12px;
            }
            QFrame#stat {
                background: rgba(5, 39, 27, 242);
                border: 1px solid #B49A65;
                border-radius: 16px;
            }
            QFrame#stat:hover {
                border: 1px solid #E3C47F;
                background: rgba(10, 53, 37, 246);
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
                font-size: 36px;
                font-weight: bold;
            }
            QLabel#statNote {
                color: #D4D9CF;
                font-size: 10px;
            }
            QLabel#statIcon {
                color: #E4C47F;
                font-size: 43px;
                font-weight: bold;
                min-width: 48px;
            }
            QFrame#hero {
                background: rgba(7, 43, 29, 238);
                border: 1px solid #C5A66D;
                border-radius: 17px;
            }
            QLabel#heroEmblem {
                color: #D9B86F;
                background: rgba(4, 32, 22, 150);
                border: 2px solid #B99A5F;
                border-radius: 56px;
                font-size: 66px;
                min-width: 108px;
                min-height: 108px;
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

            QPushButton#collapse {
                color: #E8C98F;
                background: #102D22;
                border: 1px solid #65583D;
                border-radius: 10px;
                padding: 10px;
                min-height: 25px;
                font-weight: bold;
            }
            QPushButton#collapse:hover { background: #18523A; }

            QPushButton#groupNav {
                color: #E9E8DE;
                background: #102D22;
                border: 1px solid transparent;
                border-radius: 10px;
                padding: 11px 12px;
                min-height: 25px;
                text-align: right;
                font-size: 14px;
            }
            QPushButton#groupNav:hover,
            QPushButton#groupNav:checked {
                background: #18523A;
                border: 1px solid #C7A66D;
                color: #FFE9BE;
            }

            QPushButton#subNav {
                color: #C9D5CB;
                background: rgba(15, 48, 35, 180);
                border: 1px solid transparent;
                border-radius: 8px;
                padding: 8px 24px;
                text-align: right;
                font-size: 12px;
            }
            QPushButton#subNav:hover,
            QPushButton#subNav:checked {
                background: #1B6245;
                border: 1px solid #C7A66D;
                color: #FFFFFF;
            }
        """)

        self.show_home()

    def build_sidebar(self):
        frame = QFrame()
        frame.setObjectName("sidebar")
        frame.setFixedWidth(258)

        layout = QVBoxLayout(frame)
        layout.setContentsMargins(12, 15, 12, 15)
        layout.setSpacing(8)
        self.sidebar_layout = layout
        self.sidebar_collapsed = False

        self.collapse_button = QPushButton("☰   تصغير القائمة")
        self.collapse_button.setObjectName("collapse")
        self.collapse_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.collapse_button.clicked.connect(self.toggle_sidebar)
        layout.addWidget(self.collapse_button)

        self.brand_panel = QFrame()
        self.brand_panel.setObjectName("brandPanel")
        brand_layout = QVBoxLayout(self.brand_panel)
        brand_layout.setContentsMargins(8, 14, 8, 14)
        brand_layout.setSpacing(5)

        self.brand = QLabel("PRISON MANAGEMENT\\nSYSTEM")
        self.brand.setObjectName("brand")
        self.brand.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.brand_sub = QLabel("ADMINISTRATION")
        self.brand_sub.setObjectName("brandSub")
        self.brand_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)

        brand_layout.addWidget(self.brand)
        brand_layout.addWidget(self.brand_sub)
        layout.addWidget(self.brand_panel)

        self.sidebar_caption = QLabel("القائمة الرئيسية")
        self.sidebar_caption.setObjectName("sideCaption")
        layout.addWidget(self.sidebar_caption)

        self.home_button = self.nav_button("⌂   الرئيسية", self.show_home)
        layout.addWidget(self.home_button)

        self.prisoners_group = self.create_sidebar_group(
            "♟   إدارة النزلاء",
            [
                ("▥   بيانات النزلاء", self.show_prisoners),
                ("▤   أرشيف النزلاء", self.show_archive),
            ],
            "♟"
        )
        self.employees_group = self.create_sidebar_group(
            "♜   إدارة الموظفين",
            [("♜   الموظفون", self.show_employees)],
            "♜"
        )
        self.medical_group = self.create_sidebar_group(
            "⚕   الإدارة الطبية",
            [("⚕   السجلات الطبية", self.show_medical)],
            "⚕"
        )
        self.military_group = self.create_sidebar_group(
            "⚔   الإدارة العسكرية والأمنية",
            [("⚔   إدارة العناصر والرتب", self.show_military)],
            "⚔"
        )

        layout.addStretch()

        self.sidebar_footer = QLabel("نظام إدارة السجن")
        self.sidebar_footer.setObjectName("brandSub")
        self.sidebar_footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.sidebar_footer)

        self.logout_button = QPushButton("⇦   إغلاق لوحة التحكم")
        self.logout_button.setObjectName("exit")
        self.logout_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.logout_button.clicked.connect(self.close)
        layout.addWidget(self.logout_button)

        return frame

    def create_sidebar_group(self, title, items, icon):
        group_widget = QWidget()
        group_layout = QVBoxLayout(group_widget)
        group_layout.setContentsMargins(0, 0, 0, 0)
        group_layout.setSpacing(3)

        header = QPushButton(title + "   ⌄")
        header.setObjectName("groupNav")
        header.setCheckable(True)
        header.setCursor(Qt.CursorShape.PointingHandCursor)
        header.setMinimumHeight(47)

        children = []
        for label, callback in items:
            button = QPushButton(label)
            button.setObjectName("subNav")
            button.setCheckable(True)
            button.setAutoExclusive(False)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setMinimumHeight(40)
            button.clicked.connect(callback)
            group_layout.addWidget(button)
            button.hide()
            children.append(button)

        header.clicked.connect(
            lambda checked, child_buttons=children:
            self.handle_group_click(child_buttons, checked)
        )

        group_layout.insertWidget(0, header)
        self.sidebar_layout.addWidget(group_widget)

        return {
            "widget": group_widget,
            "header": header,
            "children": children,
            "title": title,
            "icon": icon,
        }

    def handle_group_click(self, buttons, expanded):
        if self.sidebar_collapsed:
            self.toggle_sidebar()
        for button in buttons:
            button.setVisible(expanded)

    def toggle_sidebar(self):
        self.sidebar_collapsed = not self.sidebar_collapsed

        groups = [
            self.prisoners_group,
            self.employees_group,
            self.medical_group,
            self.military_group,
        ]

        if self.sidebar_collapsed:
            self.sidebar.setFixedWidth(76)
            self.collapse_button.setText("☰")
            self.collapse_button.setToolTip("توسيع القائمة")
            self.brand.setText("🏛")
            self.brand_sub.hide()
            self.sidebar_caption.hide()
            self.sidebar_footer.hide()
            self.logout_button.setText("⇦")
            self.logout_button.setToolTip("إغلاق لوحة التحكم")
            self.home_button.setText("⌂")
            self.home_button.setToolTip("الرئيسية")

            for group in groups:
                group["header"].setText(group["icon"])
                group["header"].setToolTip(group["title"])
                for child in group["children"]:
                    child.hide()
        else:
            self.sidebar.setFixedWidth(258)
            self.collapse_button.setText("☰   تصغير القائمة")
            self.collapse_button.setToolTip("تصغير القائمة")
            self.brand.setText("PRISON MANAGEMENT\\nSYSTEM")
            self.brand_sub.show()
            self.sidebar_caption.show()
            self.sidebar_footer.show()
            self.logout_button.setText("⇦   إغلاق لوحة التحكم")
            self.logout_button.setToolTip("")
            self.home_button.setText("⌂   الرئيسية")
            self.home_button.setToolTip("")

            for group in groups:
                group["header"].setText(group["title"] + "   ⌄")
                group["header"].setToolTip("")
                for child in group["children"]:
                    child.setVisible(group["header"].isChecked())

    def nav_button(self, text, callback):
        button = QPushButton(text)
        button.setObjectName("nav")
        button.setCheckable(True)
        button.setAutoExclusive(False)
        button.setMinimumHeight(48)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(callback)
        return button

    def build_home_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(16)

        title_row = QHBoxLayout()
        title_row.addStretch()
        title = QLabel("لوحة التحكم الرئيسية")
        title.setObjectName("pageTitle")
        title_row.addWidget(title)
        layout.addLayout(title_row)

        stats = self.load_statistics()
        cards = [
            ("إجمالي النزلاء", stats[0], "جميع النزلاء المسجلين", "♟"),
            ("النزلاء النشطون", stats[1], "النزلاء ذوو الحالة النشطة", "▥"),
            ("إجمالي الموظفين", stats[2], "جميع الموظفين المسجلين", "♜"),
            ("الموظفون النشطون", stats[3], "الموظفون ذوو الحالة النشطة", "✓"),
        ]

        stats_row = QHBoxLayout()
        stats_row.setSpacing(12)
        for name, value, note, icon_text in cards:
            card = QFrame()
            card.setObjectName("stat")
            card.setMinimumHeight(142)
            card_layout = QHBoxLayout(card)
            card_layout.setContentsMargins(14, 12, 14, 12)
            card_layout.setSpacing(10)

            icon = QLabel(icon_text)
            icon.setObjectName("statIcon")
            icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
            icon.setMinimumWidth(52)
            card_layout.addWidget(icon)

            content = QVBoxLayout()
            content.setSpacing(5)
            label = QLabel(name)
            label.setObjectName("statTitle")
            label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            number = QLabel(str(value))
            number.setObjectName("statValue")
            number.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            note_label = QLabel(note)
            note_label.setObjectName("statNote")
            note_label.setWordWrap(True)
            note_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            content.addWidget(label)
            content.addWidget(number)
            content.addWidget(note_label)
            content.addStretch()
            card_layout.addLayout(content, 1)
            stats_row.addWidget(card, 1)

        layout.addLayout(stats_row)

        hero = QFrame()
        hero.setObjectName("hero")
        hero.setMinimumHeight(145)
        hero_layout = QHBoxLayout(hero)
        hero_layout.setContentsMargins(22, 15, 22, 15)
        hero_layout.setSpacing(18)

        hero_content = QVBoxLayout()
        hero_content.setSpacing(9)
        welcome = QLabel("مرحباً بك في نظام إدارة السجن")
        welcome.setObjectName("heroTitle")
        welcome.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        description = QLabel("استخدم القائمة الجانبية للوصول إلى بيانات النزلاء والموظفين.")
        description.setObjectName("heroText")
        description.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        description.setWordWrap(True)
        hero_content.addStretch()
        hero_content.addWidget(welcome)
        hero_content.addWidget(description)
        hero_content.addStretch()
        hero_layout.addLayout(hero_content, 1)

        emblem = QLabel("⚖")
        emblem.setObjectName("heroEmblem")
        emblem.setAlignment(Qt.AlignmentFlag.AlignCenter)
        emblem.setFixedSize(112, 112)
        hero_layout.addWidget(emblem)

        layout.addWidget(hero)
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

    def set_active_nav(self, active_button):
        buttons = [
            self.home_button,
            *self.prisoners_group["children"],
            *self.employees_group["children"],
            *self.medical_group["children"],
            *self.military_group["children"],
        ]

        for button in buttons:
            button.setChecked(button is active_button)

        groups = [
            self.prisoners_group,
            self.employees_group,
            self.medical_group,
            self.military_group,
        ]
        for group in groups:
            if active_button in group["children"]:
                group["header"].setChecked(True)
                if not self.sidebar_collapsed:
                    for child in group["children"]:
                        child.show()
            else:
                group["header"].setChecked(False)
                for child in group["children"]:
                    child.hide()

    def show_home(self):
        self.pages.setCurrentWidget(self.home_page)
        self.set_active_nav(self.home_button)

    def show_prisoners(self):
        self.prisoners_page.load_prisoners()
        self.pages.setCurrentWidget(self.prisoners_page)
        self.set_active_nav(self.prisoners_button)

    def show_archive(self):
        self.pages.setCurrentWidget(self.archive_page)
        self.set_active_nav(self.archive_button)

    def show_medical(self):
        self.pages.setCurrentWidget(self.medical_page)
        self.set_active_nav(self.medical_button)
    def show_military(self):
        self.pages.setCurrentWidget(self.military_page)
        self.set_active_nav(self.military_button)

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
