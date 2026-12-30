from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QLineEdit,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QMessageBox,
    QDialog,
    QFormLayout,
    QDialogButtonBox,
)

from connection import SessionLocal

from modules.prisoners import (
    get_all_prisoners,
    search_prisoners,
    get_prisoner_by_id,
    add_prisoner,
    update_prisoner,
    delete_prisoner,
)


class PrisonerManagementPage(QWidget):

    def __init__(self):
        super().__init__()

        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        self.apply_theme()
        self.build_ui()
        self.load_prisoners()

    # --------------------------------
    # Emerald, gold, and ivory theme
    # --------------------------------

    def apply_theme(self):
        self.setStyleSheet("""
            QWidget {
                background-color: #061B14;
                color: #FFF4DC;
                font-family: Tahoma;
                font-size: 13px;
            }

            QLabel {
                color: #FFF4DC;
            }

            QLineEdit {
                background-color: #103426;
                color: #FFF4DC;
                border: 1px solid #8F7448;
                border-radius: 7px;
                padding: 8px;
                selection-background-color: #147A50;
            }

            QLineEdit:focus {
                border: 2px solid #D7B477;
            }

            QPushButton {
                background-color: #147A50;
                color: #FFF4DC;
                border: 1px solid #D7B477;
                border-radius: 7px;
                padding: 9px 14px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #1B9663;
            }

            QPushButton:pressed {
                background-color: #0B5C3B;
            }

            QTableWidget {
                background-color: #103426;
                alternate-background-color: #0B291E;
                color: #FFF4DC;
                border: 1px solid #8F7448;
                border-radius: 7px;
                gridline-color: #315442;
                selection-background-color: #147A50;
                selection-color: #FFF4DC;
            }

            QTableWidget::item {
                padding: 5px;
            }

            QTableWidget::item:selected {
                background-color: #147A50;
                color: #FFF4DC;
            }

            QHeaderView::section {
                background-color: #09251B;
                color: #D7B477;
                border: 1px solid #315442;
                padding: 9px;
                font-weight: bold;
            }

            QDialog {
                background-color: #061B14;
                color: #FFF4DC;
            }

            QDialogButtonBox QPushButton {
                min-width: 80px;
            }

            QMessageBox {
                background-color: #061B14;
                color: #FFF4DC;
            }
        """)

    # --------------------------------
    # Build User Interface
    # --------------------------------

    def build_ui(self):

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        title = QLabel("إدارة النزلاء")
        title.setStyleSheet("""
            color: #D7B477;
            font-size: 24px;
            font-weight: bold;
            padding: 8px;
        """)

        layout.addWidget(title)

        # Search
        search_layout = QHBoxLayout()

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "ابحث بالاسم أو الرقم الوطني أو الجريمة أو الزنزانة..."
        )
        self.search_input.setMinimumHeight(38)

        self.search_button = QPushButton("بحث")
        self.search_button.setObjectName("action")

        self.refresh_button = QPushButton("تحديث البيانات")
        self.refresh_button.setObjectName("action")

        search_layout.addWidget(self.search_input)
        search_layout.addWidget(self.search_button)
        search_layout.addWidget(self.refresh_button)

        layout.addLayout(search_layout)

        # Action Buttons
        actions = QHBoxLayout()

        self.add_button = QPushButton("إضافة نزيل")
        self.edit_button = QPushButton("تعديل البيانات")
        self.delete_button = QPushButton("حذف نزيل")

        for button in (
            self.add_button,
            self.edit_button,
            self.delete_button
        ):
            button.setObjectName("action")
            actions.addWidget(button)

        layout.addLayout(actions)

        # Table
        self.table = QTableWidget()

        self.headers = [
            "الرقم",
            "الاسم الكامل",
            "الرقم الوطني",
            "العمر",
            "الجريمة",
            "الحكم",
            "رقم الزنزانة",
            "الحالة",
        ]

        self.table.setColumnCount(len(self.headers))
        self.table.setHorizontalHeaderLabels(self.headers)

        self.table.setAlternatingRowColors(True)

        self.table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        self.table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )

        self.table.setSelectionMode(
            QTableWidget.SelectionMode.SingleSelection
        )

        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.table.verticalHeader().setVisible(False)

        layout.addWidget(self.table)

        # Button Connections
        self.search_button.clicked.connect(
            self.load_prisoners
        )

        self.search_input.returnPressed.connect(
            self.load_prisoners
        )

        self.refresh_button.clicked.connect(
            self.refresh_prisoners
        )

        self.add_button.clicked.connect(
            self.add_prisoner_record
        )

        self.edit_button.clicked.connect(
            self.edit_prisoner_record
        )

        self.delete_button.clicked.connect(
            self.delete_prisoner_record
        )

    # --------------------------------
    # Load Prisoners
    # --------------------------------

    def load_prisoners(self):

        keyword = self.search_input.text().strip()

        db = SessionLocal()

        try:

            if keyword:
                records = search_prisoners(db, keyword)
            else:
                records = get_all_prisoners(db)

            self.table.setRowCount(len(records))

            for row, prisoner in enumerate(records):

                values = [
                    prisoner.id,
                    prisoner.full_name,
                    prisoner.national_id,
                    prisoner.age,
                    prisoner.crime,
                    prisoner.sentence,
                    prisoner.cell_number,
                    prisoner.status,
                ]

                for column, value in enumerate(values):

                    item = QTableWidgetItem(
                        "" if value is None else str(value)
                    )

                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignCenter
                    )

                    self.table.setItem(
                        row,
                        column,
                        item
                    )

        except Exception as error:

            QMessageBox.critical(
                self,
                "خطأ",
                f"تعذر تحميل بيانات النزلاء:\n{error}"
            )

        finally:
            db.close()

    # --------------------------------
    # Refresh
    # --------------------------------

    def refresh_prisoners(self):

        self.search_input.clear()
        self.load_prisoners()

    # --------------------------------
    # Selected Prisoner
    # --------------------------------

    def selected_prisoner_id(self):

        row = self.table.currentRow()

        if row < 0:

            QMessageBox.warning(
                self,
                "تنبيه",
                "يرجى تحديد نزيل من الجدول أولاً."
            )

            return None

        item = self.table.item(row, 0)

        if item is None:
            return None

        return int(item.text())

    # --------------------------------
    # Prisoner Dialog
    # --------------------------------

    def open_prisoner_dialog(self, prisoner=None):

        dialog = QDialog(self)

        dialog.setWindowTitle(
            "تعديل بيانات النزيل"
            if prisoner else "إضافة نزيل جديد"
        )

        dialog.setMinimumWidth(420)

        dialog.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        form = QFormLayout(dialog)

        fields = {}

        field_names = [
            ("full_name", "الاسم الكامل"),
            ("national_id", "الرقم الوطني"),
            ("age", "العمر"),
            ("crime", "الجريمة"),
            ("sentence", "الحكم"),
            ("cell_number", "رقم الزنزانة"),
            ("status", "الحالة"),
        ]

        for field_name, label in field_names:

            field = QLineEdit()

            if prisoner is not None:

                value = getattr(
                    prisoner,
                    field_name,
                    None
                )

                field.setText(
                    "" if value is None else str(value)
                )

            elif field_name == "status":

                field.setText("Active")

            fields[field_name] = field

            form.addRow(label, field)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )

        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)

        form.addRow(buttons)

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return None

        data = {
            name: field.text().strip()
            for name, field in fields.items()
        }

        if not data["full_name"]:

            QMessageBox.warning(
                self,
                "بيانات ناقصة",
                "الاسم الكامل مطلوب."
            )

            return None

        return data

    # --------------------------------
    # Add Prisoner
    # --------------------------------

    def add_prisoner_record(self):

        data = self.open_prisoner_dialog()

        if data is None:
            return

        db = SessionLocal()

        try:

            add_prisoner(db, **data)

            QMessageBox.information(
                self,
                "نجاح",
                "تمت إضافة النزيل بنجاح."
            )

            self.load_prisoners()

        except Exception as error:

            QMessageBox.critical(
                self,
                "تعذر الإضافة",
                str(error)
            )

        finally:
            db.close()

    # --------------------------------
    # Edit Prisoner
    # --------------------------------

    def edit_prisoner_record(self):

        prisoner_id = self.selected_prisoner_id()

        if prisoner_id is None:
            return

        db = SessionLocal()

        try:

            prisoner = get_prisoner_by_id(
                db,
                prisoner_id
            )

            if prisoner is None:

                QMessageBox.warning(
                    self,
                    "تنبيه",
                    "النزيل غير موجود."
                )

                return

            data = self.open_prisoner_dialog(prisoner)

            if data is None:
                return

            update_prisoner(
                db,
                prisoner_id,
                **data
            )

            QMessageBox.information(
                self,
                "نجاح",
                "تم تعديل بيانات النزيل بنجاح."
            )

            self.load_prisoners()

        except Exception as error:

            QMessageBox.critical(
                self,
                "تعذر التعديل",
                str(error)
            )

        finally:
            db.close()

    # --------------------------------
    # Delete Prisoner
    # --------------------------------

    def delete_prisoner_record(self):

        prisoner_id = self.selected_prisoner_id()

        if prisoner_id is None:
            return

        answer = QMessageBox.question(
            self,
            "تأكيد الحذف",
            "هل أنت متأكد من حذف هذا النزيل؟",

            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,

            QMessageBox.StandardButton.No
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        db = SessionLocal()

        try:

            delete_prisoner(
                db,
                prisoner_id
            )

            QMessageBox.information(
                self,
                "نجاح",
                "تم حذف النزيل بنجاح."
            )

            self.load_prisoners()

        except Exception as error:

            QMessageBox.critical(
                self,
                "تعذر الحذف",
                str(error)
            )

        finally:
            db.close()
