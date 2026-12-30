# LOGIN_APP_ICON_BUILD = "2026-12-16-PRISON-EAGLE-ICON-01"
# LOGIN_FEATURES_BUILD = "2026-12-16-LOGIN-ICONS-02"
# LOGIN_CONTROLS_LAYOUT_BUILD = "2026-12-16-OUTSIDE-PANEL-03"
# LOGIN_FONT_BUILD = "2026-12-16-SEGOE-UI-01"
import base64
import hashlib
import hmac
import secrets
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QSize, QRect, QSettings
from PySide6.QtGui import (
    QFont, QIcon, QPixmap, QPainter, QPen, QColor, QPalette
)
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLineEdit, QPushButton,
    QMessageBox, QToolButton, QCheckBox, QLabel, QComboBox,
    QDialog, QFormLayout, QHBoxLayout, QVBoxLayout
)

from connection import SessionLocal
from models import Employee
from dashboard_preview import DashboardPreview


BASE_DIR = Path(__file__).resolve().parent
BACKGROUND_PATH = BASE_DIR / "assets" / "images" / "syrian_login_background.png"
APP_ICON_PATH = BASE_DIR / "assets" / "images" / "prison_app_icon.ico"

DEFAULT_USERNAME = "admin"
DEFAULT_PASSWORD = "Admin@12345"
HASH_ITERATIONS = 310_000
SETTINGS_ORG = "PrisonManagementSystem"
SETTINGS_APP = "PrisonManagementSystem"

TEXT = {
    "ar": {
        "window_title": "نظام إدارة السجون",
        "login": "دخول",
        "forgot": "نسيت كلمة المرور؟",
        "language": "اللغة",
        "arabic": "العربية",
        "english": "English",
        "dark_mode": "الوضع الداكن",
        "light_mode": "الوضع الفاتح",
        "dark_short": "🌙",
        "light_short": "☀️",
        "switch_to_light": "تفعيل الوضع الفاتح",
        "switch_to_dark": "تفعيل الوضع الداكن",
        "eye_tip": "إظهار أو إخفاء كلمة المرور",
        "missing_title": "بيانات ناقصة",
        "missing_login": "يرجى إدخال اسم المستخدم وكلمة المرور.",
        "login_failed_title": "تعذّر تسجيل الدخول",
        "login_failed": "اسم المستخدم أو كلمة المرور غير صحيحة، أو أن الحساب غير نشط.",
        "db_error": "خطأ بقاعدة البيانات",
        "db_login_error": "حدث خطأ أثناء تسجيل الدخول:\n{error}",
        "dashboard_error": "تم التحقق من الحساب، لكن تعذّر فتح لوحة التحكم:\n{error}",
        "forgot_title": "استعادة كلمة المرور بمساعدة المدير",
        "admin_user": "اسم مستخدم المدير",
        "admin_pass": "كلمة مرور المدير",
        "target_user": "الحساب المطلوب استعادته",
        "new_pass": "كلمة المرور الجديدة",
        "confirm_pass": "تأكيد كلمة المرور",
        "save": "تغيير كلمة المرور",
        "cancel": "إلغاء",
        "reset_missing": "يرجى تعبئة جميع الحقول.",
        "reset_short": "يجب أن تتكون كلمة المرور الجديدة من 8 أحرف أو أكثر.",
        "reset_mismatch": "كلمتا المرور غير متطابقتين.",
        "admin_invalid": "بيانات المدير غير صحيحة أو أن حساب المدير غير نشط.",
        "admin_only": "استعادة كلمة المرور تتطلب حساب المدير الرئيسي (admin).",
        "target_missing": "لم يتم العثور على حساب بهذا الاسم.",
        "reset_success_title": "تم التغيير",
        "reset_success": "تم تغيير كلمة المرور بنجاح.",
        "reset_error": "تعذّر تغيير كلمة المرور:\n{error}",
        "remember_saved": "تذكر اسم المستخدم",
        "background_missing": "ملف الخلفية غير موجود: {path}",
        "startup_error": "تأكد من وجود قاعدة البيانات وملفات المشروع وصورة الخلفية.\n\nالتفاصيل:\n{error}",
    },
    "en": {
        "window_title": "Prison Management System",
        "login": "Sign in",
        "forgot": "Forgot password?",
        "language": "Language",
        "arabic": "العربية",
        "english": "English",
        "dark_mode": "Dark mode",
        "light_mode": "Light mode",
        "dark_short": "🌙",
        "light_short": "☀️",
        "switch_to_light": "Switch to light mode",
        "switch_to_dark": "Switch to dark mode",
        "eye_tip": "Show or hide password",
        "missing_title": "Missing information",
        "missing_login": "Enter your username and password.",
        "login_failed_title": "Sign-in failed",
        "login_failed": "The username or password is incorrect, or the account is inactive.",
        "db_error": "Database error",
        "db_login_error": "An error occurred while signing in:\n{error}",
        "dashboard_error": "The account was verified, but the dashboard could not be opened:\n{error}",
        "forgot_title": "Administrator-assisted password reset",
        "admin_user": "Administrator username",
        "admin_pass": "Administrator password",
        "target_user": "Account to reset",
        "new_pass": "New password",
        "confirm_pass": "Confirm new password",
        "save": "Change password",
        "cancel": "Cancel",
        "reset_missing": "Please complete all fields.",
        "reset_short": "The new password must contain at least 8 characters.",
        "reset_mismatch": "The passwords do not match.",
        "admin_invalid": "Administrator credentials are incorrect or the administrator account is inactive.",
        "admin_only": "Password recovery requires the main administrator account (admin).",
        "target_missing": "No account was found with that username.",
        "reset_success_title": "Password changed",
        "reset_success": "The password was changed successfully.",
        "reset_error": "Could not change the password:\n{error}",
        "remember_saved": "Remember username",
        "background_missing": "Background image not found: {path}",
        "startup_error": "Check the database, project files, and background image.\n\nDetails:\n{error}",
    },
}


