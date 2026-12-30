import customtkinter as ctk
from connection import engine, Base, SessionLocal
from models import Prisoner, Employee

# ==============================
# APPLICATION SETTINGS
# ==============================

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

BG = "#0B1120"
SIDEBAR = "#101A2D"
CARD = "#17243A"
ACCENT = "#19C6B4"
GOLD = "#D6B36A"
WHITE = "#F4F7FC"
MUTED = "#8998AD"


class PrisonManagementApp(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.title("PRISON MANAGEMENT SYSTEM")
        self.geometry("1450x900")
        self.minsize(1100, 700)
        self.configure(fg_color=BG)

        Base.metadata.create_all(bind=engine)

        self.create_sidebar()
        self.create_main_area()
        self.show_dashboard()

    # ==============================
    # SIDEBAR
    # ==============================

    def create_sidebar(self):

        self.sidebar = ctk.CTkFrame(
            self,
            width=250,
            fg_color=SIDEBAR,
            corner_radius=0
        )

        self.sidebar.pack(side="right", fill="y")
        self.sidebar.pack_propagate(False)

        ctk.CTkLabel(
            self.sidebar,
            text="PMS",
            font=("Arial", 38, "bold"),
            text_color=ACCENT
        ).pack(pady=(35, 5))

        ctk.CTkLabel(
            self.sidebar,
            text="PRISON MANAGEMENT",
            font=("Arial", 11, "bold"),
            text_color=GOLD
        ).pack(pady=(0, 35))

        self.nav_items = [
            ("⌂", "لوحة التحكم", "Dashboard"),
            ("♙", "إدارة السجناء", "Prisoners"),
            ("♧", "إدارة الموظفين", "Employees"),
            ("▦", "إدارة الزنازين", "Cells"),
            ("◷", "إدارة الزيارات", "Visits"),
            ("✚", "الإدارة الطبية", "Medical"),
            ("⚖", "الإدارة القانونية", "Legal"),
            ("▤", "التقارير", "Reports"),
            ("⚙", "الإعدادات", "Settings")
        ]

        self.nav_buttons = {}

        for icon, title, page in self.nav_items:

            button = ctk.CTkButton(
                self.sidebar,
                text=f"  {icon}     {title}",
                font=("Tahoma", 14),
                height=48,
                anchor="e",
                fg_color="transparent",
                hover_color="#243650",
                text_color=WHITE,
                corner_radius=10,
                command=lambda p=page: self.open_page(p)
            )

            button.pack(fill="x", padx=15, pady=4)
            self.nav_buttons[page] = button

        ctk.CTkLabel(
            self.sidebar,
            text="VERSION 1.0.0",
            font=("Arial", 10),
            text_color=MUTED
        ).pack(side="bottom", pady=20)

    # ==============================
    # MAIN AREA
    # ==============================

    def create_main_area(self):

        self.main_area = ctk.CTkFrame(
            self,
            fg_color=BG,
            corner_radius=0
        )

        self.main_area.pack(
            side="right",
            fill="both",
            expand=True
        )

    # ==============================
    # DASHBOARD
    # ==============================

    def show_dashboard(self):

        for widget in self.main_area.winfo_children():
            widget.destroy()

        header = ctk.CTkFrame(
            self.main_area,
            fg_color="transparent"
        )

        header.pack(fill="x", padx=35, pady=(30, 20))

        ctk.CTkLabel(
            header,
            text="لوحة التحكم الرئيسية",
            font=("Tahoma", 27, "bold"),
            text_color=WHITE
        ).pack(anchor="e")

        ctk.CTkLabel(
            header,
            text="مرحباً بك في نظام إدارة المؤسسات الإصلاحية",
            font=("Tahoma", 13),
            text_color=MUTED
        ).pack(anchor="e", pady=8)

        # Statistics

        stats_frame = ctk.CTkFrame(
            self.main_area,
            fg_color="transparent"
        )

        stats_frame.pack(fill="x", padx=25, pady=20)

        db = SessionLocal()

        try:
            prisoner_count = db.query(Prisoner).count()
            employee_count = db.query(Employee).count()
        finally:
            db.close()

        statistics = [
            ("إجمالي السجناء", prisoner_count, ACCENT),
            ("إجمالي الموظفين", employee_count, GOLD),
            ("الزيارات اليوم", "0", "#6B9EFF"),
            ("الزنازين", "0", "#B18CFF")
        ]

        for title, value, color in statistics:

            card = ctk.CTkFrame(
                stats_frame,
                fg_color=CARD,
                corner_radius=16,
                height=145
            )

            card.pack(
                side="right",
                expand=True,
                fill="both",
                padx=9
            )

            card.pack_propagate(False)

            ctk.CTkLabel(
                card,
                text=title,
                font=("Tahoma", 13),
                text_color=MUTED
            ).pack(anchor="e", padx=18, pady=(20, 8))

            ctk.CTkLabel(
                card,
                text=str(value),
                font=("Arial", 30, "bold"),
                text_color=color
            ).pack(anchor="e", padx=18)

        # Welcome Section

        welcome = ctk.CTkFrame(
            self.main_area,
            fg_color=CARD,
            corner_radius=18,
            height=190
        )

        welcome.pack(fill="x", padx=35, pady=25)
        welcome.pack_propagate(False)

        ctk.CTkLabel(
            welcome,
            text="PRISON MANAGEMENT SYSTEM",
            font=("Arial", 23, "bold"),
            text_color=ACCENT
        ).pack(anchor="e", padx=30, pady=(30, 10))

        ctk.CTkLabel(
            welcome,
            text="منصة إدارية متكاملة لإدارة العمليات والبيانات المؤسسية",
            font=("Tahoma", 15),
            text_color=WHITE
        ).pack(anchor="e", padx=30)

        ctk.CTkLabel(
            welcome,
            text="SECURE  •  ORGANIZED  •  PROFESSIONAL",
            font=("Arial", 11, "bold"),
            text_color=GOLD
        ).pack(anchor="e", padx=30, pady=15)

        # Bottom Section

        bottom = ctk.CTkFrame(
            self.main_area,
            fg_color="transparent"
        )

        bottom.pack(fill="both", expand=True, padx=35, pady=10)

        info = ctk.CTkFrame(
            bottom,
            fg_color=CARD,
            corner_radius=16
        )

        info.pack(fill="both", expand=True)

        ctk.CTkLabel(
            info,
            text="نظرة عامة على النظام",
            font=("Tahoma", 19, "bold"),
            text_color=WHITE
        ).pack(anchor="e", padx=25, pady=25)

        ctk.CTkLabel(
            info,
            text="تم الاتصال بقاعدة البيانات بنجاح.",
            font=("Tahoma", 14),
            text_color=ACCENT
        ).pack(anchor="e", padx=25)

        ctk.CTkLabel(
            info,
            text="يمكنك استخدام القائمة الجانبية للوصول إلى أقسام النظام.",
            font=("Tahoma", 13),
            text_color=MUTED
        ).pack(anchor="e", padx=25, pady=15)

    # ==============================
    # NAVIGATION
    # ==============================

    def open_page(self, page):

        if page == "Dashboard":
            self.show_dashboard()
            return

        for widget in self.main_area.winfo_children():
            widget.destroy()

        titles = {
            "Prisoners": "إدارة السجناء",
            "Employees": "إدارة الموظفين",
            "Cells": "إدارة الزنازين",
            "Visits": "إدارة الزيارات",
            "Medical": "الإدارة الطبية",
            "Legal": "الإدارة القانونية",
            "Reports": "التقارير والإحصائيات",
            "Settings": "إعدادات النظام"
        }

        ctk.CTkLabel(
            self.main_area,
            text=titles[page],
            font=("Tahoma", 28, "bold"),
            text_color=WHITE
        ).pack(anchor="e", padx=40, pady=50)

        ctk.CTkLabel(
            self.main_area,
            text="هذا القسم سيتم تطويره في المرحلة القادمة.",
            font=("Tahoma", 16),
            text_color=ACCENT
        ).pack(anchor="e", padx=40)


# ==============================
# RUN APPLICATION
# ==============================

if __name__ == "__main__":
    app = PrisonManagementApp()
    app.mainloop()