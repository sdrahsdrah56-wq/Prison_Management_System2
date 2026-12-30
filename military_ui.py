
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout,
    QFrame, QStackedWidget, QTableWidget, QHeaderView,
    QTableWidgetItem, QLineEdit, QComboBox, QDialog,
    QFormLayout, QMessageBox, QDialogButtonBox,
    QSpinBox, QCheckBox
)

from connection import SessionLocal
from models import Employee, MilitaryPersonnel, MilitaryRank


# ==========================================
# RANK DIALOG
# ==========================================

class MilitaryRankDialog(QDialog):

    def __init__(self, record=None, parent=None):
        super().__init__(parent)

        self.record = record
        self.setWindowTitle("تعديل رتبة" if record else "إضافة رتبة جديدة")
        self.setMinimumWidth(380)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("اسم الرتبة")

        self.category_combo = QComboBox()
        self.category_combo.addItem("ضابط", "Officer")
        self.category_combo.addItem("عنصر", "Enlisted")

        self.order_input = QSpinBox()
        self.order_input.setRange(0, 9999)

        self.active_checkbox = QCheckBox("الرتبة فعالة")
        self.active_checkbox.setChecked(True)

        form.addRow("اسم الرتبة:", self.name_input)
        form.addRow("الفئة:", self.category_combo)
        form.addRow("الترتيب:", self.order_input)
        form.addRow("", self.active_checkbox)

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save |
            QDialogButtonBox.StandardButton.Cancel
        )

        buttons.accepted.connect(self.validate_and_accept)
        buttons.rejected.connect(self.reject)

        layout.addWidget(buttons)

        if record:
            self.name_input.setText(record.name)

            index = self.category_combo.findData(record.category)
            if index >= 0:
                self.category_combo.setCurrentIndex(index)

            self.order_input.setValue(record.sort_order or 0)
            self.active_checkbox.setChecked(bool(record.is_active))

    def validate_and_accept(self):

        if not self.name_input.text().strip():
            QMessageBox.warning(self, "تنبيه", "يرجى إدخال اسم الرتبة.")
            return

        self.accept()

    def get_data(self):
        return {
            "name": self.name_input.text().strip(),
            "category": self.category_combo.currentData(),
            "sort_order": self.order_input.value(),
            "is_active": self.active_checkbox.isChecked()
        }


# ==========================================
# MILITARY PERSONNEL DIALOG
# ==========================================

