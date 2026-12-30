from datetime import date, datetime
from PySide6.QtCore import Qt, QTime
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame,
    QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox, QDialog,
    QFormLayout, QLineEdit, QComboBox, QDateEdit, QTimeEdit, QTabWidget,
    QAbstractItemView
)
from sqlalchemy import text
from connection import SessionLocal


DAYS = [
    "الاثنين", "الثلاثاء", "الأربعاء", "الخميس",
    "الجمعة", "السبت", "الأحد"
]
DAY_INDEX = {name: index for index, name in enumerate(DAYS)}


def _overlap_segments(day, start, end):
    """Return weekly-minute segments, including shifts crossing midnight."""
    start_min = day * 1440 + start
    end_min = day * 1440 + end
    if end <= start:
        end_min += 1440
    week = 7 * 1440
    if end_min <= week:
        return [(start_min, end_min)]
    return [(start_min, week), (0, end_min - week)]


def _has_overlap(day, start, end, existing):
    candidate = _overlap_segments(day, start, end)
    for item in existing:
        other = _overlap_segments(
            item["day_of_week"], item["start_min"], item["end_min"]
        )
        if any(max(a, c) < min(b, d) for a, b in candidate for c, d in other):
            return True
    return False


class DoctorDialog(QDialog):
    def __init__(self, parent=None, doctor=None):
        super().__init__(parent)
        self.setWindowTitle("بيانات الطبيب")
        self.setMinimumWidth(390)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        form = QFormLayout(self)

        self.full_name = QLineEdit()
        self.specialty = QLineEdit()
        self.phone = QLineEdit()
        self.license_number = QLineEdit()
        self.status = QComboBox()
        self.status.addItem("فعال", "Active")
        self.status.addItem("غير فعال", "Inactive")

        form.addRow("الاسم الكامل *", self.full_name)
        form.addRow("التخصص", self.specialty)
        form.addRow("رقم الهاتف", self.phone)
        form.addRow("رقم الترخيص", self.license_number)
        form.addRow("الحالة", self.status)

        if doctor:
            self.full_name.setText(doctor["full_name"] or "")
            self.specialty.setText(doctor["specialty"] or "")
            self.phone.setText(doctor["phone"] or "")
            self.license_number.setText(doctor["license_number"] or "")
            self.status.setCurrentIndex(
                0 if doctor["status"] == "Active" else 1
            )

        buttons = QHBoxLayout()
        save = QPushButton("حفظ")
        cancel = QPushButton("إلغاء")
        save.clicked.connect(self.accept)
        cancel.clicked.connect(self.reject)
        buttons.addWidget(save)
        buttons.addWidget(cancel)
        form.addRow(buttons)

    def values(self):
        return {
            "full_name": self.full_name.text().strip(),
            "specialty": self.specialty.text().strip(),
            "phone": self.phone.text().strip(),
            "license_number": self.license_number.text().strip(),
            "status": self.status.currentData(),
        }


class ShiftDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("إضافة مناوبة أسبوعية")
        self.setMinimumWidth(400)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        form = QFormLayout(self)

        self.doctor = QComboBox()
        self.day = QComboBox()
        self.day.addItems(DAYS)
        self.shift_name = QLineEdit()
        self.shift_name.setPlaceholderText("مثال: صباحية")
        self.start = QTimeEdit()
        self.start.setDisplayFormat("HH:mm")
        self.start.setTime(QTime(8, 0))
        self.end = QTimeEdit()
        self.end.setDisplayFormat("HH:mm")
        self.end.setTime(QTime(16, 0))
        self.effective_from = QDateEdit()
        self.effective_from.setCalendarPopup(True)
        self.effective_from.setDate(date.today())
        self.effective_to = QDateEdit()
        self.effective_to.setCalendarPopup(True)
        self.effective_to.setSpecialValueText("مفتوح")
        self.effective_to.setMinimumDate(date(2000, 1, 1))
        self.effective_to.setDate(date(2099, 12, 31))
        self.no_end = QComboBox()
        self.no_end.addItem("مفتوح دون تاريخ انتهاء", True)
        self.no_end.addItem("تحديد تاريخ انتهاء", False)
        self.no_end.currentIndexChanged.connect(self._toggle_end_date)

        form.addRow("الطبيب *", self.doctor)
        form.addRow("اليوم *", self.day)
        form.addRow("اسم المناوبة *", self.shift_name)
        form.addRow("من الساعة", self.start)
        form.addRow("إلى الساعة", self.end)
        form.addRow("بداية سريان الجدول", self.effective_from)
        form.addRow("نهاية الجدول", self.no_end)
        form.addRow("تاريخ الانتهاء", self.effective_to)

        buttons = QHBoxLayout()
        save = QPushButton("حفظ المناوبة")
        cancel = QPushButton("إلغاء")
        save.clicked.connect(self.accept)
        cancel.clicked.connect(self.reject)
        buttons.addWidget(save)
        buttons.addWidget(cancel)
        form.addRow(buttons)
        self._toggle_end_date()

    def _toggle_end_date(self):
        self.effective_to.setEnabled(not self.no_end.currentData())

    def set_doctors(self, doctors):
        for doctor in doctors:
            self.doctor.addItem(
                f'{doctor["full_name"]} — {doctor["specialty"] or "بدون تخصص"}',
                doctor["id"]
            )

    def values(self):
        return {
            "doctor_id": self.doctor.currentData(),
            "day_of_week": self.day.currentIndex(),
            "shift_name": self.shift_name.text().strip(),
            "start_time": self.start.time().toString("HH:mm"),
            "end_time": self.end.time().toString("HH:mm"),
            "effective_from": self.effective_from.date().toString("yyyy-MM-dd"),
            "effective_to": (
                None if self.no_end.currentData()
                else self.effective_to.date().toString("yyyy-MM-dd")
            ),
        }


