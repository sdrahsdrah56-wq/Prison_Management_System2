# SIDEBAR_HOVER_BUILD = "2026-12-13-HOVER-01"
# SIDEBAR_GOLD_ICONS_BUILD = "2026-12-13-GOLD-ICONS-01"
# ORGANIZATION_UI_BUILD = "2026-12-16-ORG-01"
# EMPLOYEE_SHIFTS_UI_BUILD = "2026-12-17-SHIFTS-01"
# ATTENDANCE_UI_BUILD = "2026-12-17-ATTENDANCE-01"
import sys
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QFont, QPainter, QPixmap, QIcon, QPen
from PySide6.QtCore import QRectF, QTimer
from PySide6.QtGui import QColor, QCursor
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QFrame, QTableWidget,
    QTableWidgetItem, QHeaderView, QMessageBox, QStackedWidget, QTabWidget,
)

from connection import SessionLocal
from models import Prisoner, Employee
from modules.prisoners_ui import PrisonerManagementPage
from modules.archive_ui import ArchiveManagementPage
from modules.medical_ui import MedicalManagementPage
from modules.military_ui import MilitaryManagementPage
from modules.court_ui import CourtManagementPage
from modules.cells_ui import CellManagementPage
from modules.organization_ui import OrganizationManagementPage
from modules.employee_shifts_ui import EmployeeShiftsPage
from modules.attendance_ui import AttendanceManagementPage
from modules.employee_leaves_ui import EmployeeLeavesPage
from pathlib import Path
from modules.employees_ui import EmployeeManagementPage
from modules.reports_ui import ReportsStatisticsPage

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


