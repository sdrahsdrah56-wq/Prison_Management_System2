
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication, QMainWindow, QLabel
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap, QFont


# تحديد مسار المشروع
BASE_DIR = Path(__file__).resolve().parent

# مسار صورة الخلفية الرسمية
BACKGROUND_PATH = (
    BASE_DIR / "assets" / "images" / "main_background.png"
)


class PrisonManagementApp(QMainWindow):

    def __init__(self):
        super().__init__()

        # إعداد النافذة
        self.setWindowTitle("نظام إدارة المؤسسات الإصلاحية")
        self.setMinimumSize(1100, 700)

        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        # تحميل صورة الخلفية
        self.background = QPixmap(str(BACKGROUND_PATH))

        if self.background.isNull():
            raise FileNotFoundError(
                f"تعذّر تحميل صورة الخلفية:\n{BACKGROUND_PATH}"
            )

        # إنشاء مساحة عرض الصورة
        self.image_label = QLabel()

        self.image_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.setCentralWidget(self.image_label)

        self.update_background()

    # تحديث حجم الخلفية
    def update_background(self):

        scaled_image = self.background.scaled(
            self.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )

        self.image_label.setPixmap(scaled_image)

    # التعامل مع تغيير حجم النافذة
    def resizeEvent(self, event):

        self.update_background()

        super().resizeEvent(event)


# تشغيل التطبيق
if __name__ == "__main__":

    app = QApplication(sys.argv)

    app.setFont(QFont("Tahoma", 10))

    window = PrisonManagementApp()

    window.showMaximized()

    sys.exit(app.exec())