class MedicalManagementPage(QWidget):
    """Medical administration page: doctor directory and weekly shift roster."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.setStyleSheet("""
            QWidget { color: #F5F1E7; font-family: Tahoma; }
            QFrame#medicalCard {
                background: rgba(5, 39, 27, 242);
                border: 1px solid #B49A65; border-radius: 14px;
            }
            QLabel#medicalTitle { color: #F0D19A; font-size: 27px; font-weight: bold; }
            QLabel#medicalHint { color: #B9C9BC; font-size: 12px; }
            QPushButton {
                color: #FFF8E9; background: #176344;
                border: 1px solid #C5A66D; border-radius: 9px;
                padding: 9px 14px; min-height: 20px; font-weight: bold;
            }
            QPushButton:hover { background: #207A53; }
            QTableWidget {
                background: rgba(8, 42, 29, 238);
                alternate-background-color: #102D22;
                color: #F7F3E8; gridline-color: #294B38;
                border: 1px solid #806B43; border-radius: 9px;
                selection-background-color: #1A6546;
            }
            QHeaderView::section {
                background: #09251B; color: #E1C18A;
                padding: 10px 6px; border: none; font-weight: bold;
            }
            QLineEdit, QComboBox, QDateEdit, QTimeEdit {
                background: #F6F2E8; color: #17271E;
                border: 1px solid #B49A65; border-radius: 6px; padding: 6px;
            }
            QTabWidget::pane { border: 1px solid #806B43; border-radius: 10px; }
            QTabBar::tab {
                background: #102D22; color: #E9E8DE;
                padding: 10px 22px; border: 1px solid #806B43;
            }
            QTabBar::tab:selected { background: #18523A; color: #FFE9BE; }
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(2, 2, 2, 2)
        root.setSpacing(12)

        title = QLabel("الإدارة الطبية")
        title.setObjectName("medicalTitle")
        root.addWidget(title)
        hint = QLabel("إدارة سجل الأطباء وتنظيم المناوبات الأسبوعية")
        hint.setObjectName("medicalHint")
        root.addWidget(hint)

        self.tabs = QTabWidget()
        root.addWidget(self.tabs, 1)
        self.doctors_tab = QWidget()
        self.shifts_tab = QWidget()
        self.tabs.addTab(self.doctors_tab, "الأطباء")
        self.tabs.addTab(self.shifts_tab, "المناوبات الأسبوعية")
        self._build_doctors_tab()
        self._build_shifts_tab()
        self.refresh_all()

    def _make_table(self, headers):
        table = QTableWidget(0, len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setAlternatingRowColors(True)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        table.verticalHeader().setVisible(False)
        table.verticalHeader().setDefaultSectionSize(42)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        return table

    def _build_doctors_tab(self):
        layout = QVBoxLayout(self.doctors_tab)
        bar = QHBoxLayout()
        self.doctor_search = QLineEdit()
        self.doctor_search.setPlaceholderText("ابحث باسم الطبيب أو التخصص...")
        self.doctor_search.textChanged.connect(self.load_doctors)
        add = QPushButton("إضافة طبيب")
        edit = QPushButton("تعديل الطبيب المحدد")
        toggle = QPushButton("تفعيل / إيقاف الطبيب")
        refresh = QPushButton("تحديث")
        add.clicked.connect(self.add_doctor)
        edit.clicked.connect(self.edit_doctor)
        toggle.clicked.connect(self.toggle_doctor)
        refresh.clicked.connect(self.refresh_all)
        bar.addWidget(self.doctor_search, 1)
        bar.addWidget(add)
        bar.addWidget(edit)
        bar.addWidget(toggle)
        bar.addWidget(refresh)
        layout.addLayout(bar)
        self.doctors_table = self._make_table(
            ["الرقم", "الاسم الكامل", "التخصص", "الهاتف", "رقم الترخيص", "الحالة"]
        )
        layout.addWidget(self.doctors_table)

    def _build_shifts_tab(self):
        layout = QVBoxLayout(self.shifts_tab)
        bar = QHBoxLayout()
        add = QPushButton("إضافة مناوبة")
        cancel = QPushButton("إلغاء المناوبة المحددة")
        refresh = QPushButton("تحديث")
        add.clicked.connect(self.add_shift)
        cancel.clicked.connect(self.cancel_shift)
        refresh.clicked.connect(self.load_shifts)
        bar.addWidget(add)
        bar.addWidget(cancel)
        bar.addWidget(refresh)
        bar.addStretch()
        layout.addLayout(bar)
        self.shifts_table = self._make_table([
            "الرقم", "الطبيب", "اليوم", "المناوبة",
            "من", "إلى", "سارية من", "سارية حتى", "الحالة"
        ])
        layout.addWidget(self.shifts_table)

    def _fetch_doctors(self, active_only=False):
        db = SessionLocal()
        try:
            sql = "SELECT * FROM doctors"
            if active_only:
                sql += " WHERE status = 'Active'"
            sql += " ORDER BY full_name"
            return [dict(row._mapping) for row in db.execute(text(sql)).fetchall()]
        finally:
            db.close()

    def refresh_all(self):
        self.load_doctors()
        self.load_shifts()

    def load_doctors(self):
        try:
            doctors = self._fetch_doctors()
            query = self.doctor_search.text().strip().casefold()
            if query:
                doctors = [
                    d for d in doctors
                    if query in (d["full_name"] or "").casefold()
                    or query in (d["specialty"] or "").casefold()
                ]
            self.doctors_table.setRowCount(len(doctors))
            for row, doctor in enumerate(doctors):
                values = [
                    doctor["id"], doctor["full_name"], doctor["specialty"] or "",
                    doctor["phone"] or "", doctor["license_number"] or "",
                    "فعال" if doctor["status"] == "Active" else "غير فعال"
                ]
                for col, value in enumerate(values):
                    item = QTableWidgetItem(str(value))
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                    self.doctors_table.setItem(row, col, item)
        except Exception as error:
            QMessageBox.critical(self, "خطأ", f"تعذر تحميل الأطباء:\n{error}")

    def _selected_doctor_id(self):
        row = self.doctors_table.currentRow()
        if row < 0:
            return None
        return int(self.doctors_table.item(row, 0).text())

    def add_doctor(self):
        dialog = DoctorDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        values = dialog.values()
        if not values["full_name"]:
            QMessageBox.warning(self, "بيانات ناقصة", "يرجى إدخال اسم الطبيب.")
            return
        db = SessionLocal()
        try:
            db.execute(text("""
                INSERT INTO doctors
                (full_name, specialty, phone, license_number, status)
                VALUES (:full_name, :specialty, :phone, :license_number, :status)
            """), values)
            db.commit()
            self.refresh_all()
        except Exception as error:
            db.rollback()
            QMessageBox.critical(self, "خطأ", f"تعذر حفظ الطبيب:\n{error}")
        finally:
            db.close()

    def edit_doctor(self):
        doctor_id = self._selected_doctor_id()
        if doctor_id is None:
            QMessageBox.information(self, "اختيار طبيب", "حدد طبيباً من الجدول أولاً.")
            return
        db = SessionLocal()
        try:
            row = db.execute(
                text("SELECT * FROM doctors WHERE id=:id"), {"id": doctor_id}
            ).fetchone()
            doctor = dict(row._mapping) if row else None
        finally:
            db.close()
        if not doctor:
            return
        dialog = DoctorDialog(self, doctor)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        values = dialog.values()
        if not values["full_name"]:
            QMessageBox.warning(self, "بيانات ناقصة", "يرجى إدخال اسم الطبيب.")
            return
        values["id"] = doctor_id
        db = SessionLocal()
        try:
            db.execute(text("""
                UPDATE doctors SET full_name=:full_name, specialty=:specialty,
                phone=:phone, license_number=:license_number, status=:status
                WHERE id=:id
            """), values)
            db.commit()
            self.refresh_all()
        except Exception as error:
            db.rollback()
            QMessageBox.critical(self, "خطأ", f"تعذر تعديل الطبيب:\n{error}")
        finally:
            db.close()

    def toggle_doctor(self):
        doctor_id = self._selected_doctor_id()
        if doctor_id is None:
            QMessageBox.information(self, "اختيار طبيب", "حدد طبيباً من الجدول أولاً.")
            return
        db = SessionLocal()
        try:
            row = db.execute(
                text("SELECT status FROM doctors WHERE id=:id"), {"id": doctor_id}
            ).fetchone()
            if not row:
                return
            new_status = "Inactive" if row[0] == "Active" else "Active"
            db.execute(
                text("UPDATE doctors SET status=:status WHERE id=:id"),
                {"status": new_status, "id": doctor_id}
            )
            db.commit()
            self.refresh_all()
        except Exception as error:
            db.rollback()
            QMessageBox.critical(self, "خطأ", f"تعذر تغيير حالة الطبيب:\n{error}")
        finally:
            db.close()

    def load_shifts(self):
        db = SessionLocal()
        try:
            rows = db.execute(text("""
                SELECT s.id, d.full_name AS doctor_name, s.day_of_week,
                       s.shift_name, s.start_time, s.end_time,
                       s.effective_from, s.effective_to, s.status
                FROM doctor_shifts s
                JOIN doctors d ON d.id = s.doctor_id
                ORDER BY s.day_of_week, s.start_time, d.full_name
            """)).fetchall()
            self.shifts_table.setRowCount(len(rows))
            for row_index, row in enumerate(rows):
                values = [
                    row.id, row.doctor_name, DAYS[row.day_of_week],
                    row.shift_name, row.start_time, row.end_time,
                    row.effective_from, row.effective_to or "مفتوح",
                    "فعالة" if row.status == "Active" else "ملغاة"
                ]
                for col, value in enumerate(values):
                    item = QTableWidgetItem(str(value))
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                    self.shifts_table.setItem(row_index, col, item)
        except Exception as error:
            QMessageBox.critical(self, "خطأ", f"تعذر تحميل المناوبات:\n{error}")
        finally:
            db.close()

    def add_shift(self):
        doctors = self._fetch_doctors(active_only=True)
        if not doctors:
            QMessageBox.information(
                self, "لا يوجد أطباء فعالون",
                "أضف طبيباً وفعّل حسابه قبل إنشاء مناوبة."
            )
            return
        dialog = ShiftDialog(self)
        dialog.set_doctors(doctors)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        values = dialog.values()
        if not values["doctor_id"] or not values["shift_name"]:
            QMessageBox.warning(self, "بيانات ناقصة", "يرجى إكمال بيانات المناوبة.")
            return
        if values["effective_to"] and values["effective_to"] < values["effective_from"]:
            QMessageBox.warning(
                self, "تاريخ غير صحيح",
                "تاريخ انتهاء الجدول يجب ألا يسبق تاريخ بدايته."
            )
            return

        start = QTime.fromString(values["start_time"], "HH:mm")
        end = QTime.fromString(values["end_time"], "HH:mm")
        start_min = start.hour() * 60 + start.minute()
        end_min = end.hour() * 60 + end.minute()

        db = SessionLocal()
        try:
            rows = db.execute(text("""
                SELECT day_of_week, start_time, end_time
                FROM doctor_shifts
                WHERE doctor_id=:doctor_id AND status='Active'
                  AND (effective_to IS NULL OR effective_to >= :effective_from)
                  AND (:effective_to IS NULL OR effective_from <= :effective_to)
            """), values).fetchall()

            existing = []
            for row in rows:
                t1 = QTime.fromString(row.start_time, "HH:mm")
                t2 = QTime.fromString(row.end_time, "HH:mm")
                existing.append({
                    "day_of_week": row.day_of_week,
                    "start_min": t1.hour() * 60 + t1.minute(),
                    "end_min": t2.hour() * 60 + t2.minute(),
                })

            if _has_overlap(
                values["day_of_week"], start_min, end_min, existing
            ):
                QMessageBox.warning(
                    self, "تعارض في المناوبات",
                    "هذه المناوبة تتداخل زمنياً مع مناوبة أخرى للطبيب نفسه "
                    "خلال فترة سريان مشتركة."
                )
                return

            db.execute(text("""
                INSERT INTO doctor_shifts
                (doctor_id, day_of_week, shift_name, start_time, end_time,
                 effective_from, effective_to, status)
                VALUES (:doctor_id, :day_of_week, :shift_name, :start_time,
                        :end_time, :effective_from, :effective_to, 'Active')
            """), values)
            db.commit()
            self.load_shifts()
        except Exception as error:
            db.rollback()
            QMessageBox.critical(self, "خطأ", f"تعذر حفظ المناوبة:\n{error}")
        finally:
            db.close()

    def cancel_shift(self):
        row = self.shifts_table.currentRow()
        if row < 0:
            QMessageBox.information(self, "اختيار مناوبة", "حدد مناوبة من الجدول أولاً.")
            return
        shift_id = int(self.shifts_table.item(row, 0).text())
        answer = QMessageBox.question(
            self, "تأكيد الإلغاء",
            "هل تريد إلغاء المناوبة المحددة؟ سيبقى سجلها محفوظاً."
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        db = SessionLocal()
        try:
            db.execute(
                text("UPDATE doctor_shifts SET status='Cancelled' WHERE id=:id"),
                {"id": shift_id}
            )
            db.commit()
            self.load_shifts()
        except Exception as error:
            db.rollback()
            QMessageBox.critical(self, "خطأ", f"تعذر إلغاء المناوبة:\n{error}")
        finally:
            db.close()
