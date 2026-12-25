import math
import flet as ft

from config import THEME
import database as db
from components.device_card import DeviceCard
from utils import session_set


def build_dashboard_view(
    page: ft.Page,
    cards_registry: dict,
    on_refresh_menu,
    on_export_shift,
    on_logout,
):
    grid_devices = ft.ResponsiveRow(spacing=20, run_spacing=20)
    sessions_restored = False

    txt_badge_idle = ft.Text("متاح: 0", color=THEME["text_main"], weight="bold", size=14)
    txt_badge_run = ft.Text("شغال: 0", color=THEME["success"], weight="bold", size=14)
    txt_badge_pause = ft.Text("متوقف: 0", color=THEME["warning"], weight="bold", size=14)

    def create_status_badge(dot_color, txt_ctrl, border_col):
        return ft.Container(
            bgcolor=THEME["card"],
            padding=ft.padding.symmetric(horizontal=14, vertical=8),
            border_radius=10,
            border=ft.border.all(1, border_col),
            content=ft.Row(
                [
                    ft.Container(width=10, height=10, border_radius=5, bgcolor=dot_color),
                    txt_ctrl,
                ],
                spacing=8,
                alignment=ft.MainAxisAlignment.CENTER,
            ),
        )

    badges_row = ft.Row(
        [
            create_status_badge(THEME["text_muted"], txt_badge_idle, THEME["border"]),
            create_status_badge(THEME["success"], txt_badge_run, "#4D2ECC71"),
            create_status_badge(THEME["warning"], txt_badge_pause, "#4DF39C12"),
        ],
        spacing=12,
    )

    def update_status_badges():
        idle_c = sum(1 for c in grid_devices.controls if getattr(c, "state", "") == "IDLE")
        run_c = sum(1 for c in grid_devices.controls if getattr(c, "state", "") == "RUNNING")
        pause_c = sum(1 for c in grid_devices.controls if getattr(c, "state", "") == "PAUSED")
        txt_badge_idle.value = f"متاح: {idle_c}"
        txt_badge_run.value = f"شغال: {run_c}"
        txt_badge_pause.value = f"متوقف: {pause_c}"
        try:
            badges_row.update()
        except Exception:
            pass

    def restore_active_sessions():
        nonlocal sessions_restored
        if sessions_restored:
            return
        sessions_restored = True
        for row in db.get_active_sessions():
            card = cards_registry.get(row[0])
            if card and card.state == "IDLE":
                card.restore_from_row(row)

    def refresh_devices():
        current_cards = (
            {c.name: c for c in grid_devices.controls} if grid_devices.controls else {}
        )
        new_cards = []
        valid_names = set()
        for d_id, d_name, d_single, d_multi in db.get_devices():
            valid_names.add(d_name)
            if d_name in current_cards:
                card = current_cards[d_name]
                card.device_id = d_id
                card.rate_single = d_single
                card.rate_multi = d_multi
                if card.state == "IDLE":
                    card.current_rate = (
                        d_single if card.current_mode == "Single" else d_multi
                    )
                new_cards.append(card)
            else:
                new_cards.append(
                    DeviceCard(
                        device_id=d_id,
                        name=d_name,
                        rate_single=d_single,
                        rate_multi=d_multi,
                        cards_registry=cards_registry,
                        on_refresh_menu=on_refresh_menu,
                        on_update_badges=update_status_badges,
                    )
                )

        for stale_name in list(cards_registry.keys()):
            if stale_name not in valid_names:
                cards_registry.pop(stale_name, None)

        grid_devices.controls = new_cards
        update_status_badges()
        page.update()
        restore_active_sessions()
        update_status_badges()

    def close_shift_dialog(e):
        d_cost, o_cost, _t_cost, e_cost = db.get_open_shift_totals()
        net_profit = (d_cost + o_cost) - e_cost

        db_active = db.get_active_device_names()
        mem_active = {
            c.name
            for c in grid_devices.controls
            if getattr(c, "state", "IDLE") in ("RUNNING", "PAUSED")
        }
        active_count = len(db_active | mem_active)
        warning_txt = (
            f"\n⚠️ تحذير: يوجد {active_count} أجهزة قيد التشغيل! يجب إنهائها أولاً."
            if active_count > 0
            else ""
        )

        def do_close_shift(ev):
            if active_count > 0:
                page.open(
                    ft.SnackBar(
                        ft.Text("يجب إنهاء جميع الأجهزة المفتوحة أولاً!"),
                        bgcolor=THEME["danger"],
                    )
                )
                return
            on_export_shift()
            db.close_open_shift()
            page.close(dlg_close)
            session_set(page, "username", None)
            session_set(page, "role", None)
            on_logout()
            page.open(
                ft.SnackBar(
                    ft.Text("تم تقفيل الشيفت وحفظ الأرشيف بنجاح!"),
                    bgcolor=THEME["success"],
                )
            )

        dlg_close = ft.AlertDialog(
            modal=True,
            title=ft.Text("تقفيل الشيفت والمحاسبة", weight="bold"),
            bgcolor=THEME["card"],
            content=ft.Column(
                [
                    ft.Text(
                        f"إيرادات الأجهزة: {math.ceil(d_cost)} EGP",
                        color=THEME["text_muted"],
                    ),
                    ft.Text(
                        f"مبيعات الكافيتريا: {math.ceil(o_cost)} EGP",
                        color=THEME["text_muted"],
                    ),
                    ft.Text(
                        f"إجمالي المصروفات: {math.ceil(e_cost)} EGP",
                        color=THEME["danger"],
                    ),
                    ft.Divider(color=THEME["border"]),
                    ft.Text(
                        f"الصافي بالدرج: {math.ceil(net_profit)} EGP",
                        size=24,
                        weight="bold",
                        color=THEME["success"],
                    ),
                    ft.Text(warning_txt, color=THEME["danger"], weight="bold")
                    if warning_txt
                    else ft.Container(),
                ],
                tight=True,
            ),
            actions=[
                ft.ElevatedButton(
                    "إنهاء وتأكيد",
                    on_click=do_close_shift,
                    bgcolor=THEME["danger"],
                    color="white",
                ),
                ft.OutlinedButton(
                    "إلغاء",
                    on_click=lambda ev: page.close(dlg_close),
                    style=ft.ButtonStyle(color=THEME["text_main"]),
                ),
            ],
        )
        page.open(dlg_close)

    view = ft.Container(
        expand=True,
        padding=32,
        visible=True,
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.Row(
                            [
                                ft.Text("الأجهزة الحالية", size=32, weight="bold", color="white"),
                                ft.Container(width=15),
                                badges_row,
                            ],
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                        ft.ElevatedButton(
                            "تقفيل الشيفت",
                            icon="lock",
                            on_click=close_shift_dialog,
                            style=ft.ButtonStyle(
                                bgcolor="#361518",
                                color=THEME["danger"],
                                shape=ft.RoundedRectangleBorder(radius=12),
                                padding=20,
                            ),
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Container(height=12),
                ft.Column(
                    [ft.Container(content=grid_devices, padding=12)],
                    scroll=ft.ScrollMode.AUTO,
                    expand=True,
                ),
            ]
        ),
    )

    return {
        "view": view,
        "refresh_devices": refresh_devices,
        "update_status_badges": update_status_badges,
    }