def tr(language: str, key: str, **kwargs) -> str:
    language = language if language in TEXT else "ar"
    return TEXT[language][key].format(**kwargs)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, HASH_ITERATIONS
    )
    return "pbkdf2_sha256${}${}${}".format(
        HASH_ITERATIONS,
        base64.b64encode(salt).decode("ascii"),
        base64.b64encode(digest).decode("ascii"),
    )


def verify_password(password: str, stored_password: str) -> bool:
    if not stored_password:
        return False
    if not stored_password.startswith("pbkdf2_sha256$"):
        return hmac.compare_digest(password, stored_password)
    try:
        _, iterations, salt_b64, digest_b64 = stored_password.split("$", 3)
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(digest_b64)
        actual = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, int(iterations)
        )
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def ensure_initial_admin():
    db = SessionLocal()
    try:
        admin = db.query(Employee).filter(
            Employee.username == DEFAULT_USERNAME
        ).first()
        if admin is None:
            admin = Employee(
                full_name="مدير النظام",
                username=DEFAULT_USERNAME,
                password=hash_password(DEFAULT_PASSWORD),
                job_title="مدير النظام",
                phone="",
                status="Active",
            )
            db.add(admin)
            db.commit()
    finally:
        db.close()


def make_icon(kind: str, color="#E8C27D") -> QIcon:
    pix = QPixmap(32, 32)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(
        QColor(color), 2.2, Qt.PenStyle.SolidLine,
        Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin
    ))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    if kind == "user":
        painter.drawEllipse(11, 3, 10, 10)
        painter.drawArc(5, 15, 22, 16, 0, 180 * 16)
    elif kind == "lock":
        painter.drawRoundedRect(6, 14, 20, 15, 3, 3)
        painter.drawArc(10, 3, 12, 22, 0, 180 * 16)
        painter.drawLine(16, 20, 16, 24)
    elif kind == "eye":
        painter.drawArc(3, 8, 26, 17, 0, 180 * 16)
        painter.drawArc(3, 8, 26, 17, 180 * 16, 180 * 16)
        painter.drawEllipse(12, 12, 8, 8)
    painter.end()
    return QIcon(pix)