class MilitaryPersonnelDialog(QDialog):

    def __init__(self, employees, ranks, record=None, parent=None):
        super().__init__(parent)

        self.record = record
        self.ranks = ranks

        self.setWindowTitle(
            "تعديل بيانات عسكرية" if record
            else "إضافة إلى الكادر العسكري"
        )
        self.setMinimumWidth(420)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.employee_combo = QComboBox()

        for employee in employees:
            self.employee_combo.addItem(
                f"{employee.full_name} - رقم {employee.id}",
                employee.id
            )

        self.number_input = QLineEdit()

        self.category_combo = QComboBox()
        self.category_combo.addItem("ضابط", "Officer")
        self.category_combo.addItem("عنصر", "Enlisted")
        self.category_combo.currentIndexChanged.connect(
            self.load_rank_options
        )

        self.rank_combo = QComboBox()

        self.department_input = QLineEdit()
        self.position_input = QLineEdit()

        self.status_combo = QComboBox()
        self.status_combo.addItem("على رأس العمل", "Active")
        self.status_combo.addItem("غير فعال", "Inactive")

        form.addRow("الموظف:", self.employee_combo)
        form.addRow("الرقم العسكري:", self.number_input)
        form.addRow("الفئة:", self.category_combo)
        form.addRow("الرتبة:", self.rank_combo)
        form.addRow("القسم:", self.department_input)
        form.addRow("المنصب:", self.position_input)
        form.addRow("الحالة:", self.status_combo)

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save |
            QDialogButtonBox.StandardButton.Cancel
        )

        buttons.accepted.connect(self.validate_and_accept)
        buttons.rejected.connect(self.reject)

        layout.addWidget(buttons)

        if record:
            self.number_input.setText(record.military_number or "")
            self.department_input.setText(record.department or "")
            self.position_input.setText(record.position or "")

            index = self.category_combo.findData(record.category)
            if index >= 0:
                self.category_combo.setCurrentIndex(index)

            index = self.status_combo.findData(record.status)
            if index >= 0:
                self.status_combo.setCurrentIndex(index)

            index = self.employee_combo.findData(record.employee_id)
            if index >= 0:
                self.employee_combo.setCurrentIndex(index)

            self.employee_combo.setEnabled(False)

        self.load_rank_options()

        if record and record.rank_id:
            index = self.rank_combo.findData(record.rank_id)
            if index >= 0:
                self.rank_combo.setCurrentIndex(index)

    def load_rank_options(self):

        selected_rank_id = self.rank_combo.currentData()

        self.rank_combo.clear()
        self.rank_combo.addItem("بدون رتبة", None)

        category = self.category_combo.currentData()

        for rank in self.ranks:
            if rank.category == category and rank.is_active:
                self.rank_combo.addItem(
                    rank.name,
                    rank.id
                )

        if selected_rank_id is not None:
            index = self.rank_combo.findData(selected_rank_id)
            if index >= 0:
                self.rank_combo.setCurrentIndex(index)

        # دعم السجلات القديمة التي لم يتم ربطها برتبة
        if self.record and self.record.rank_id is None:
            if self.record.rank:
                index = self.rank_combo.findText(self.record.rank)
                if index >= 0:
                    self.rank_combo.setCurrentIndex(index)

    def validate_and_accept(self):

        if self.employee_combo.currentData() is None:
            QMessageBox.warning(self, "تنبيه", "يرجى اختيار الموظف.")
            return

        rank_id = self.rank_combo.currentData()

        if rank_id is not None:
            selected_rank = next(
                (r for r in self.ranks if r.id == rank_id),
                None
            )

            if not selected_rank or selected_rank.category != self.category_combo.currentData():
                QMessageBox.warning(
                    self, "تنبيه",
                    "الرتبة المختارة لا تتوافق مع الفئة."
                )
                return

        self.accept()

    def get_data(self):

        rank_id = self.rank_combo.currentData()
        rank_name = self.rank_combo.currentText() if rank_id else ""

        return {
            "employee_id": self.employee_combo.currentData(),
            "military_number": self.number_input.text().strip() or None,
            "rank_id": rank_id,
            "rank": rank_name,
            "category": self.category_combo.currentData(),
            "department": self.department_input.text().strip(),
            "position": self.position_input.text().strip(),
            "status": self.status_combo.currentData()
        }


# ==========================================
# MILITARY MANAGEMENT PAGE
# ==========================================

