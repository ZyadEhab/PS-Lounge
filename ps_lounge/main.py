import asyncio
import os
import flet as ft

from config import THEME, load_config
import database as db
from utils import session_set
from views.dashboard_view import build_dashboard_view
from views.expenses_view import build_expenses_view
from views.history_view import build_history_view
from views.settings_view import build_settings_view
from views.takeaway_view import build_takeaway_view


def main(page: ft.Page):
    db.auto_upgrade_db()

    page.title = "PS Lounge - Flet Enterprise"
    page.bgcolor = THEME["bg"]
    page.padding = 0
    page.rtl = True
    page.theme = ft.Theme(font_family="Segoe UI")
    session_set(page, "username", None)
    session_set(page, "role", None)

    cards_registry = {}
    app_config = load_config()

    # --- الخلفية ---
    bg_container = ft.Container(expand=True)

    def apply_bg():
        src = app_config.get("bg_path", "")
        opacity = app_config.get("bg_opacity", 0.15)
        if src and os.path.exists(src):
            bg_container.image = ft.DecorationImage(
                src=src, fit=ft.ImageFit.COVER, opacity=opacity
            )
        else:
            bg_container.image = None
        try:
            bg_container.update()
        except Exception:
            pass

    apply_bg()

    # --- بناء الشاشات ---
    takeaway = build_takeaway_view(page)
    expenses = build_expenses_view(page)
    history = build_history_view(page)

    def handle_logout():
        main_layout.visible = False
        login_view.visible = True
        txt_login_pass.value = ""
        page.update()

    dashboard = build_dashboard_view(
        page=page,
        cards_registry=cards_registry,
        on_refresh_menu=takeaway["refresh_menu"],
        on_export_shift=history["export_shift"],
        on_logout=handle_logout,
    )

    def refresh_all_data():
        dashboard["refresh_devices"]()
        takeaway["refresh_menu"]()
        dashboard["update_status_badges"]()

    settings = build_settings_view(
        page=page,
        app_config=app_config,
        cards_registry=cards_registry,
        on_apply_bg=apply_bg,
        on_refresh_all=refresh_all_data,
    )

    all_views = [
        dashboard["view"],
        takeaway["view"],
        expenses["view"],
        history["view"],
        settings["view"],
    ]
    for v in all_views:
        v.opacity = 1.0 if v == dashboard["view"] else 0.0
        v.offset = ft.Offset(0, 0)
        v.animate_opacity = ft.Animation(280, ft.AnimationCurve.EASE_OUT)
        v.animate_offset = ft.Animation(280, ft.AnimationCurve.DECELERATE)

    views_container = ft.Column(all_views, expand=True)

    # --- السايدبار والتنقل ---
    def create_nav_btn(icon_name, title_text, idx):
        indicator = ft.Container(
            width=4,
            height=28,
            border_radius=2,
            bgcolor="#00D2FF",
            shadow=ft.BoxShadow(spread_radius=1, blur_radius=8, color="#00D2FF"),
            visible=False,
        )
        icon_ctrl = ft.Icon(icon_name, color=THEME["text_muted"], size=22)
        text_ctrl = ft.Text(
            title_text, size=17, weight="bold", color=THEME["text_muted"]
        )

        btn = ft.Container(
            height=54,
            border_radius=12,
            padding=ft.padding.symmetric(horizontal=12),
            animate=ft.Animation(250, ft.AnimationCurve.EASE_OUT),
            on_click=lambda e: switch_tab(idx),
            content=ft.Row(
                [indicator, icon_ctrl, text_ctrl],
                spacing=14,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )
        btn.data = (indicator, icon_ctrl, text_ctrl)
        return btn

    btn_dash = create_nav_btn("home_rounded", "الأجهزة الحالية", 0)
    btn_takeaway = create_nav_btn("shopping_cart_outlined", "المبيعات", 1)
    btn_expenses = create_nav_btn("account_balance_wallet_outlined", "المصروفات", 2)
    btn_history = create_nav_btn("bar_chart_rounded", "السجل", 3)
    btn_settings = create_nav_btn("settings_outlined", "الإعدادات", 4)
    nav_buttons = [btn_dash, btn_takeaway, btn_expenses, btn_history, btn_settings]

    current_tab_idx = -1

    async def animate_view_entry(target_view):
        await asyncio.sleep(0.02)
        target_view.opacity = 1.0
        target_view.offset = ft.Offset(0, 0)
        try:
            target_view.update()
        except Exception:
            pass

    def switch_tab(tab_index):
        nonlocal current_tab_idx
        if current_tab_idx == tab_index:
            return
        current_tab_idx = tab_index

        for i, btn in enumerate(nav_buttons):
            ind, icn, txt = btn.data
            if i == tab_index:
                ind.visible = True
                icn.color = "#00D2FF"
                txt.color = "white"
                btn.gradient = ft.LinearGradient(
                    begin=ft.alignment.center_right,
                    end=ft.alignment.center_left,
                    colors=["#3800D2FF", "#054361EE", "transparent"],
                )
                btn.border = ft.border.all(1, "#3300D2FF")
                btn.shadow = ft.BoxShadow(
                    spread_radius=0, blur_radius=15, color="#2600D2FF"
                )
            else:
                ind.visible = False
                icn.color = THEME["text_muted"]
                txt.color = THEME["text_muted"]
                btn.gradient = None
                btn.border = None
                btn.shadow = None

        if tab_index == 2:
            expenses["load_data"]()
        elif tab_index == 3:
            history["load_data"]()
        elif tab_index == 4:
            settings["load_all"]()

        for i, v in enumerate(all_views):
            if i == tab_index:
                v.visible = True
                v.opacity = 0.0
                v.offset = ft.Offset(0, 0.03)
            else:
                v.visible = False
                v.opacity = 0.0

        page.update()
        page.run_task(animate_view_entry, all_views[tab_index])

    switch_tab(0)

    logo_header = ft.Column(
        [
            ft.Container(
                padding=14,
                border_radius=50,
                bgcolor="#1500D2FF",
                border=ft.border.all(1.5, "#4D00D2FF"),
                shadow=ft.BoxShadow(spread_radius=2, blur_radius=25, color="#6600D2FF"),
                content=ft.Icon("sports_esports_rounded", size=40, color="#00D2FF"),
            ),
            ft.Container(height=8),
            ft.Text("PS System", size=24, weight=ft.FontWeight.BOLD, color="white"),
            ft.Text("Zezo ExE", size=12, weight=ft.FontWeight.BOLD, color="#00D2FF"),
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=2,
    )

    lbl_current_user = ft.Text(
        "",
        size=13,
        weight=ft.FontWeight.BOLD,
        color=THEME["text_muted"],
        text_align=ft.TextAlign.CENTER,
    )

    def handle_logout_click(e=None):
        session_set(page, "username", None)
        session_set(page, "role", None)
        handle_logout()

    btn_logout = ft.OutlinedButton(
        "تسجيل خروج",
        icon="logout",
        on_click=handle_logout_click,
        style=ft.ButtonStyle(
            color=THEME["danger"],
            side=ft.BorderSide(1, THEME["danger"]),
            shape=ft.RoundedRectangleBorder(radius=10),
        ),
        width=208,
    )

    sidebar = ft.Container(
        width=240,
        bgcolor="#D90D0F18",
        border=ft.border.only(left=ft.BorderSide(1, "#3300D2FF")),
        shadow=ft.BoxShadow(spread_radius=0, blur_radius=25, color="#1A00D2FF"),
        padding=ft.padding.only(top=35, right=16, left=16, bottom=20),
        content=ft.Column(
            [
                ft.Container(content=logo_header, alignment=ft.alignment.center),
                ft.Container(height=25),
                ft.Divider(color="#232840", height=1),
                ft.Container(height=15),
                btn_dash,
                btn_takeaway,
                btn_expenses,
                btn_history,
                btn_settings,
                ft.Container(expand=True),
                ft.Divider(color="#232840", height=1),
                ft.Container(content=lbl_current_user, alignment=ft.alignment.center, padding=ft.padding.symmetric(vertical=6)),
                btn_logout,
            ],
            spacing=8,
        ),
    )

    # --- تسجيل الدخول ---
    txt_login_user = ft.TextField(
        label="اسم المستخدم",
        bgcolor=THEME["panel"],
        border_color=THEME["border"],
        width=300,
        text_align=ft.TextAlign.CENTER,
    )
    txt_login_pass = ft.TextField(
        label="كلمة المرور",
        password=True,
        can_reveal_password=True,
        bgcolor=THEME["panel"],
        border_color=THEME["border"],
        width=300,
        text_align=ft.TextAlign.CENTER,
    )

    def do_login(e=None):
        nonlocal current_tab_idx
        username = (txt_login_user.value or "").strip()
        role = db.authenticate_user(username, txt_login_pass.value)
        if role:
            session_set(page, "username", username)
            session_set(page, "role", role)
            lbl_current_user.value = f"👤 {username} ({role})"
            btn_expenses.visible = True
            btn_history.visible = role == "Admin"
            btn_settings.visible = role == "Admin"
            history["btn_clear_history"].visible = role == "Admin"
            login_view.visible = False
            main_layout.visible = True
            current_tab_idx = -1
            switch_tab(0)
            refresh_all_data()
            page.update()
        else:
            page.open(
                ft.SnackBar(
                    ft.Text("خطأ في اسم المستخدم أو كلمة المرور!"),
                    bgcolor=THEME["danger"],
                )
            )

    txt_login_user.on_submit = do_login
    txt_login_pass.on_submit = do_login

    login_view = ft.Container(
        expand=True,
        alignment=ft.alignment.center,
        visible=True,
        content=ft.Container(
            width=400,
            padding=40,
            bgcolor=THEME["card"],
            border_radius=16,
            border=ft.border.all(1, THEME["border"]),
            shadow=ft.BoxShadow(
                spread_radius=0,
                blur_radius=20,
                color="#4D000000",
                offset=ft.Offset(0, 8),
            ),
            content=ft.Column(
                [
                    ft.Icon("gamepad", size=60, color=THEME["primary"]),
                    ft.Text("PS System", size=32, weight="bold", color="white"),
                    ft.Text("تسجيل الدخول للنظام", size=14, color=THEME["text_muted"]),
                    ft.Container(height=20),
                    txt_login_user,
                    txt_login_pass,
                    ft.Container(height=10),
                    ft.ElevatedButton(
                        "دخول",
                        on_click=do_login,
                        bgcolor=THEME["primary"],
                        color="white",
                        width=300,
                        height=50,
                    ),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                tight=True,
            ),
        ),
    )

    main_layout = ft.Row([sidebar, views_container], expand=True, spacing=0, visible=False)
    page.add(ft.Stack([bg_container, login_view, main_layout], expand=True))


if __name__ == "__main__":
    ft.app(target=main)