class PasswordResetDialog(QDialog):
    """Reset an employee password after verifying the main admin account."""

    def __init__(self, parent=None, language="ar", theme="dark"):
        super().__init__(parent)
        if APP_ICON_PATH.exists():
            self.setWindowIcon(QIcon(str(APP_ICON_PATH)))
        self.language = language
        self.theme = theme
        self.setWindowTitle(tr(language, "forgot_title"))
        self.setMinimumWidth(430)
        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft if language == "ar"
            else Qt.LayoutDirection.LeftToRight
        )

        form = QFormLayout(self)
        self.admin_username = QLineEdit()
        self.admin_password = QLineEdit()
        self.admin_password.setEchoMode(QLineEdit.EchoMode.Password)
        self.target_username = QLineEdit()
        self.new_password = QLineEdit()
        self.new_password.setEchoMode(QLineEdit.EchoMode.Password)
        self.confirm_password = QLineEdit()
        self.confirm_password.setEchoMode(QLineEdit.EchoMode.Password)

        form.addRow(tr(language, "admin_user"), self.admin_username)
        form.addRow(tr(language, "admin_pass"), self.admin_password)
        form.addRow(tr(language, "target_user"), self.target_username)
        form.addRow(tr(language, "new_pass"), self.new_password)
        form.addRow(tr(language, "confirm_pass"), self.confirm_password)

        buttons = QHBoxLayout()
        self.cancel_button = QPushButton(tr(language, "cancel"))
        self.save_button = QPushButton(tr(language, "save"))
        self.cancel_button.clicked.connect(self.reject)
        self.save_button.clicked.connect(self.reset_password)
        buttons.addWidget(self.save_button)
        buttons.addWidget(self.cancel_button)
        form.addRow(buttons)
        self.apply_dialog_style()

    def apply_dialog_style(self):
        if self.theme == "light":
            self.setStyleSheet("""
                QDialog { background:#F5F2E9; color:#183629; }
                QLabel { color:#183629; }
                QLineEdit { background:#FFFFFF; color:#17271E; border:1px solid #B49A65;
                            border-radius:6px; padding:7px; }
                QPushButton { background:#176344; color:#FFF8E9; border:1px solid #C5A66D;
                              border-radius:7px; padding:8px 14px; }
                QPushButton:hover { background:#207A53; }
            """)
        else:
            self.setStyleSheet("""
                QDialog { background:#09251B; color:#F5F1E7; }
                QLabel { color:#F5F1E7; }
                QLineEdit { background:#F6F2E8; color:#17271E; border:1px solid #B49A65;
                            border-radius:6px; padding:7px; }
                QPushButton { background:#176344; color:#FFF8E9; border:1px solid #C5A66D;
                              border-radius:7px; padding:8px 14px; }
                QPushButton:hover { background:#207A53; }
            """)

    def reset_password(self):
        t = lambda key, **kwargs: tr(self.language, key, **kwargs)
        admin_username = self.admin_username.text().strip()
        admin_password = self.admin_password.text()
        target_username = self.target_username.text().strip()
        new_password = self.new_password.text()
        confirm_password = self.confirm_password.text()

        if not all((admin_username, admin_password, target_username, new_password, confirm_password)):
            QMessageBox.warning(self, t("forgot_title"), t("reset_missing"))
            return
        if len(new_password) < 8:
            QMessageBox.warning(self, t("forgot_title"), t("reset_short"))
            return
        if new_password != confirm_password:
            QMessageBox.warning(self, t("forgot_title"), t("reset_mismatch"))
            return

        db = SessionLocal()
        try:
            admin = db.query(Employee).filter(
                Employee.username == admin_username,
                Employee.status == "Active",
            ).first()
            if admin is None or not verify_password(admin_password, admin.password):
                QMessageBox.warning(self, t("forgot_title"), t("admin_invalid"))
                return
            # The current schema has no roles/permissions table. Until one exists,
            # password recovery is restricted to the designated primary admin.
            if admin.username != DEFAULT_USERNAME:
                QMessageBox.warning(self, t("forgot_title"), t("admin_only"))
                return

            employee = db.query(Employee).filter(
                Employee.username == target_username
            ).first()
            if employee is None:
                QMessageBox.warning(self, t("forgot_title"), t("target_missing"))
                return

            employee.password = hash_password(new_password)
            db.commit()
            QMessageBox.information(
                self, t("reset_success_title"), t("reset_success")
            )
            self.accept()
        except Exception as error:
            db.rollback()
            QMessageBox.critical(
                self, t("forgot_title"), t("reset_error", error=error)
            )
        finally:
            db.close()


