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
    QMessageBox, QFrame, QToolButton, QCheckBox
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
    """Background artwork with real, interactive Qt controls over the mockup fields."""
    DESIGN_W = 1536
    DESIGN_H = 982

    def __init__(self, parent=None):
        super().__init__(parent)
        self.background = QPixmap(str(BACKGROUND_PATH))
        self.setMinimumSize(900, 620)

        self.username = QLineEdit(self)
        self.username.setPlaceholderText("اسم المستخدم")
        self.username.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.username.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.username.setObjectName("username")

        self.password = QLineEdit(self)
        self.password.setPlaceholderText("كلمة المرور")
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.password.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.password.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        self.eye = QToolButton(self)
        self.eye.setIcon(make_icon("eye"))
        self.eye.setIconSize(QSize(23, 23))
        self.eye.setToolTip("إظهار أو إخفاء كلمة المرور")
        self.eye.clicked.connect(self.toggle_password)

        # Cover the checkbox artwork baked into the background image, then
        # place one real, interactive checkbox above it.
        self.remember_patch = QFrame(self)
        self.remember_patch.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.remember_patch.setStyleSheet(
            "QFrame { background-color: rgba(2, 18, 13, 245); border: none; border-radius: 8px; }"
        )

        self.remember = QCheckBox("تذكرني", self)
        self.remember.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        self.login_button = QPushButton("دخول", self)
        self.login_button.setCursor(Qt.CursorShape.PointingHandCursor)

        self.apply_styles()
        self.reposition_controls()

    def apply_styles(self):
        field_style = """
            QLineEdit {
                background: rgba(2, 13, 10, 248);
                color: #F5E7C5;
                border: 1px solid #D7B477;
                border-radius: 12px;
                padding: 0 20px;
                font: 17px Tahoma;
                selection-background-color: #B99355;
            }
            QLineEdit:focus { border: 2px solid #F0D39A; }
        """
        self.username.setStyleSheet(field_style)
        self.password.setStyleSheet(field_style)
        self.eye.setStyleSheet("""
            QToolButton { background: rgba(2,13,10,248); border: 1px solid #D7B477;
                          border-right: none; border-radius: 10px; padding: 5px; }
            QToolButton:hover { background: #173629; }
        """)
        self.remember.setStyleSheet("""
            QCheckBox { color: #E9D5AC; background: transparent; font: 15px Tahoma; spacing: 9px; }
            QCheckBox::indicator { width: 20px; height: 20px; }
            QCheckBox::indicator:unchecked { border: 2px solid #D7B477; border-radius: 3px;
                                              background: rgba(2,13,10,210); }
            QCheckBox::indicator:checked { border: 2px solid #E8C27D; border-radius: 3px;
                                            background: #B99355; }
        """)
        self.login_button.setStyleSheet("""
            QPushButton {
                color: #17150E;
                border: 1px solid #F5D99F;
                border-radius: 13px;
                font: bold 22px Tahoma;
                background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                    stop:0 #F4D99E, stop:0.48 #D9B36F, stop:1 #A77C3D);
            }
            QPushButton:hover {
                background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                    stop:0 #FFF0C8, stop:1 #D9B36F);
            }
            QPushButton:pressed { background: #A77C3D; }
        """)

    def scaled_rect(self, x, y, w, h):
        sx = self.width() / self.DESIGN_W
        sy = self.height() / self.DESIGN_H
        return QRect(round(x * sx), round(y * sy), round(w * sx), round(h * sy))

    def reposition_controls(self):
        # Positions match the two input rows and action area in the reference artwork.
        self.username.setGeometry(self.scaled_rect(862, 360, 580, 72))
        self.password.setGeometry(self.scaled_rect(862, 459, 520, 72))
        self.eye.setGeometry(self.scaled_rect(1383, 466, 54, 58))
        self.remember_patch.setGeometry(self.scaled_rect(1278, 548, 180, 62))
        self.remember.setGeometry(self.scaled_rect(1290, 553, 158, 50))
        self.remember.raise_()
        self.login_button.setGeometry(self.scaled_rect(862, 624, 580, 84))

    def resizeEvent(self, event):
        self.reposition_controls()
        super().resizeEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        if not self.background.isNull():
            painter.drawPixmap(self.rect(), self.background)
        else:
            painter.fillRect(self.rect(), QColor("#061B14"))
        painter.end()

    def toggle_password(self):
        if self.password.echoMode() == QLineEdit.EchoMode.Password:
            self.password.setEchoMode(QLineEdit.EchoMode.Normal)
        else:
            self.password.setEchoMode(QLineEdit.EchoMode.Password)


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
    