class MilitaryManagementPage(QWidget):

    def __init__(self):
        super().__init__()

        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        self.setStyleSheet("""
            QWidget {
                font-family: Tahoma;
                color: #F5F1E7;
            }

            QFrame#panel {
                background: rgba(5, 35, 25, 240);
                border: 1px solid #806B43;
                border-radius: 15px;
            }

            QLabel#title {
                color: #F0D19A;
                font-size: 27px;
                font-weight: bold;
            }

            QLabel#subtitle {
                color: #B9C9BC;
                font-size: 12px;
            }

            QPushButton#sectionButton {
                background: #102D22;
                color: #E9E8DE;
                border: 1px solid #65583D;
                border-radius: 9px;
                padding: 12px;
                text-align: right;
                min-height: 22px;
                font-size: 13px;
            }

            QPushButton#sectionButton:hover {
                background: #18523A;
                border-color: #C7A66D;
            }

            QPushButton#sectionButton:checked {
                background: #18523A;
                color: #FFE9BE;
                border: 1px solid #C7A66D;
                font-weight: bold;
            }

            QFrame#stat {
                background: rgba(5, 39, 27, 242);
                border: 1px solid #B49A65;
                border-radius: 13px;
            }

            QLabel#statTitle {
                color: #D8DFD5;
                font-size: 13px;
            }

            QScrollBar:vertical {
                background: #09251B;
                width: 12px;
                margin: 0;
            }

            QScrollBar::handle:vertical {
                background: #806B43;
                min-height: 25px;
                border-radius: 5px;
            }

            QScrollBar::handle:vertical:hover {
                background: #C7A66D;
            }

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                height: 0;
            }

            QLineEdit, QComboBox, QSpinBox {
                background-color: #F5F1E7;
                color: #173D2E;
                border: 1px solid #B49A65;
                border-radius: 7px;
                padding: 7px;
            }

            QComboBox QAbstractItemView {
                background-color: #F5F1E7;
                color: #173D2E;
                selection-background-color: #176747;
                selection-color: #FFFFFF;
                border: 1px solid #B49A65;
            }

            QCheckBox {
                color: #F5F1E7;
            }

            QPushButton {
                background: #18523A;
                color: white;
                border: 1px solid #B49A65;
                border-radius: 7px;
                padding: 9px 14px;
            }

            QPushButton:hover {
                background: #26734F;
            }

            QDialog {
                background: #102D22;
            }

            QTableWidget {
                background: #F5F1E7;
                color: #173D2E;
                gridline-color: #B49A65;
                selection-background-color: #176747;
                selection-color: white;
            }

            QHeaderView::section {
                background: #102D22;
                color: #F0D19A;
                padding: 7px;
                border: 1px solid #806B43;
            }
        """)

        self.build_ui()

    # ======================================
    # MAIN UI
    # ======================================

    def build_ui(self):

        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(15)

        header = QVBoxLayout()

        title = QLabel("الإدارة العسكرية والأمنية")
        title.setObjectName("title")

        subtitle = QLabel(
            "إدارة وتنظيم الكادر العسكري والإشراف الإداري"
        )
        subtitle.setObjectName("subtitle")

        header.addWidget(title)
        header.addWidget(subtitle)
        root.addLayout(header)

        body = QHBoxLayout()
        body.setSpacing(14)

        sidebar = QFrame()
        sidebar.setObjectName("panel")
        sidebar.setFixedWidth(205)

        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(10, 15, 10, 15)
        side_layout.setSpacing(8)

        sections = [
            ("لوحة المعلومات", self.show_dashboard),
            ("الكادر العسكري", self.show_personnel),
            ("الرتب العسكرية", self.show_ranks),
        ]

        self.section_buttons = []

        for name, callback in sections:
            button = QPushButton(name)
            button.setObjectName("sectionButton")
            button.setCheckable(True)
            button.clicked.connect(callback)

            side_layout.addWidget(button)
            self.section_buttons.append(button)

        side_layout.addStretch()

        self.content = QStackedWidget()

        self.dashboard_page = self.build_dashboard()
        self.personnel_page = self.build_personnel_page()
        self.ranks_page = self.build_ranks_page()

        # الصفحات الفعلية المتاحة حالياً داخل الإدارة العسكرية
        self.all_pages = [
            self.dashboard_page,
            self.personnel_page,
            self.ranks_page,
        ]

        for page in self.all_pages:
            self.content.addWidget(page)

        body.addWidget(sidebar)
        body.addWidget(self.content, 1)

        root.addLayout(body, 1)

        self.refresh_personnel()
        self.refresh_ranks()
        self.show_dashboard()

    # ======================================
    # DASHBOARD
    # ======================================

    def build_dashboard(self):

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(15)

        title = QLabel("لوحة المعلومات العسكرية")
        title.setObjectName("title")
        layout.addWidget(title)

        stats_layout = QHBoxLayout()

        cards = [
            "إجمالي الكادر العسكري",
            "الضباط",
            "العناصر",
            "غير الفعالين"
        ]

        self.stat_values = []

        for name in cards:
            card = QFrame()
            card.setObjectName("stat")

            card_layout = QVBoxLayout(card)

            label = QLabel(name)
            label.setObjectName("statTitle")

            number = QLabel("0")
            number.setObjectName("statValue")

            self.stat_values.append(number)

            card_layout.addWidget(label)
            card_layout.addWidget(number)
            card_layout.addStretch()

            stats_layout.addWidget(card)

        layout.addLayout(stats_layout)

        info = QFrame()
        info.setObjectName("panel")

        info_layout = QVBoxLayout(info)

        info_title = QLabel("نظرة عامة")
        info_title.setObjectName("title")

        info_text = QLabel(
            "مرحباً بك في الإدارة العسكرية والأمنية.\n\n"
            "يمكنك من قسم الكادر العسكري إضافة الموظفين "
            "إلى السجلات العسكرية وإدارة بياناتهم، "
            "ومن قسم الرتب إدارة الرتب العسكرية."
        )

        info_text.setWordWrap(True)
        info_text.setObjectName("subtitle")

        info_layout.addWidget(info_title)
        info_layout.addWidget(info_text)

        layout.addWidget(info)
        layout.addStretch()

        return page

    # ======================================
    # PERSONNEL PAGE
    # ======================================

    def build_personnel_page(self):

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(12)

        title = QLabel("إدارة الكادر العسكري")
        title.setObjectName("title")
        layout.addWidget(title)

        buttons_layout = QHBoxLayout()

        add_button = QPushButton("＋ إضافة موظف")
        add_button.clicked.connect(self.add_personnel)

        edit_button = QPushButton("✎ تعديل")
        edit_button.clicked.connect(self.edit_personnel)

        delete_button = QPushButton("حذف من الكادر")
        delete_button.clicked.connect(self.delete_personnel)

        refresh_button = QPushButton("⟳ تحديث")
        refresh_button.clicked.connect(self.refresh_personnel)

        buttons_layout.addWidget(add_button)
        buttons_layout.addWidget(edit_button)
        buttons_layout.addWidget(delete_button)
        buttons_layout.addWidget(refresh_button)

        layout.addLayout(buttons_layout)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "ابحث بالاسم أو الرقم العسكري أو الرتبة..."
        )
        self.search_input.textChanged.connect(self.filter_personnel)

        layout.addWidget(self.search_input)

        self.personnel_table = QTableWidget()
        self.personnel_table.setColumnCount(8)
        self.personnel_table.setHorizontalHeaderLabels([
            "رقم السجل",
            "اسم الموظف",
            "الرقم العسكري",
            "الرتبة",
            "الفئة",
            "القسم",
            "المنصب",
            "الحالة"
        ])

        self.personnel_table.setAlternatingRowColors(True)
        self.personnel_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )
        self.personnel_table.setSelectionMode(
            QTableWidget.SelectionMode.SingleSelection
        )
        self.personnel_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        self.personnel_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        layout.addWidget(self.personnel_table, 1)

        return page

    # ======================================
    # RANKS PAGE
    # ======================================

    def build_ranks_page(self):

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(12)

        title = QLabel("إدارة الرتب العسكرية")
        title.setObjectName("title")
        layout.addWidget(title)

        buttons = QHBoxLayout()

        add_button = QPushButton("＋ إضافة رتبة")
        add_button.clicked.connect(self.add_rank)

        edit_button = QPushButton("✎ تعديل")
        edit_button.clicked.connect(self.edit_rank)

        toggle_button = QPushButton("تفعيل / تعطيل")
        toggle_button.clicked.connect(self.toggle_rank)

        delete_button = QPushButton("حذف رتبة")
        delete_button.clicked.connect(self.delete_rank)

        refresh_button = QPushButton("⟳ تحديث")
        refresh_button.clicked.connect(self.refresh_ranks)

        buttons.addWidget(add_button)
        buttons.addWidget(edit_button)
        buttons.addWidget(toggle_button)
        buttons.addWidget(delete_button)
        buttons.addWidget(refresh_button)

        layout.addLayout(buttons)

        self.rank_filter = QComboBox()
        self.rank_filter.addItem("كل الفئات", "All")
        self.rank_filter.addItem("الضباط", "Officer")
        self.rank_filter.addItem("العناصر", "Enlisted")
        self.rank_filter.currentIndexChanged.connect(
            self.filter_ranks
        )

        layout.addWidget(self.rank_filter)

        self.ranks_table = QTableWidget()
        self.ranks_table.setColumnCount(5)
        self.ranks_table.setHorizontalHeaderLabels([
            "رقم",
            "اسم الرتبة",
            "الفئة",
            "الترتيب",
            "الحالة"
        ])

        self.ranks_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )
        self.ranks_table.setSelectionMode(
            QTableWidget.SelectionMode.SingleSelection
        )
        self.ranks_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        self.ranks_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        layout.addWidget(self.ranks_table, 1)

        return page

    # ======================================
    # EMPTY PAGES
    # ======================================

    def build_empty_page(self, title_text, description):

        page = QWidget()
        layout = QVBoxLayout(page)

        title = QLabel(title_text)
        title.setObjectName("title")

        panel = QFrame()
        panel.setObjectName("panel")

        panel_layout = QVBoxLayout(panel)

        message = QLabel(description)
        message.setObjectName("emptyMessage")
        message.setAlignment(Qt.AlignmentFlag.AlignCenter)
        message.setWordWrap(True)

        panel_layout.addWidget(message)

        layout.addWidget(title)
        layout.addWidget(panel, 1)

        return page

    # ======================================
    # PERSONNEL DATA
    # ======================================

    def refresh_personnel(self):

        session = SessionLocal()

        try:
            records = (
                session.query(MilitaryPersonnel, Employee, MilitaryRank)
                .join(
                    Employee,
                    MilitaryPersonnel.employee_id == Employee.id
                )
                .outerjoin(
                    MilitaryRank,
                    MilitaryPersonnel.rank_id == MilitaryRank.id
                )
                .order_by(MilitaryPersonnel.id.desc())
                .all()
            )

            self.personnel_table.setRowCount(0)

            for military, employee, rank in records:

                row = self.personnel_table.rowCount()
                self.personnel_table.insertRow(row)

                category = (
                    "ضابط" if military.category == "Officer" else "عنصر"
                )

                status = (
                    "على رأس العمل"
                    if military.status == "Active"
                    else "غير فعال"
                )

                rank_name = rank.name if rank else (military.rank or "")

                values = [
                    military.id,
                    employee.full_name,
                    military.military_number or "",
                    rank_name,
                    category,
                    military.department or "",
                    military.position or "",
                    status
                ]

                for column, value in enumerate(values):
                    item = QTableWidgetItem(str(value))
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                    self.personnel_table.setItem(row, column, item)

            self.update_dashboard_stats()
            self.filter_personnel(self.search_input.text())

        except Exception as error:
            QMessageBox.critical(
                self,
                "خطأ",
                f"تعذر تحميل الكادر العسكري:\n{error}"
            )

        finally:
            session.close()

    def update_dashboard_stats(self):

        session = SessionLocal()

        try:
            total = session.query(MilitaryPersonnel).count()

            officers = session.query(MilitaryPersonnel).filter(
                MilitaryPersonnel.category == "Officer"
            ).count()

            enlisted = session.query(MilitaryPersonnel).filter(
                MilitaryPersonnel.category == "Enlisted"
            ).count()

            inactive = session.query(MilitaryPersonnel).filter(
                MilitaryPersonnel.status == "Inactive"
            ).count()

            values = [total, officers, enlisted, inactive]

            for label, value in zip(self.stat_values, values):
                label.setText(str(value))

        except Exception as error:
            print("Dashboard statistics error:", error)

        finally:
            session.close()

    def filter_personnel(self, text):

        search = text.strip().lower()

        for row in range(self.personnel_table.rowCount()):

            match = False

            for column in range(self.personnel_table.columnCount()):
                item = self.personnel_table.item(row, column)

                if item and search in item.text().lower():
                    match = True
                    break

            self.personnel_table.setRowHidden(row, not match)

    def selected_record_id(self):

        row = self.personnel_table.currentRow()

        if row < 0:
            QMessageBox.warning(
                self,
                "تنبيه",
                "يرجى تحديد سجل من الجدول أولاً."
            )
            return None

        return int(self.personnel_table.item(row, 0).text())

    def add_personnel(self):

        session = SessionLocal()

        try:
            assigned_ids = [
                item[0] for item in
                session.query(MilitaryPersonnel.employee_id).all()
            ]

            employees_query = session.query(Employee)

            if assigned_ids:
                employees_query = employees_query.filter(
                    ~Employee.id.in_(assigned_ids)
                )

            employees = employees_query.order_by(Employee.full_name).all()

            if not employees:
                QMessageBox.information(
                    self,
                    "معلومات",
                    "لا يوجد موظفون متاحون لإضافتهم إلى الكادر العسكري."
                )
                return

            ranks = session.query(MilitaryRank).filter(
                MilitaryRank.is_active.is_(True)
            ).order_by(
                MilitaryRank.sort_order,
                MilitaryRank.name
            ).all()

            dialog = MilitaryPersonnelDialog(
                employees, ranks, parent=self
            )

            if dialog.exec() != QDialog.DialogCode.Accepted:
                return

            data = dialog.get_data()
            record = MilitaryPersonnel(**data)

            session.add(record)
            session.commit()

            QMessageBox.information(
                self,
                "نجاح",
                "تمت إضافة الموظف إلى الكادر العسكري."
            )

        except Exception as error:
            session.rollback()
            QMessageBox.critical(
                self,
                "خطأ",
                f"تعذرت إضافة السجل:\n{error}"
            )

        finally:
            session.close()
            self.refresh_personnel()

    def edit_personnel(self):

        record_id = self.selected_record_id()

        if record_id is None:
            return

        session = SessionLocal()

        try:
            record = session.query(MilitaryPersonnel).filter_by(
                id=record_id
            ).first()

            if not record:
                QMessageBox.warning(
                    self, "تنبيه", "السجل غير موجود."
                )
                return

            employee = session.query(Employee).filter_by(
                id=record.employee_id
            ).first()

            if not employee:
                QMessageBox.warning(
                    self, "تنبيه", "الموظف المرتبط بالسجل غير موجود."
                )
                return

            ranks = session.query(MilitaryRank).filter(
                MilitaryRank.is_active.is_(True)
            ).order_by(
                MilitaryRank.sort_order,
                MilitaryRank.name
            ).all()

            # نضيف الرتبة الحالية حتى لو كانت معطلة
            if record.rank_id:
                current_rank = session.query(MilitaryRank).filter_by(
                    id=record.rank_id
                ).first()

                if current_rank and all(
                    r.id != current_rank.id for r in ranks
                ):
                    ranks.append(current_rank)

            dialog = MilitaryPersonnelDialog(
                [employee], ranks, record, self
            )

            if dialog.exec() != QDialog.DialogCode.Accepted:
                return

            data = dialog.get_data()

            for key, value in data.items():
                if key != "employee_id":
                    setattr(record, key, value)

            session.commit()

            QMessageBox.information(
                self, "نجاح", "تم تعديل البيانات بنجاح."
            )

        except Exception as error:
            session.rollback()
            QMessageBox.critical(
                self, "خطأ", f"تعذر تعديل السجل:\n{error}"
            )

        finally:
            session.close()
            self.refresh_personnel()

    def delete_personnel(self):

        record_id = self.selected_record_id()

        if record_id is None:
            return

        answer = QMessageBox.question(
            self,
            "تأكيد الحذف",
            "هل تريد إزالة هذا السجل من الكادر العسكري؟\n"
            "لن يتم حذف الموظف الأصلي من النظام.",
            QMessageBox.StandardButton.Yes |
            QMessageBox.StandardButton.No
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        session = SessionLocal()

        try:
            record = session.query(MilitaryPersonnel).filter_by(
                id=record_id
            ).first()

            if record:
                session.delete(record)
                session.commit()

                QMessageBox.information(
                    self, "نجاح", "تمت إزالة السجل من الكادر العسكري."
                )

        except Exception as error:
            session.rollback()
            QMessageBox.critical(
                self, "خطأ", f"تعذر حذف السجل:\n{error}"
            )

        finally:
            session.close()
            self.refresh_personnel()

    # ======================================
    # RANKS DATA
    # ======================================

    def refresh_ranks(self):

        session = SessionLocal()

        try:
            records = session.query(MilitaryRank).order_by(
                MilitaryRank.category,
                MilitaryRank.sort_order,
                MilitaryRank.name
            ).all()

            self.ranks_table.setRowCount(0)

            for rank in records:

                row = self.ranks_table.rowCount()
                self.ranks_table.insertRow(row)

                category = (
                    "ضابط" if rank.category == "Officer" else "عنصر"
                )

                status = "فعالة" if rank.is_active else "معطلة"

                values = [
                    rank.id,
                    rank.name,
                    category,
                    rank.sort_order,
                    status
                ]

                for column, value in enumerate(values):
                    item = QTableWidgetItem(str(value))
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                    self.ranks_table.setItem(row, column, item)

            self.filter_ranks()

        except Exception as error:
            QMessageBox.critical(
                self,
                "خطأ",
                f"تعذر تحميل الرتب:\n{error}"
            )

        finally:
            session.close()

    def filter_ranks(self):

        selected_category = self.rank_filter.currentData()

        for row in range(self.ranks_table.rowCount()):

            category_item = self.ranks_table.item(row, 2)

            if not category_item:
                continue

            if selected_category == "All":
                self.ranks_table.setRowHidden(row, False)
            elif selected_category == "Officer":
                self.ranks_table.setRowHidden(
                    row, category_item.text() != "ضابط"
                )
            else:
                self.ranks_table.setRowHidden(
                    row, category_item.text() != "عنصر"
                )

    def selected_rank_id(self):

        row = self.ranks_table.currentRow()

        if row < 0:
            QMessageBox.warning(
                self,
                "تنبيه",
                "يرجى تحديد رتبة من الجدول أولاً."
            )
            return None

        return int(self.ranks_table.item(row, 0).text())

    def add_rank(self):

        dialog = MilitaryRankDialog(parent=self)

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        data = dialog.get_data()
        session = SessionLocal()

        try:
            existing = session.query(MilitaryRank).filter(
                MilitaryRank.name == data["name"],
                MilitaryRank.category == data["category"]
            ).first()

            if existing:
                QMessageBox.warning(
                    self,
                    "تنبيه",
                    "هذه الرتبة موجودة مسبقاً ضمن الفئة نفسها."
                )
                return

            session.add(MilitaryRank(**data))
            session.commit()

            QMessageBox.information(
                self, "نجاح", "تمت إضافة الرتبة بنجاح."
            )

        except Exception as error:
            session.rollback()
            QMessageBox.critical(
                self, "خطأ", f"تعذرت إضافة الرتبة:\n{error}"
            )

        finally:
            session.close()
            self.refresh_ranks()

    def edit_rank(self):

        rank_id = self.selected_rank_id()

        if rank_id is None:
            return

        session = SessionLocal()

        try:
            rank = session.query(MilitaryRank).filter_by(
                id=rank_id
            ).first()

            if not rank:
                QMessageBox.warning(
                    self, "تنبيه", "الرتبة غير موجودة."
                )
                return

            dialog = MilitaryRankDialog(rank, self)

            if dialog.exec() != QDialog.DialogCode.Accepted:
                return

            data = dialog.get_data()

            duplicate = session.query(MilitaryRank).filter(
                MilitaryRank.id != rank_id,
                MilitaryRank.name == data["name"],
                MilitaryRank.category == data["category"]
            ).first()

            if duplicate:
                QMessageBox.warning(
                    self,
                    "تنبيه",
                    "يوجد رتبة أخرى بالاسم نفسه ضمن هذه الفئة."
                )
                return

            linked_count = session.query(MilitaryPersonnel).filter_by(
                rank_id=rank_id
            ).count()

            if linked_count and data["category"] != rank.category:
                QMessageBox.warning(
                    self,
                    "تنبيه",
                    "لا يمكن تغيير فئة رتبة مرتبطة بعسكريين.\n"
                    "افصل العسكريين عنها أو عيّن لهم رتباً مناسبة أولاً."
                )
                return

            for key, value in data.items():
                setattr(rank, key, value)

            session.commit()

            QMessageBox.information(
                self, "نجاح", "تم تعديل الرتبة بنجاح."
            )

        except Exception as error:
            session.rollback()
            QMessageBox.critical(
                self, "خطأ", f"تعذر تعديل الرتبة:\n{error}"
            )

        finally:
            session.close()
            self.refresh_ranks()
            self.refresh_personnel()

    def toggle_rank(self):

        rank_id = self.selected_rank_id()

        if rank_id is None:
            return

        session = SessionLocal()

        try:
            rank = session.query(MilitaryRank).filter_by(
                id=rank_id
            ).first()

            if not rank:
                return

            rank.is_active = not bool(rank.is_active)
            session.commit()

            message = (
                "تم تفعيل الرتبة."
                if rank.is_active
                else "تم تعطيل الرتبة."
            )

            QMessageBox.information(self, "نجاح", message)

        except Exception as error:
            session.rollback()
            QMessageBox.critical(
                self, "خطأ", f"تعذر تغيير حالة الرتبة:\n{error}"
            )

        finally:
            session.close()
            self.refresh_ranks()

    def delete_rank(self):

        rank_id = self.selected_rank_id()

        if rank_id is None:
            return

        session = SessionLocal()

        try:
            rank = session.query(MilitaryRank).filter_by(
                id=rank_id
            ).first()

            if not rank:
                return

            linked_count = session.query(MilitaryPersonnel).filter_by(
                rank_id=rank_id
            ).count()

            if linked_count:
                QMessageBox.warning(
                    self,
                    "لا يمكن الحذف",
                    f"هذه الرتبة مرتبطة بـ {linked_count} سجل عسكري.\n"
                    "يمكنك تعطيلها بدلاً من حذفها."
                )
                return

            answer = QMessageBox.question(
                self,
                "تأكيد الحذف",
                f"هل أنت متأكد من حذف الرتبة: {rank.name}؟",
                QMessageBox.StandardButton.Yes |
                QMessageBox.StandardButton.No
            )

            if answer != QMessageBox.StandardButton.Yes:
                return

            session.delete(rank)
            session.commit()

            QMessageBox.information(
                self, "نجاح", "تم حذف الرتبة."
            )

        except Exception as error:
            session.rollback()
            QMessageBox.critical(
                self, "خطأ", f"تعذر حذف الرتبة:\n{error}"
            )

        finally:
            session.close()
            self.refresh_ranks()

    # ======================================
    # NAVIGATION
    # ======================================

    def set_active_section(self, index):

        for i, button in enumerate(self.section_buttons):
            button.setChecked(i == index)

        self.content.setCurrentIndex(index)

    def show_dashboard(self):
        self.set_active_section(0)

    def show_personnel(self):
        self.refresh_personnel()
        self.set_active_section(1)

    def show_ranks(self):
        self.refresh_ranks()
        self.set_active_section(2)