class LoginCanvas(QWidget):
    """Full-screen login controls positioned over the existing artwork."""

    DESIGN_W = 1536
    DESIGN_H = 982

    def __init__(self, parent=None, language="ar", theme="dark"):
        super().__init__(parent)
        self.background = QPixmap(str(BACKGROUND_PATH))
        self.language = language if language in TEXT else "ar"
        self.theme = theme if theme in ("dark", "light") else "dark"
        self.settings = QSettings(SETTINGS_ORG, SETTINGS_APP)
        self.setMinimumSize(900, 620)

        # Artwork text is already embedded in the background image.
        self.title_label = QLabel(self)
        self.subtitle_label = QLabel(self)
        self.syrian_label = QLabel(self)
        self.ministry_label = QLabel(self)
        self.department_label = QLabel(self)

        self.username = QLineEdit(self)
        self.username.setPlaceholderText("")
        self.username.setObjectName("username")
        self.password = QLineEdit(self)
        self.password.setPlaceholderText("")
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.password.setObjectName("password")

        self.user_icon = QToolButton(self)
        self.user_icon.setIcon(make_icon("user", "#F2D18D"))
        self.user_icon.setIconSize(QSize(34, 34))
        self.user_icon.setEnabled(False)
        self.user_icon.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        self.lock_icon = QToolButton(self)
        self.lock_icon.setIcon(make_icon("lock", "#F2D18D"))
        self.lock_icon.setIconSize(QSize(34, 34))
        self.lock_icon.setEnabled(False)
        self.lock_icon.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        self.eye = QToolButton(self)
        self.eye.setIcon(make_icon("eye", "#E8C27D"))
        self.eye.setIconSize(QSize(25, 25))
        self.eye.setCursor(Qt.CursorShape.PointingHandCursor)
        self.eye.clicked.connect(self.toggle_password)

        self.remember = QCheckBox("", self)
        self.remember.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        self.login_button = QPushButton(self)
        self.login_button.setCursor(Qt.CursorShape.PointingHandCursor)

        self.forgot_button = QPushButton(self)
        self.forgot_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.forgot_button.setFlat(True)

        # Language selector stays in the free strip above the login fields.
        # The globe is part of the selector label, never inside a password field.
        self.language_combo = QComboBox(self)
        self.language_combo.addItem("🌐 العربية", "ar")
        self.language_combo.addItem("🌐 English", "en")
        self.language_combo.setCursor(Qt.CursorShape.PointingHandCursor)
        self.language_combo.setMinimumContentsLength(11)

        # This button shows the CURRENT theme: moon for dark, sun for light.
        self.theme_button = QPushButton(self)
        self.theme_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.theme_button.setFixedWidth(76)

        remembered_username = self.settings.value("remembered_username", "", type=str)
        self.username.setText(remembered_username)
        self.remember.setChecked(bool(remembered_username))

        self.language_combo.setCurrentIndex(
            0 if self.language == "ar" else 1
        )
        self.apply_styles()
        self.retranslate()
        self.reposition_controls()

    def apply_styles(self):
        if self.theme == "light":
            field_style = """
                QLineEdit { background:rgba(250,248,240,245); color:#17271E;
                    border:2px solid #B99355; border-radius:13px; padding:0 22px;
                    font:23px Segoe UI; selection-background-color:#D8B879; }
                QLineEdit:focus { border:2px solid #8C6B35; background:#FFFFFF; }
            """
            small_button = """
                QPushButton { color:#173B2C; background:rgba(250,248,240,235);
                    border:1px solid #B99355; border-radius:8px; padding:2px;
                    font:bold 20px "Segoe UI Emoji", Segoe UI; }
                QPushButton:hover { background:#FFFFFF; border:2px solid #C8A667; }
            """
            combo_style = """
                QComboBox { color:#173B2C; background:#FAF8F0; border:1px solid #B99355;
                    border-radius:8px; padding:4px 8px; font:bold 13px Segoe UI; }
                QComboBox QAbstractItemView { color:#173B2C; background:#FFFFFF;
                    selection-background-color:#E7D5AD; }
            """
            link_color = "#8A642D"
        else:
            field_style = """
                QLineEdit { background:rgba(2,17,12,235); color:#FFF4DC;
                    border:2px solid #D7B477; border-radius:13px; padding:0 22px;
                    font:23px Segoe UI; selection-background-color:#B99355; }
                QLineEdit:focus { border:2px solid #FFE0A0; background:rgba(3,25,17,245); }
            """
            small_button = """
                QPushButton { color:#F6E3BC; background:rgba(4,29,20,225);
                    border:1px solid #B99355; border-radius:8px; padding:2px;
                    font:bold 20px "Segoe UI Emoji", Segoe UI; }
                QPushButton:hover { background:#18523A; border:2px solid #E5C58D; }
            """
            combo_style = """
                QComboBox { color:#F6E3BC; background:rgba(4,29,20,235);
                    border:1px solid #B99355; border-radius:8px; padding:4px 8px;
                    font:bold 13px Segoe UI; }
                QComboBox QAbstractItemView { color:#173B2C; background:#FAF8F0;
                    selection-background-color:#E7D5AD; }
            """
            link_color = "#F2D18D"

        self.username.setStyleSheet(field_style)
        self.password.setStyleSheet(field_style)
        self.username.setTextMargins(0, 0, 76, 0)
        self.password.setTextMargins(58, 0, 76, 0)

        icon_style = "QToolButton { background:transparent; border:0; padding:0; }"
        self.user_icon.setStyleSheet(icon_style)
        self.lock_icon.setStyleSheet(icon_style)
        self.eye.setStyleSheet("""
            QToolButton { background:transparent; border:0; border-radius:8px; padding:2px; }
            QToolButton:hover { background:rgba(215,180,119,55); }
        """)
        self.remember.setStyleSheet("""
            QCheckBox { background:transparent; spacing:8px; }
            QCheckBox::indicator { width:24px; height:24px; }
            QCheckBox::indicator:unchecked { border:2px solid #E3BF78; border-radius:4px; background:#062116; }
            QCheckBox::indicator:checked { border:2px solid #FFE2A0; border-radius:4px; background:#B99355; }
        """)
        self.login_button.setStyleSheet("""
            QPushButton { color:#17150E; border:2px solid #FFE2A0; border-radius:15px;
                font:bold 31px Segoe UI;
                background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #FFE5A8,stop:0.5 #DDB66E,stop:1 #A77C3D); }
            QPushButton:hover { background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #FFF2CF,stop:1 #D9B36F); }
            QPushButton:pressed { background:#A77C3D; }
        """)
        self.forgot_button.setStyleSheet(
            f"QPushButton {{ color:{link_color}; background:transparent; border:0; "
            "font:bold 15px Segoe UI; text-decoration:underline; text-align:left; }"
            f"QPushButton:hover {{ color:{'#FFFFFF' if self.theme == 'dark' else '#5A3D13'}; }}"
        )
        self.theme_button.setStyleSheet(small_button)
        self.language_combo.setStyleSheet(combo_style)

    def retranslate(self):
        language = self.language
        self.login_button.setText(tr(language, "login"))
        self.forgot_button.setText(tr(language, "forgot"))
        self.theme_button.setText(
            tr(language, "dark_short") if self.theme == "dark"
            else tr(language, "light_short")
        )
        self.theme_button.setToolTip(
            tr(language, "switch_to_light") if self.theme == "dark"
            else tr(language, "switch_to_dark")
        )
        self.language_combo.setItemText(0, "🌐 " + tr(language, "arabic"))
        self.language_combo.setItemText(1, "🌐 " + tr(language, "english"))
        self.eye.setToolTip(tr(language, "eye_tip"))
        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft if language == "ar"
            else Qt.LayoutDirection.LeftToRight
        )
        alignment = Qt.AlignmentFlag.AlignRight if language == "ar" else Qt.AlignmentFlag.AlignLeft
        self.username.setAlignment(alignment | Qt.AlignmentFlag.AlignVCenter)
        self.password.setAlignment(alignment | Qt.AlignmentFlag.AlignVCenter)
        self.username.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft if language == "ar"
            else Qt.LayoutDirection.LeftToRight
        )
        self.password.setLayoutDirection(self.username.layoutDirection())
        self.language_combo.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft if language == "ar"
            else Qt.LayoutDirection.LeftToRight
        )

    def canvas_transform(self):
        # Cover the window while preserving the original artwork proportions.
        scale = max(self.width() / self.DESIGN_W, self.height() / self.DESIGN_H)
        offset_x = (self.width() - self.DESIGN_W * scale) / 2
        offset_y = (self.height() - self.DESIGN_H * scale) / 2
        return scale, offset_x, offset_y

    def scaled_rect(self, x, y, w, h):
        scale, offset_x, offset_y = self.canvas_transform()
        return QRect(
            round(offset_x + x * scale),
            round(offset_y + y * scale),
            round(w * scale),
            round(h * scale),
        )

    def reposition_controls(self):
        self.username.setGeometry(self.scaled_rect(862, 360, 578, 72))
        self.user_icon.setGeometry(self.scaled_rect(1372, 374, 46, 42))
        self.password.setGeometry(self.scaled_rect(862, 459, 578, 72))
        self.lock_icon.setGeometry(self.scaled_rect(1372, 474, 46, 42))
        self.eye.setGeometry(self.scaled_rect(875, 476, 42, 38))
        self.remember.setGeometry(self.scaled_rect(1400, 552, 40, 44))
        self.forgot_button.setGeometry(self.scaled_rect(862, 548, 285, 42))
        self.login_button.setGeometry(self.scaled_rect(862, 622, 578, 86))
        # Place preferences in the visible green strip above the login frame.
        # The artwork is scaled with Keep-Cover, so use a lower design Y value
        # to compensate for the vertical crop on wide desktop screens.
        self.theme_button.setGeometry(self.scaled_rect(840, 110, 76, 38))
        self.language_combo.setGeometry(self.scaled_rect(940, 110, 220, 38))

    def resizeEvent(self, event):
        self.reposition_controls()
        super().resizeEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.fillRect(self.rect(), QColor("#061B14"))
        if not self.background.isNull():
            scale, offset_x, offset_y = self.canvas_transform()
            target = QRect(
                round(offset_x), round(offset_y),
                round(self.DESIGN_W * scale), round(self.DESIGN_H * scale)
            )
            painter.drawPixmap(target, self.background)
        painter.end()

    def toggle_password(self):
        self.password.setEchoMode(
            QLineEdit.EchoMode.Normal
            if self.password.echoMode() == QLineEdit.EchoMode.Password
            else QLineEdit.EchoMode.Password
        )


class LoginWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = QSettings(SETTINGS_ORG, SETTINGS_APP)
        self.language = self.settings.value("language", "ar", type=str)
        self.theme = self.settings.value("theme", "dark", type=str)
        if self.language not in TEXT:
            self.language = "ar"
        if self.theme not in ("dark", "light"):
            self.theme = "dark"

        self.setWindowTitle(tr(self.language, "window_title"))
        if APP_ICON_PATH.exists():
            self.app_icon = QIcon(str(APP_ICON_PATH))
            self.setWindowIcon(self.app_icon)
            app = QApplication.instance()
            if app is not None:
                app.setWindowIcon(self.app_icon)
        else:
            self.app_icon = QIcon()
        self.setMinimumSize(1000, 680)
        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft if self.language == "ar"
            else Qt.LayoutDirection.LeftToRight
        )

        app = QApplication.instance()
        if app is not None:
            app.setProperty("pms_language", self.language)
            app.setProperty("pms_theme", self.theme)
            self.apply_application_palette()

        self.canvas = LoginCanvas(self, self.language, self.theme)
        self.setCentralWidget(self.canvas)

        self.canvas.login_button.clicked.connect(self.login)
        self.canvas.username.returnPressed.connect(self.canvas.password.setFocus)
        self.canvas.password.returnPressed.connect(self.login)
        self.canvas.forgot_button.clicked.connect(self.open_password_recovery)
        self.canvas.theme_button.clicked.connect(self.toggle_theme)
        self.canvas.language_combo.currentIndexChanged.connect(self.change_language)
        self.canvas.username.setFocus()

    def apply_application_palette(self):
        app = QApplication.instance()
        if app is None:
            return
        palette = app.palette()
        if self.theme == "light":
            palette.setColor(QPalette.ColorRole.Window, QColor("#F4F1E8"))
            palette.setColor(QPalette.ColorRole.WindowText, QColor("#173B2C"))
            palette.setColor(QPalette.ColorRole.Base, QColor("#FFFFFF"))
            palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#EEE9DC"))
            palette.setColor(QPalette.ColorRole.Text, QColor("#17271E"))
            palette.setColor(QPalette.ColorRole.Button, QColor("#E9E1CF"))
            palette.setColor(QPalette.ColorRole.ButtonText, QColor("#173B2C"))
            palette.setColor(QPalette.ColorRole.Highlight, QColor("#B99355"))
        else:
            palette.setColor(QPalette.ColorRole.Window, QColor("#09251B"))
            palette.setColor(QPalette.ColorRole.WindowText, QColor("#F5F1E7"))
            palette.setColor(QPalette.ColorRole.Base, QColor("#061A14"))
            palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#102D22"))
            palette.setColor(QPalette.ColorRole.Text, QColor("#F5F1E7"))
            palette.setColor(QPalette.ColorRole.Button, QColor("#176344"))
            palette.setColor(QPalette.ColorRole.ButtonText, QColor("#FFF8E9"))
            palette.setColor(QPalette.ColorRole.Highlight, QColor("#1A6546"))
        app.setPalette(palette)

    def change_language(self, index):
        language = self.canvas.language_combo.itemData(index)
        if language not in TEXT:
            return
        self.language = language
        self.settings.setValue("language", self.language)
        self.setWindowTitle(tr(self.language, "window_title"))
        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft if self.language == "ar"
            else Qt.LayoutDirection.LeftToRight
        )
        self.canvas.language = self.language
        self.canvas.retranslate()
        self.canvas.apply_styles()
        app = QApplication.instance()
        if app is not None:
            app.setProperty("pms_language", self.language)

    def toggle_theme(self):
        self.theme = "light" if self.theme == "dark" else "dark"
        self.settings.setValue("theme", self.theme)
        self.canvas.theme = self.theme
        self.canvas.apply_styles()
        self.canvas.retranslate()
        self.apply_application_palette()
        app = QApplication.instance()
        if app is not None:
            app.setProperty("pms_theme", self.theme)

    def open_password_recovery(self):
        dialog = PasswordResetDialog(self, self.language, self.theme)
        dialog.exec()

    def login(self):
        username = self.canvas.username.text().strip()
        password = self.canvas.password.text()
        t = lambda key, **kwargs: tr(self.language, key, **kwargs)

        if not username or not password:
            QMessageBox.warning(self, t("missing_title"), t("missing_login"))
            return

        db = SessionLocal()
        try:
            employee = db.query(Employee).filter(
                Employee.username == username
            ).first()

            if employee is None or employee.status != "Active":
                QMessageBox.warning(
                    self, t("login_failed_title"), t("login_failed")
                )
                return

            if not verify_password(password, employee.password):
                QMessageBox.warning(
                    self, t("login_failed_title"), t("login_failed")
                )
                return

            if not (employee.password or "").startswith("pbkdf2_sha256$"):
                employee.password = hash_password(password)
                db.commit()

            if self.canvas.remember.isChecked():
                self.settings.setValue("remembered_username", username)
            else:
                self.settings.remove("remembered_username")

        except Exception as error:
            db.rollback()
            QMessageBox.critical(
                self, t("db_error"), t("db_login_error", error=error)
            )
            return
        finally:
            db.close()

        self.open_dashboard()

    def open_dashboard(self):
        try:
            app = QApplication.instance()
            if app is not None:
                app.setProperty("pms_language", self.language)
                app.setProperty("pms_theme", self.theme)
            self.dashboard = DashboardPreview()
            if not self.app_icon.isNull():
                self.dashboard.setWindowIcon(self.app_icon)
            self.dashboard.setProperty("pms_language", self.language)
            self.dashboard.setProperty("pms_theme", self.theme)
            self.dashboard.showFullScreen()
            self.close()
        except Exception as error:
            QMessageBox.critical(
                self, tr(self.language, "window_title"),
                tr(self.language, "dashboard_error", error=error)
            )


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setFont(QFont("Segoe UI", 10, QFont.Weight.Normal))
    if APP_ICON_PATH.exists():
        app.setWindowIcon(QIcon(str(APP_ICON_PATH)))

    try:
        if not BACKGROUND_PATH.exists():
            raise FileNotFoundError(
                tr("ar", "background_missing", path=BACKGROUND_PATH)
            )
        ensure_initial_admin()
        window = LoginWindow()
        window.showMaximized()
    except Exception as error:
        QMessageBox.critical(
            None, tr("ar", "window_title"),
            tr("ar", "startup_error", error=error)
        )
        sys.exit(1)

    sys.exit(app.exec())
