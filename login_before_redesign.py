import base64
import hashlib
import hmac
import secrets
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap, QFont, QIcon, QPainter, QPen, QColor
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QLabel,
    QLineEdit,
    QPushButton,
    QMessageBox,
)

from connection import SessionLocal
from models import Employee
from dashboard_preview import DashboardPreview


BASE_DIR = Path(__file__).resolve().parent
LOGIN_IMAGE = BASE_DIR / "assets" / "images" / "login_background.png"

DEFAULT_USERNAME = "admin"
DEFAULT_PASSWORD = "Admin@12345"
HASH_ITERATIONS = 310_000


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)

    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        HASH_ITERATIONS,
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
            "sha256",
            password.encode("utf-8"),
            salt,
            int(iterations),
        )

        return hmac.compare_digest(actual, expected)

    except (ValueError, TypeError):
        return False


def create_eye_icon() -> QIcon:
    """رسم أيقونة عين ذهبية واحدة بدون خط أو علامة X."""

    pixmap = QPixmap(24, 24)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    pen = QPen(QColor("#d7b477"))
    pen.setWidthF(1.8)

    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)

    painter.drawEllipse(3, 7, 18, 10)
    painter.drawEllipse(9, 10, 6, 6)

    painter.end()

    return QIcon(pixmap)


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


class LoginWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Prison Management System")
        self.setMinimumSize(1000, 600)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        self.central = QWidget()
        self.setCentralWidget(self.central)

        if not LOGIN_IMAGE.exists():
            raise FileNotFoundError(
                "لم يتم العثور على صورة تسجيل الدخول:\n"
                f"{LOGIN_IMAGE}"
            )

        self.background = QPixmap(str(LOGIN_IMAGE))

        if self.background.isNull():
            raise RuntimeError(
                "تعذّر تحميل صورة شاشة تسجيل الدخول."
            )

        self.background_label = QLabel(self.central)
        self.background_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        self.background_label.lower()

        # خانة اسم المستخدم
        self.username_input = QLineEdit(self.central)
        self.username_input.setObjectName("usernameInput")
        self.username_input.setPlaceholderText("")
        self.username_input.setAlignment(
            Qt.AlignmentFlag.AlignRight
        )
        self.username_input.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        # خانة كلمة المرور
        self.password_input = QLineEdit(self.central)
        self.password_input.setObjectName("passwordInput")
        self.password_input.setPlaceholderText("")
        self.password_input.setEchoMode(
            QLineEdit.EchoMode.Password
        )
        self.password_input.setAlignment(
            Qt.AlignmentFlag.AlignRight
        )
        self.password_input.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        # إضافة عين واحدة فقط، بدون علامة X
        self.password_eye_action = self.password_input.addAction(
            create_eye_icon(),
            QLineEdit.ActionPosition.TrailingPosition,
        )

        self.password_eye_action.setCheckable(True)
        self.password_eye_action.setToolTip(
            "إظهار أو إخفاء كلمة المرور"
        )

        self.password_eye_action.triggered.connect(
            self.toggle_password_visibility
        )

        # زر تسجيل الدخول
        self.login_button = QPushButton("", self.central)
        self.login_button.setObjectName("loginButton")
        self.login_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        self.login_button.clicked.connect(self.login)

        # الحفاظ على شفافية الحقول والتصميم الأصلي
        self.setStyleSheet("""
            QLineEdit {
                background: transparent;
                border: none;
                color: white;
                font-family: Tahoma;
                font-size: 18px;
                padding: 4px 12px;
                selection-background-color: #d7b477;
                selection-color: #0c192a;
            }

            QLineEdit:focus {
                background: transparent;
                border: none;
                outline: none;
            }

            QPushButton#loginButton {
                background: transparent;
                border: none;
            }

            QPushButton#loginButton:hover {
                background: rgba(255, 255, 255, 22);
                border-radius: 18px;
            }

            QPushButton#loginButton:pressed {
                background: rgba(0, 0, 0, 25);
                border-radius: 18px;
            }
        """)

        self.username_input.returnPressed.connect(
            self.password_input.setFocus
        )

        self.password_input.returnPressed.connect(
            self.login
        )

        self.update_layout()

    def toggle_password_visibility(self, checked):
        if checked:
            self.password_input.setEchoMode(
                QLineEdit.EchoMode.Normal
            )
        else:
            self.password_input.setEchoMode(
                QLineEdit.EchoMode.Password
            )

        # تبقى الأيقونة عيناً عادية في الحالتين
        self.password_eye_action.setIcon(
            create_eye_icon()
        )

    def update_layout(self):
        width = self.central.width()
        height = self.central.height()

        self.background_label.setGeometry(
            0, 0, width, height
        )

        scaled = self.background.scaled(
            width,
            height,
            Qt.AspectRatioMode.IgnoreAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )

        self.background_label.setPixmap(scaled)

        self.username_input.setGeometry(
            int(width * 0.495),
            int(height * 0.485),
            int(width * 0.365),
            int(height * 0.085),
        )

        self.password_input.setGeometry(
            int(width * 0.495),
            int(height * 0.602),
            int(width * 0.365),
            int(height * 0.085),
        )

        self.login_button.setGeometry(
            int(width * 0.493),
            int(height * 0.725),
            int(width * 0.414),
            int(height * 0.095),
        )

        self.background_label.lower()

        self.username_input.raise_()
        self.password_input.raise_()
        self.login_button.raise_()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_layout()

    def login(self):
        username = self.username_input.text().strip()
        password = self.password_input.text()

        if not username or not password:
            QMessageBox.warning(
                self,
                "بيانات ناقصة",
                "يرجى إدخال اسم المستخدم وكلمة المرور.",
            )
            return

        db = SessionLocal()

        try:
            employee = db.query(Employee).filter(
                Employee.username == username
            ).first()

            if employee is None or employee.status != "Active":
                QMessageBox.warning(
                    self,
                    "تعذّر تسجيل الدخول",
                    "اسم المستخدم أو كلمة المرور غير صحيحة، "
                    "أو أن الحساب غير نشط.",
                )
                return

            if not verify_password(
                password,
                employee.password
            ):
                QMessageBox.warning(
                    self,
                    "تعذّر تسجيل الدخول",
                    "اسم المستخدم أو كلمة المرور غير صحيحة.",
                )
                return

            if not (
                employee.password or ""
            ).startswith("pbkdf2_sha256$"):

                employee.password = hash_password(password)
                db.commit()

        except Exception as error:
            db.rollback()

            QMessageBox.critical(
                self,
                "خطأ بقاعدة البيانات",
                f"حدث خطأ أثناء تسجيل الدخول:\n{error}",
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
                self,
                "خطأ",
                "تم التحقق من الحساب، لكن تعذّر فتح لوحة التحكم:\n"
                f"{error}",
            )


if __name__ == "__main__":

    app = QApplication(sys.argv)
    app.setFont(QFont("Tahoma", 10))

    try:
        ensure_initial_admin()

        window = LoginWindow()
        window.showMaximized()

    except Exception as error:
        QMessageBox.critical(
            None,
            "تعذّر تشغيل شاشة الدخول",
            "تأكد من أن قاعدة البيانات والجداول موجودة، "
            "وأن ملفات المشروع في أماكنها الصحيحة.\n\n"
            f"التفاصيل:\n{error}",
        )

        sys.exit(1)

    sys.exit(app.exec())