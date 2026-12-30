# LOGIN_LAYOUT_BUILD = "2026-12-16-ORIGINAL-COMPOSITION-01"
import base64
import hashlib
import hmac
import secrets
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QSize, QRect
from PySide6.QtGui import (
    QFont, QIcon, QPixmap, QPainter, QPen, QColor, QLinearGradient
)
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLineEdit, QPushButton,
    QMessageBox, QFrame, QToolButton, QCheckBox, QLabel
)

from connection import SessionLocal
from models import Employee
from dashboard_preview import DashboardPreview


BASE_DIR = Path(__file__).resolve().parent
BACKGROUND_PATH = BASE_DIR / "assets" / "images" / "syrian_login_background.png"

DEFAULT_USERNAME = "admin"
DEFAULT_PASSWORD = "Admin@12345"
HASH_ITERATIONS = 310_000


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
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QPen(QColor(color), 2.2, Qt.PenStyle.SolidLine,
                  Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.setBrush(Qt.BrushStyle.NoBrush)
    if kind == "user":
        p.drawEllipse(11, 3, 10, 10)
        p.drawArc(5, 15, 22, 16, 0, 180 * 16)
    elif kind == "lock":
        p.drawRoundedRect(6, 14, 20, 15, 3, 3)
        p.drawArc(10, 3, 12, 22, 0, 180 * 16)
        p.drawLine(16, 20, 16, 24)
    elif kind == "eye":
        p.drawArc(3, 8, 26, 17, 0, 180 * 16)
        p.drawArc(3, 8, 26, 17, 180 * 16, 180 * 16)
        p.drawEllipse(12, 12, 8, 8)
    p.end()
    return QIcon(pix)


class LoginCanvas(QWidget):
    """Clean decorative background with real Qt login controls."""
    DESIGN_W = 1536
    DESIGN_H = 982

    def __init__(self, parent=None):
        super().__init__(parent)
        self.background = QPixmap(str(BACKGROUND_PATH))
        self.setMinimumSize(900, 620)

        self.title_label = QLabel("نظام إدارة السجون", self)
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.subtitle_label = QLabel("أمان .. عدالة .. إدارة احترافية", self)
        self.subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.subtitle_label.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        self.syrian_label = QLabel("الجمهورية العربية السورية", self)
        self.syrian_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.syrian_label.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.ministry_label = QLabel("وزارة الداخلية", self)
        self.ministry_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.ministry_label.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.department_label = QLabel("إدارة السجون", self)
        self.department_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.department_label.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        # These captions are part of the original background artwork.
        # Keep the labels created for compatibility, but do not draw them twice.
        for static_label in (
            self.title_label, self.subtitle_label, self.syrian_label,
            self.ministry_label, self.department_label
        ):
            static_label.hide()

        self.username = QLineEdit(self)
        self.username.setPlaceholderText("")
        self.username.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.username.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.username.setTextMargins(0, 0, 76, 0)
        self.username.setObjectName("username")

        self.password = QLineEdit(self)
        self.password.setPlaceholderText("")
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.password.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.password.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.password.setTextMargins(0, 0, 76, 0)

        # Decorative field icons; the eye remains an active show/hide control.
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
        self.eye.setToolTip("إظهار أو إخفاء كلمة المرور")
        self.eye.setCursor(Qt.CursorShape.PointingHandCursor)
        self.eye.clicked.connect(self.toggle_password)

        self.remember = QCheckBox("", self)
        self.remember.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        self.login_button = QPushButton("دخول", self)
        self.login_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.login_button.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        self.apply_styles()
        self.reposition_controls()

    def apply_styles(self):
        self.title_label.setStyleSheet("color:#F2D18D; background:transparent; font: bold 30px Tahoma;")
        self.subtitle_label.setStyleSheet("color:#E8C27D; background:transparent; font: bold 18px Tahoma;")
        gold_label_style = "color:#F2D18D; background:transparent; font:bold 30px Tahoma;"
        self.syrian_label.setStyleSheet(gold_label_style)
        self.ministry_label.setStyleSheet("color:#F2D18D; background:transparent; font:bold 30px Tahoma;")
        self.department_label.setStyleSheet("color:#E8C27D; background:transparent; font:bold 22px Tahoma;")
        field_style = """
            QLineEdit { background: rgba(2, 17, 12, 235); color:#FFF4DC;
                border:2px solid #D7B477; border-radius:13px; padding:0 22px;
                font:23px Tahoma; selection-background-color:#B99355; }
            QLineEdit:focus { border:2px solid #FFE0A0; background:rgba(3,25,17,245); }
        """
        self.username.setStyleSheet(field_style + "QLineEdit { padding-left:18px; padding-right:18px; }")
        self.password.setStyleSheet(field_style + "QLineEdit { padding-left:58px; padding-right:18px; }")
        icon_style = "QToolButton { background:transparent; border:0; padding:0; }"
        self.user_icon.setStyleSheet(icon_style)
        self.lock_icon.setStyleSheet(icon_style)
        self.eye.setStyleSheet("""
            QToolButton { background:transparent; border:0; border-radius:8px; padding:2px; }
            QToolButton:hover { background:rgba(215,180,119,35); }
        """)
        self.remember.setStyleSheet("""
            QCheckBox { color:#FFF0D0; background:transparent; font: bold 18px Tahoma; spacing:10px; }
            QCheckBox::indicator { width:24px; height:24px; }
            QCheckBox::indicator:unchecked { border:2px solid #E3BF78; border-radius:4px; background:#062116; }
            QCheckBox::indicator:checked { border:2px solid #FFE2A0; border-radius:4px; background:#B99355; }
        """)
        self.login_button.setStyleSheet("""
            QPushButton { color:#17150E; border:2px solid #FFE2A0; border-radius:15px;
                font:bold 31px Tahoma;
                background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #FFE5A8,stop:0.5 #DDB66E,stop:1 #A77C3D); }
            QPushButton:hover { background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #FFF2CF,stop:1 #D9B36F); }
            QPushButton:pressed { background:#A77C3D; }
        """)

    def canvas_transform(self):
        # Fill the available window while preserving the original artwork ratio.
        # The same transform is applied to the background and every input control.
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
        # Interactive widgets sit directly over the matching fields in the artwork.
        self.username.setGeometry(self.scaled_rect(862, 360, 578, 72))
        self.user_icon.setGeometry(self.scaled_rect(1372, 374, 46, 42))
        self.password.setGeometry(self.scaled_rect(862, 459, 578, 72))
        self.lock_icon.setGeometry(self.scaled_rect(1372, 474, 46, 42))
        self.eye.setGeometry(self.scaled_rect(875, 476, 42, 38))
        self.remember.setGeometry(self.scaled_rect(1400, 552, 40, 44))
        self.login_button.setGeometry(self.scaled_rect(862, 622, 578, 86))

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
                round(offset_x),
                round(offset_y),
                round(self.DESIGN_W * scale),
                round(self.DESIGN_H * scale),
            )
            painter.drawPixmap(target, self.background)
        painter.end()

    def toggle_password(self):
        self.password.setEchoMode(
            QLineEdit.EchoMode.Normal if self.password.echoMode() == QLineEdit.EchoMode.Password
            else QLineEdit.EchoMode.Password
        )


class LoginWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("نظام إدارة السجون")
        self.setMinimumSize(1000, 680)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        self.canvas = LoginCanvas(self)
        self.setCentralWidget(self.canvas)

        self.canvas.login_button.clicked.connect(self.login)
        self.canvas.username.returnPressed.connect(self.canvas.password.setFocus)
        self.canvas.password.returnPressed.connect(self.login)
        self.canvas.username.setFocus()

    def login(self):
        username = self.canvas.username.text().strip()
        password = self.canvas.password.text()

        if not username or not password:
            QMessageBox.warning(
                self, "بيانات ناقصة", "يرجى إدخال اسم المستخدم وكلمة المرور."
            )
            return

        db = SessionLocal()
        try:
            employee = db.query(Employee).filter(
                Employee.username == username
            ).first()

            if employee is None or employee.status != "Active":
                QMessageBox.warning(
                    self, "تعذّر تسجيل الدخول",
                    "اسم المستخدم أو كلمة المرور غير صحيحة، أو أن الحساب غير نشط."
                )
                return

            if not verify_password(password, employee.password):
                QMessageBox.warning(
                    self, "تعذّر تسجيل الدخول",
                    "اسم المستخدم أو كلمة المرور غير صحيحة."
                )
                return

            if not (employee.password or "").startswith("pbkdf2_sha256$"):
                employee.password = hash_password(password)
                db.commit()

        except Exception as error:
            db.rollback()
            QMessageBox.critical(
                self, "خطأ بقاعدة البيانات",
                f"حدث خطأ أثناء تسجيل الدخول:\n{error}"
            )
            return
        finally:
            db.close()

        self.open_dashboard()

    def open_dashboard(self):
        try:
            self.dashboard = DashboardPreview()
            self.dashboard.showFullScreen()
            self.close()
        except Exception as error:
            QMessageBox.critical(
                self, "خطأ",
                "تم التحقق من الحساب، لكن تعذّر فتح لوحة التحكم:\n" + str(error)
            )


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setFont(QFont("Tahoma", 10))

    try:
        if not BACKGROUND_PATH.exists():
            raise FileNotFoundError(
                "ملف الخلفية غير موجود: " + str(BACKGROUND_PATH)
            )
        ensure_initial_admin()
        window = LoginWindow()
        window.showMaximized()
    except Exception as error:
        QMessageBox.critical(
            None, "تعذّر تشغيل شاشة الدخول",
            "تأكد من وجود قاعدة البيانات وملفات المشروع وصورة الخلفية.\n\n"
            f"التفاصيل:\n{error}"
        )
        sys.exit(1)

    sys.exit(app.exec())
    