class HoverSidebar(QFrame):
    """Sidebar whose hover state is checked against the whole sidebar area."""
    def __init__(self, dashboard):
        super().__init__(dashboard)
        self.dashboard = dashboard
        self.setMouseTracking(True)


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

        # Polling the global cursor position avoids child-widget enter/leave gaps.
        self.sidebar_hover_timer = QTimer(self)
        self.sidebar_hover_timer.setInterval(60)
        self.sidebar_hover_timer.timeout.connect(self.update_sidebar_hover)
        self.sidebar_hover_timer.start()

        self.pages = QStackedWidget()
        self.pages.setObjectName("pages")
        self.root.addWidget(self.pages, 1)

        self.home_page = self.build_home_page()
        self.prisoners_page = PrisonerManagementPage()
        self.employees_page = EmployeeManagementPage()
        self.archive_page = ArchiveManagementPage()
        self.medical_page = MedicalManagementPage()
        self.military_page = MilitaryManagementPage()
        self.court_page = CourtManagementPage()
        self.cells_page = CellManagementPage()
        self.organization_page = OrganizationManagementPage()
        self.employee_shifts_page = EmployeeShiftsPage()
        self.attendance_page = AttendanceManagementPage()
        self.employee_leaves_page = EmployeeLeavesPage()
        self.reports_page = ReportsStatisticsPage()

        # جمع الحضور والإجازات ضمن صفحة واحدة بتبويبين
        self.staff_affairs_page = QTabWidget()
        self.staff_affairs_page.addTab(self.attendance_page, "الحضور والغياب")
        self.staff_affairs_page.addTab(self.employee_leaves_page, "إجازات الموظفين")

        self.pages.addWidget(self.home_page)
        self.pages.addWidget(self.prisoners_page)
        self.pages.addWidget(self.employees_page)
        self.pages.addWidget(self.archive_page)
        self.pages.addWidget(self.medical_page)
        self.pages.addWidget(self.military_page)
        self.pages.addWidget(self.court_page)
        self.pages.addWidget(self.cells_page)
        self.pages.addWidget(self.organization_page)
        self.pages.addWidget(self.employee_shifts_page)
        self.pages.addWidget(self.staff_affairs_page)
        self.pages.addWidget(self.reports_page)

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
                color: #F2EBDD;
                background: transparent;
                border: 1px solid transparent;
                border-radius: 12px;
                padding: 9px 12px;
                min-height: 34px;
                text-align: right;
                font-size: 14px;
                font-weight: 600;
            }
            QPushButton#nav:hover {
                background: #123B2C;
                border-color: #45664F;
            }
            QPushButton#nav:checked {
                color: #FFE9BE;
                background: #18523A;
                border: 1px solid #D8B66F;
                font-weight: bold;
            }
            QPushButton#exit {
                color: #E8D8B9;
                background: #102D22;
                border: 1px solid #806B43;
                border-radius: 11px;
                padding: 9px 12px;
                min-height: 30px;
                font-size: 14px;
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
        """)

        self.show_home()

    def build_sidebar(self):
        frame = HoverSidebar(self)
        frame.setObjectName("sidebar")
        frame.setFixedWidth(76)
        frame.setMouseTracking(True)

        layout = QVBoxLayout(frame)
        layout.setContentsMargins(9, 17, 9, 16)
        layout.setSpacing(10)

        brand_panel = QFrame()
        brand_panel.setObjectName("brandPanel")
        brand_panel.setMinimumHeight(104)
        brand_layout = QVBoxLayout(brand_panel)
        brand_layout.setContentsMargins(8, 10, 8, 10)
        brand_layout.setSpacing(4)

        brand = QLabel("⚖")
        brand.setObjectName("brand")
        brand.setAlignment(Qt.AlignmentFlag.AlignCenter)
        brand.setWordWrap(True)
        brand.setMinimumHeight(52)
        brand.setStyleSheet("font-size: 16px; color: #E2BC75; font-weight: bold;")
        brand_sub = QLabel("ADMINISTRATION")
        brand_sub.setObjectName("brandSub")
        brand_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        brand_layout.addWidget(brand)
        brand_layout.addWidget(brand_sub)
        layout.addWidget(brand_panel)

        caption = QLabel("القائمة الرئيسية")
        caption.setObjectName("sideCaption")
        layout.addWidget(caption)

        self.home_button = self.nav_button("", self.show_home)
        self.prisoners_button = self.nav_button("", self.show_prisoners)
        self.employees_button = self.nav_button("", self.show_employees)
        self.cells_button = self.nav_button("", self.show_cells)
        self.organization_button = self.nav_button("", self.show_organization)
        self.employee_shifts_button = self.nav_button("", self.show_employee_shifts)
        self.attendance_button = self.nav_button("", self.show_staff_affairs) 
        self.reports_button = self.nav_button("", self.show_reports)
        self.archive_button = self.nav_button("", self.show_archive)
        self.medical_button = self.nav_button("", self.show_medical)
        self.military_button = self.nav_button("", self.show_military)
        self.court_button = self.nav_button("", self.show_court)

        self._sidebar_nav_items = [
            (self.home_button, "home", "الرئيسية"),
            (self.prisoners_button, "prisoners", "إدارة النزلاء"),
            (self.employees_button, "employees", "إدارة الموظفين"),
            (self.cells_button, "cells", "إدارة الزنزانات"),
            (self.organization_button, "organization", "التنظيم الإداري"),
            (self.employee_shifts_button, "shifts", "المناوبات والورديات"),
            (self.attendance_button, "attendance", "شؤون دوام الموظفين"),
            (self.reports_button, "reports", "التقارير والإحصائيات"),
            (self.archive_button, "archive", "أرشيف النزلاء"),
            (self.medical_button, "medical", "الإدارة الطبية"),
            (self.military_button, "military", "الإدارة العسكرية والأمنية"),
            (self.court_button, "court", "القضايا والمحاكم"),
        ]
        self._sidebar_brand = brand
        self._sidebar_brand_sub = brand_sub
        self._sidebar_caption = caption

        for button, icon_name, label in self._sidebar_nav_items:
            button.setProperty("fullLabel", label)
            button.setProperty("iconName", icon_name)
            button.setIcon(self.make_sidebar_icon(icon_name))
            # Keep the icon on the left of the Arabic label.
            button.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
            button.setIconSize(QSize(33, 33))
            button.setText("")
            button.setToolTip(label)
            button.setMinimumHeight(58)
            button.setStyleSheet("text-align: center; padding: 7px 0;")
            layout.addWidget(button)

        layout.addStretch()
        footer = QLabel("نظام إدارة السجن")
        footer.setObjectName("brandSub")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._sidebar_footer = footer
        layout.addWidget(footer)

        logout = QPushButton("")
        logout.setObjectName("exit")
        logout.setIcon(self.make_sidebar_icon("logout"))
        logout.setIconSize(QSize(25, 25))
        logout.setToolTip("إغلاق لوحة التحكم")
        logout.setCursor(Qt.CursorShape.PointingHandCursor)
        logout.clicked.connect(self.close)
        self._sidebar_logout = logout
        layout.addWidget(logout)

        self._sidebar_expanded = False
        self._sidebar_brand_sub.hide()
        self._sidebar_caption.hide()
        self._sidebar_footer.hide()
        return frame

    def make_sidebar_icon(self, icon_name, size=36):
        """Create crisp, matching gold line icons without external icon packages."""
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.GlobalColor.transparent)

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.scale(size / 32.0, size / 32.0)

        pen = QPen(QColor("#E2BC75"))
        pen.setWidthF(2.25)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)

        if icon_name == "home":
            painter.drawLine(5, 15, 16, 5)
            painter.drawLine(16, 5, 27, 15)
            painter.drawRoundedRect(QRectF(8, 14, 16, 13), 2, 2)
            painter.drawLine(14, 27, 14, 19)
            painter.drawLine(14, 19, 18, 19)
            painter.drawLine(18, 19, 18, 27)
        elif icon_name == "prisoners":
            painter.drawEllipse(QRectF(12, 4, 8, 8))
            painter.drawEllipse(QRectF(2.5, 9, 6.5, 6.5))
            painter.drawEllipse(QRectF(23, 9, 6.5, 6.5))
            painter.drawArc(QRectF(7, 14, 18, 16), 0, 180 * 16)
            painter.drawArc(QRectF(0, 18, 12, 12), 0, 160 * 16)
            painter.drawArc(QRectF(20, 18, 12, 12), 20 * 16, 160 * 16)
        elif icon_name == "employees":
            painter.drawRoundedRect(QRectF(5, 4, 22, 24), 3, 3)
            painter.drawEllipse(QRectF(12, 8, 8, 8))
            painter.drawArc(QRectF(9, 16, 14, 9), 0, 180 * 16)
            painter.drawLine(9, 27, 23, 27)
        elif icon_name == "cells":
            # Cell block icon: building outline with individual cell doors.
            painter.drawRoundedRect(QRectF(5, 4, 22, 24), 2, 2)
            painter.drawLine(5, 11, 27, 11)
            painter.drawLine(5, 19, 27, 19)
            painter.drawLine(12, 4, 12, 28)
            painter.drawLine(20, 4, 20, 28)
        elif icon_name == "organization":
            # Organization chart: top-level node and connected child units.
            painter.drawRoundedRect(QRectF(11, 3, 10, 7), 1.5, 1.5)
            painter.drawLine(16, 10, 16, 15)
            painter.drawLine(7, 15, 25, 15)
            painter.drawLine(7, 15, 7, 19)
            painter.drawLine(16, 15, 16, 19)
            painter.drawLine(25, 15, 25, 19)
            painter.drawRoundedRect(QRectF(2, 20, 10, 8), 1.5, 1.5)
            painter.drawRoundedRect(QRectF(11, 20, 10, 8), 1.5, 1.5)
            painter.drawRoundedRect(QRectF(20, 20, 10, 8), 1.5, 1.5)
        elif icon_name == "shifts":
            # Clock face with two hands, matching the gold sidebar icon set.
            painter.drawEllipse(QRectF(4, 4, 24, 24))
            painter.drawLine(16, 8, 16, 16)
            painter.drawLine(16, 16, 22, 19)
        elif icon_name == "attendance":
            # Attendance sheet with a check mark.
            painter.drawRoundedRect(QRectF(6, 4, 20, 24), 2, 2)
            painter.drawLine(11, 10, 21, 10)
            painter.drawLine(11, 15, 15, 19)
            painter.drawLine(15, 19, 22, 12)
            painter.drawLine(11, 24, 21, 24)
        elif icon_name == "leaves":
            painter.drawRoundedRect(QRectF(6, 4, 20, 24), 2, 2)
            painter.drawLine(11, 10, 21, 10)
            painter.drawLine(11, 15, 21, 15)
            painter.drawLine(11, 20, 15, 24)
            painter.drawLine(15, 24, 22, 17)
        elif icon_name == "archive":
            painter.drawRoundedRect(QRectF(5, 10, 22, 17), 2, 2)
            painter.drawRoundedRect(QRectF(10, 5, 12, 6), 1.5, 1.5)
            painter.drawLine(5, 16, 27, 16)
            painter.drawLine(13, 20, 19, 20)
        elif icon_name == "medical":
            painter.drawEllipse(QRectF(4, 4, 24, 24))
            painter.setPen(QPen(QColor("#E2BC75"), 3.0, Qt.PenStyle.SolidLine,
                                Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            painter.drawLine(16, 10, 16, 22)
            painter.drawLine(10, 16, 22, 16)
        elif icon_name == "military":
            painter.drawLine(8, 6, 24, 6)
            painter.drawLine(8, 6, 7, 17)
            painter.drawLine(24, 6, 25, 17)
            painter.drawLine(7, 17, 16, 27)
            painter.drawLine(25, 17, 16, 27)
            painter.drawLine(16, 10, 16, 21)
            painter.drawLine(11, 15.5, 21, 15.5)
        elif icon_name == "court":
            # Courthouse facade: roof, columns and base.
            painter.drawLine(4, 12, 16, 5)
            painter.drawLine(16, 5, 28, 12)
            painter.drawLine(4, 13, 28, 13)
            for x in (8, 13, 19, 24):
                painter.drawLine(x, 14, x, 26)
            painter.drawLine(5, 27, 27, 27)
            painter.drawLine(3, 30, 29, 30)
        elif icon_name == "reports":
             painter.drawLine(4, 28, 28, 28)
             painter.drawRect(QRectF(6, 18, 5, 10))
             painter.drawRect(QRectF(14, 11, 5, 17))
             painter.drawRect(QRectF(22, 5, 5, 23))
        elif icon_name == "logout":
            painter.drawArc(QRectF(5, 6, 22, 22), 35 * 16, 290 * 16)
            painter.drawLine(16, 3, 16, 16)
        painter.end()
        return QIcon(pixmap)

    def update_sidebar_hover(self):
        if not self.sidebar.isVisible():
            return
        cursor_in_sidebar = self.sidebar.rect().contains(
            self.sidebar.mapFromGlobal(QCursor.pos())
        )
        self.set_sidebar_expanded(cursor_in_sidebar)

    def set_sidebar_expanded(self, expanded):
        if self._sidebar_expanded == expanded:
            return
        self._sidebar_expanded = expanded

        self.sidebar.setFixedWidth(258 if expanded else 76)
        margins = (15, 17, 15, 16) if expanded else (9, 17, 9, 16)
        self.sidebar.layout().setContentsMargins(*margins)

        self._sidebar_brand.setText(
            "PRISON MANAGEMENT\nSYSTEM" if expanded else "⚖"
        )
        self._sidebar_brand_sub.setVisible(expanded)
        self._sidebar_caption.setVisible(expanded)
        self._sidebar_footer.setVisible(expanded)
        self._sidebar_logout.setText("إغلاق لوحة التحكم" if expanded else "")
        self._sidebar_logout.setIconSize(QSize(23, 23) if expanded else QSize(27, 27))
        self._sidebar_brand.setWordWrap(True)
        self._sidebar_brand.setMinimumHeight(52 if expanded else 38)
        self._sidebar_brand.setStyleSheet(
            "font-size: 15px; color: #E2BC75; font-weight: bold; padding: 2px;" if expanded
            else "font-size: 32px; color: #E2BC75; font-weight: bold;"
        )

        for button, icon_name, label in self._sidebar_nav_items:
            button.setText(label if expanded else "")
            button.setToolTip("" if expanded else label)
            button.setIconSize(QSize(27, 27) if expanded else QSize(33, 33))
            button.setStyleSheet(
                "text-align: right; padding: 9px 12px;" if expanded
                else "text-align: center; padding: 7px 0;"
            )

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
        for button in (
            self.home_button,
            self.prisoners_button,
            self.employees_button,
            self.cells_button,
            self.archive_button,
            self.medical_button,
            self.military_button,
            self.court_button,
            self.organization_button,
            self.employee_shifts_button,
            self.attendance_button,
            self.reports_button,
        ):
            button.setChecked(button is active_button)

    def show_home(self):
        self.pages.setCurrentWidget(self.home_page)
        self.set_active_nav(self.home_button)

    def show_prisoners(self):
        self.prisoners_page.load_prisoners()
        self.pages.setCurrentWidget(self.prisoners_page)
        self.set_active_nav(self.prisoners_button)

    def show_cells(self):
        self.cells_page.refresh_all()
        self.pages.setCurrentWidget(self.cells_page)
        self.set_active_nav(self.cells_button)

    def show_employee_shifts(self):
        self.employee_shifts_page.refresh_all()
        self.pages.setCurrentWidget(self.employee_shifts_page)
        self.set_active_nav(self.employee_shifts_button)

    def show_staff_affairs(self):
        self.attendance_page.refresh_all()
        self.employee_leaves_page.refresh_all()
        self.pages.setCurrentWidget(self.staff_affairs_page)
        self.set_active_nav(self.attendance_button)
    def show_reports(self):
        self.reports_page.refresh_all()
        self.pages.setCurrentWidget(self.reports_page)
        self.set_active_nav(self.reports_button)

    def show_archive(self):
        self.pages.setCurrentWidget(self.archive_page)
        self.set_active_nav(self.archive_button)

    def show_medical(self):
        self.pages.setCurrentWidget(self.medical_page)
        self.set_active_nav(self.medical_button)
    def show_military(self):
        self.pages.setCurrentWidget(self.military_page)
        self.set_active_nav(self.military_button)

    def show_court(self):
        self.court_page.refresh_all()
        self.pages.setCurrentWidget(self.court_page)
        self.set_active_nav(self.court_button)

    def show_organization(self):
        self.organization_page.refresh_all()
        self.pages.setCurrentWidget(self.organization_page)
        self.set_active_nav(self.organization_button)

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
