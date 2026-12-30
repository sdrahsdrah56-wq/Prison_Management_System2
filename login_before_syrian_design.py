import base64
import hashlib
import hmac
import secrets
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import (
    QFont,
    QIcon,
    QPixmap,
    QPainter,
    QPen,
    QColor,
)
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QLabel,
    QLineEdit,
    QPushButton,
    QMessageBox,
    QVBoxLayout,
    QHBoxLayout,
    QFrame,
    QToolButton,
    QGraphicsDropShadowEffect,
)

from connection import SessionLocal
from models import Employee
from dashboard_preview import DashboardPreview


BASE_DIR = Path(__file__).resolve().parent

DEFAULT_USERNAME = "admin"
DEFAULT_PASSWORD = "Admin@12345"
HASH_ITERATIONS = 310_000


GOLD = "#D7B477"
GOLD_LIGHT = "#F0D39A"
NAVY = "#0B1728"
CARD = "#12243A"
FIELD = "#0D1C30"
WHITE = "#F5F5F5"
MUTED = "#AAB6C5"


# ==========================================
# تشفير كلمات المرور والتحقق منها
# ==========================================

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


# ==========================================
# رسم الأيقونات الذهبية
# ==========================================

def create_icon(icon_type):
    pixmap = QPixmap(32, 32)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    pen = QPen(QColor(GOLD))
    pen.setWidthF(2.0)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)

    if icon_type == "user":
        painter.drawEllipse(11, 4, 10, 10)
        painter.drawArc(5, 15, 22, 17, 0, 180 * 16)

    elif icon_type == "lock":
        painter.drawRoundedRect(6, 14, 20, 15, 3, 3)
        painter.drawArc(10, 3, 12, 20, 0, 180 * 16)

    elif icon_type == "eye":
        painter.drawEllipse(3, 9, 26, 14)
        painter.drawEllipse(12, 12, 8, 8)

    painter.end()

    return QIcon(pixmap)


# ==========================================
# شاشة تسجيل الدخول الجديدة
# ==========================================

class LoginWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("نظام إدارة السجون")
        self.setMinimumSize(850, 600)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        self.setStyleSheet(f"""
            QMainWindow {{
                background-color: {NAVY};
            }}

            QWidget {{
                font-family: Tahoma;
            }}

            QLabel {{
                color: {WHITE};
            }}

            QFrame#loginCard {{
                background-color: {CARD};
                border: 1px solid rgba(215, 180, 119, 90);
                border-radius: 22px;
            }}

            QFrame#inputFrame {{
                background-color: {FIELD};
                border: 1px solid #31445B;
                border-radius: 10px;
            }}

            QFrame#inputFrame:focus-within {{
                border: 1px solid {GOLD};
            }}

            QLineEdit {{
                background: transparent;
                border: none;
                color: {WHITE};
                font-size: 16px;
                padding: 10px;
                selection-background-color: {GOLD};
                selection-color: {NAVY};
            }}

            QToolButton {{
                background: transparent;
                border: none;
                padding: 5px;
            }}

            QPushButton#loginButton {{
                background-color: {GOLD};
                color: {NAVY};
                border: none;
                border-radius: 10px;
                font-size: 17px;
                font-weight: bold;
                padding: 13px;
            }}

            QPushButton#loginButton:hover {{
                background-color: {GOLD_LIGHT};
            }}

            QPushButton#loginButton:pressed {{
                background-color: #B89459;
            }}
        """)

        self.build_interface()

    def build_interface(self):

        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QVBoxLayout(central)
        main_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # خلفية متدرجة
        central.setStyleSheet(f"""
            QWidget {{
                background-color: {NAVY};
            }}
        """)

        # البطاقة الرئيسية
        self.card = QFrame()
        self.card.setObjectName("loginCard")
        self.card.setFixedWidth(460)

        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(45)
        shadow.setOffset(0, 12)
        shadow.setColor(QColor(0, 0, 0, 130))

        self.card.setGraphicsEffect(shadow)

        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(42, 38, 42, 38)
        card_layout.setSpacing(18)

        # الشعار الدائري
        logo = QLabel("✦")
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setFixedSize(72, 72)
        logo.setStyleSheet(f"""
            QLabel {{
                background-color: #1B3048;
                color: {GOLD};
                border: 1px solid {GOLD};
                border-radius: 36px;
                font-size: 35px;
            }}
        """)

        card_layout.addWidget(
            logo,
            alignment=Qt.AlignmentFlag.AlignCenter
        )

        # العنوان
        title = QLabel("نظام إدارة السجون")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(f"""
            QLabel {{
                color: {GOLD_LIGHT};
                font-size: 25px;
                font-weight: bold;
                background: transparent;
            }}
        """)

        card_layout.addWidget(title)

        subtitle = QLabel("مرحباً بك، يرجى تسجيل الدخول للمتابعة")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet(f"""
            QLabel {{
                color: {MUTED};
                font-size: 12px;
                background: transparent;
            }}
        """)

        card_layout.addWidget(subtitle)

        card_layout.addSpacing(12)

        # عنوان اسم المستخدم
        username_label = QLabel("اسم المستخدم")
        username_label.setStyleSheet(
            "font-size: 14px; background: transparent;"
        )

        card_layout.addWidget(username_label)

        # حقل اسم المستخدم
        username_frame = self.create_input_frame("user")

        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("أدخل اسم المستخدم")
        self.username_input.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.username_input.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        username_frame.layout().addWidget(self.username_input)

        card_layout.addWidget(username_frame)

        # عنوان كلمة المرور
        password_label = QLabel("كلمة المرور")
        password_label.setStyleSheet(
            "font-size: 14px; background: transparent;"
        )

        card_layout.addWidget(password_label)

        # حقل كلمة المرور
        password_frame = self.create_input_frame("lock")

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("أدخل كلمة المرور")
        self.password_input.setEchoMode(
            QLineEdit.EchoMode.Password
        )
        self.password_input.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.password_input.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        password_frame.layout().addWidget(self.password_input)

        # زر العين الواحدة
        self.eye_button = QToolButton()
        self.eye_button.setIcon(create_icon("eye"))
        self.eye_button.setIconSize(
            self.eye_button.iconSize()
        )
        self.eye_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        self.eye_button.setToolTip("إظهار أو إخفاء كلمة المرور")
        self.eye_button.clicked.connect(
            self.toggle_password_visibility
        )

        password_frame.layout().addWidget(self.eye_button)

        card_layout.addWidget(password_frame)

        card_layout.addSpacing(12)

        # زر تسجيل الدخول
        self.login_button = QPushButton("تسجيل الدخول")
        self.login_button.setObjectName("loginButton")
        self.login_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        self.login_button.setMinimumHeight(48)

        self.login_button.clicked.connect(self.login)

        card_layout.addWidget(self.login_button)

        # تذييل البطاقة
        footer = QLabel("نظام إدارة السجون")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        footer.setStyleSheet(f"""
            QLabel {{
                color: {MUTED};
                font-size: 10px;
                background: transparent;
            }}
        """)

        card_layout.addSpacing(8)
        card_layout.addWidget(footer)

        main_layout.addWidget(self.card)

        self.username_input.returnPressed.connect(
            self.password_input.setFocus
        )

        self.password_input.returnPressed.connect(
            self.login
        )

        self.username_input.setFocus()

    def create_input_frame(self, icon_type):

        frame = QFrame()
        frame.setObjectName("inputFrame")
        frame.setFixedHeight(54)

        layout = QHBoxLayout(frame)
        layout.setContentsMargins(12, 4, 12, 4)
        layout.setSpacing(8)
        layout.setDirection(QHBoxLayout.Direction.LeftToRight)

        icon_label = QLabel()
        icon_label.setPixmap(
            create_icon(icon_type).pixmap(25, 25)
        )
        icon_label.setFixedSize(28, 28)
        icon_label.setStyleSheet("background: transparent;")

        layout.addWidget(icon_label)

        return frame

    def toggle_password_visibility(self):

        if self.password_input.echoMode() == QLineEdit.EchoMode.Password:
            self.password_input.setEchoMode(
                QLineEdit.EchoMode.Normal
            )
        else:
            self.password_input.setEchoMode(
                QLineEdit.EchoMode.Password
            )

    # ======================================
    # تسجيل الدخول
    # ======================================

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

            # ترقية كلمات المرور القديمة إلى التشفير الحديث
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

    # ======================================
    # فتح لوحة التحكم
    # ======================================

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


# ==========================================
# تشغيل البرنامج
# ==========================================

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