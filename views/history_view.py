import datetime
import json
import math
import flet as ft

from config import THEME
import database as db
from utils import write_rows_to_csv


def build_history_view(page: ft.Page):
    current_history_filter = "اليوم"
    custom_search_date = None
    history_list = ft.ListView(expand=True, spacing=10)

    lbl_total_revenue = ft.Text("0 EGP", size=32, weight="bold", color=THEME["success"])
    lbl_devices_revenue = ft.Text("0 EGP", size=20, weight="bold", color="white")
    lbl_orders_revenue = ft.Text("0 EGP", size=20, weight="bold", color="white")

    btn_filter_all = ft.ElevatedButton(
        "الكل",
        on_click=lambda e: set_history_filter("الكل"),
        bgcolor=THEME["panel"],
        color="white",
    )
    btn_filter_today = ft.ElevatedButton(
        "اليوم",
        on_click=lambda e: set_history_filter("اليوم"),
        bgcolor=THEME["primary"],
        color="white",
    )
    btn_filter_yest = ft.ElevatedButton(
        "أمس",
        on_click=lambda e: set_history_filter("أمس"),
        bgcolor=THEME["panel"],
        color="white",
    )
    date_picker = ft.DatePicker(
        on_change=lambda e: set_history_filter("مخصص", e.control.value),
        cancel_text="إلغاء",
        confirm_text="اختيار",
        help_text="اختر تاريخ للبحث",
    )
    page.overlay.append(date_picker)
    btn_filter_custom = ft.ElevatedButton(
        "بحث بالنتيجة",
        icon="calendar_month",
        on_click=lambda e: page.open(date_picker),
        bgcolor=THEME["panel"],
        color="white",
    )

    def confirm_delete_all(e):
        def do_delete_all(ev):
            db.clear_all_history()
            page.close(dlg)
            load_history_data()
            page.open(
                ft.SnackBar(
                    ft.Text("تم مسح السجل بالكامل بنجاح!"), bgcolor=THEME["success"]
                )
            )

        dlg = ft.AlertDialog(
            title=ft.Text("تحذير خطير!", color=THEME["danger"], weight="bold"),
            content=ft.Text("هل أنت متأكد من مسح جميع الفواتير من السجل نهائياً؟"),
            bgcolor=THEME["card"],
            actions=[
                ft.ElevatedButton(
                    "مسح نهائي",
                    on_click=do_delete_all,
                    bgcolor=THEME["danger"],
                    color="white",
                ),
                ft.OutlinedButton("إلغاء", on_click=lambda ev: page.close(dlg)),
            ],
        )
        page.open(dlg)

    btn_clear_history = ft.ElevatedButton(
        "مسح السجل",
        icon="delete_forever",
        on_click=confirm_delete_all,
        style=ft.ButtonStyle(bgcolor=THEME["danger"], color="white", padding=15),
    )

    def set_history_filter(f_mode, dt=None):
        nonlocal current_history_filter, custom_search_date
        current_history_filter = f_mode
        if dt:
            custom_search_date = dt.strftime("%Y-%m-%d")
        elif f_mode != "مخصص":
            custom_search_date = None
        load_history_data()

    def show_invoice_details(json_str):
        try:
            orders = json.loads(json_str) if json_str else []
        except Exception:
            orders = []
        if not orders:
            content = ft.Text(
                "لا توجد طلبات في هذه الفاتورة.",
                color=THEME["text_muted"],
                text_align=ft.TextAlign.CENTER,
            )
        else:
            agg = {}
            for itm in orders:
                n = itm.get("name", "بدون اسم")
                if n in agg:
                    agg[n]["qty"] += 1
                    agg[n]["total"] += itm.get("price", 0)
                else:
                    agg[n] = {"qty": 1, "total": itm.get("price", 0)}
            content = ft.Column(
                [
                    ft.Row(
                        [
                            ft.Text(f"{n} (x{d['qty']})", weight="bold"),
                            ft.Text(
                                f"{d['total']} EGP",
                                color=THEME["primary"],
                                weight="bold",
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    )
                    for n, d in agg.items()
                ],
                tight=True,
            )
        dlg = ft.AlertDialog(
            title=ft.Text("تفاصيل الطلبات", weight="bold"),
            content=content,
            bgcolor=THEME["card"],
            actions=[
                ft.ElevatedButton(
                    "إغلاق",
                    on_click=lambda e: page.close(dlg),
                    bgcolor=THEME["primary"],
                )
            ],
        )
        page.open(dlg)

    def confirm_delete_invoice(idx):
        def do_delete(e):
            db.delete_history_invoice(idx)
            page.close(dlg)
            load_history_data()
            page.open(
                ft.SnackBar(ft.Text("تم حذف الفاتورة بنجاح!"), bgcolor=THEME["success"])
            )

        dlg = ft.AlertDialog(
            title=ft.Text("تأكيد الحذف", color=THEME["danger"], weight="bold"),
            content=ft.Text("هل أنت متأكد من حذف الفاتورة؟"),
            bgcolor=THEME["card"],
            actions=[
                ft.ElevatedButton(
                    "حذف", on_click=do_delete, bgcolor=THEME["danger"], color="white"
                ),
                ft.OutlinedButton("إلغاء", on_click=lambda e: page.close(dlg)),
            ],
        )
        page.open(dlg)

    def build_cell(text, expand_val, weight=ft.FontWeight.NORMAL, color="white", size=13):
        return ft.Container(
            content=ft.Text(
                str(text),
                weight=weight,
                color=color,
                size=size,
                text_align=ft.TextAlign.CENTER,
                max_lines=2,
                overflow=ft.TextOverflow.CLIP,
            ),
            expand=expand_val,
            alignment=ft.alignment.center,
            padding=ft.padding.symmetric(horizontal=2),
        )

    def load_history_data():
        btn_filter_all.bgcolor = (
            THEME["primary"] if current_history_filter == "الكل" else THEME["panel"]
        )
        btn_filter_today.bgcolor = (
            THEME["primary"] if current_history_filter == "اليوم" else THEME["panel"]
        )
        btn_filter_yest.bgcolor = (
            THEME["primary"] if current_history_filter == "أمس" else THEME["panel"]
        )
        btn_filter_custom.bgcolor = (
            THEME["primary"] if current_history_filter == "مخصص" else THEME["panel"]
        )
        if current_history_filter == "مخصص" and custom_search_date:
            btn_filter_custom.text = custom_search_date

        history_list.controls.clear()
        history_list.controls.append(
            ft.Container(
                bgcolor=THEME["card"],
                padding=15,
                border_radius=8,
                border=ft.border.all(1, THEME["border"]),
                content=ft.Row(
                    [
                        build_cell("الرقم", 1, "bold", THEME["text_muted"]),
                        build_cell("البيان", 2, "bold", THEME["text_muted"]),
                        build_cell("النوع", 1, "bold", THEME["text_muted"]),
                        build_cell("البداية", 2, "bold", THEME["text_muted"]),
                        build_cell("النهاية", 2, "bold", THEME["text_muted"]),
                        build_cell("اللعب", 1, "bold", THEME["text_muted"]),
                        build_cell("الطلبات", 1, "bold", THEME["text_muted"]),
                        build_cell("الإجمالي", 1.5, "bold", THEME["primary"]),
                        build_cell("الكاشير", 1.5, "bold", THEME["text_muted"]),
                        build_cell("إجراءات", 1.5, "bold", THEME["text_muted"]),
                    ],
                    spacing=15,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
            )
        )

        total_rev = 0
        dev_rev = 0
        ord_rev = 0
        now = datetime.datetime.now()
        date_like = None
        if current_history_filter == "اليوم":
            date_like = now.strftime("%Y-%m-%d")
        elif current_history_filter == "أمس":
            date_like = (now - datetime.timedelta(days=1)).strftime("%Y-%m-%d")
        elif current_history_filter == "مخصص" and custom_search_date:
            date_like = custom_search_date

        try:
            rows = db.get_history_rows(date_like)
            if not rows:
                history_list.controls.append(
                    ft.Container(
                        padding=20,
                        content=ft.Text(
                            "لا توجد فواتير لهذه الفترة.",
                            text_align=ft.TextAlign.CENTER,
                            color=THEME["text_muted"],
                        ),
                    )
                )

            for r in rows:
                total_rev += r[7]
                dev_rev += r[5]
                ord_rev += r[6]
                start_str = str(r[3]).replace(" ", "\n", 1) if r[3] else ""
                end_str = str(r[4]).replace(" ", "\n", 1) if r[4] else ""
                history_list.controls.append(
                    ft.Container(
                        bgcolor=THEME["panel"],
                        padding=15,
                        border_radius=8,
                        content=ft.Row(
                            [
                                build_cell(r[0], 1),
                                build_cell(r[1], 2, "bold"),
                                build_cell(r[2], 1),
                                build_cell(start_str, 2, size=11),
                                build_cell(end_str, 2, size=11),
                                build_cell(r[5], 1),
                                build_cell(r[6], 1),
                                build_cell(r[7], 1.5, "bold", THEME["primary"]),
                                build_cell(r[9], 1.5),
                                ft.Container(
                                    content=ft.Row(
                                        [
                                            ft.IconButton(
                                                "info",
                                                icon_color=THEME["primary"],
                                                tooltip="تفاصيل الطلبات",
                                                on_click=lambda e, details=r[8]: show_invoice_details(
                                                    details
                                                ),
                                                icon_size=20,
                                            ),
                                            ft.IconButton(
                                                "delete",
                                                icon_color=THEME["danger"],
                                                tooltip="حذف",
                                                on_click=lambda e, idx=r[0]: confirm_delete_invoice(
                                                    idx
                                                ),
                                                icon_size=20,
                                            ),
                                        ],
                                        alignment=ft.MainAxisAlignment.CENTER,
                                        spacing=0,
                                    ),
                                    expand=1.5,
                                    alignment=ft.alignment.center,
                                ),
                            ],
                            spacing=15,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                    )
                )
            lbl_total_revenue.value = f"{math.ceil(total_rev)} EGP"
            lbl_devices_revenue.value = f"{math.ceil(dev_rev)} EGP"
            lbl_orders_revenue.value = f"{math.ceil(ord_rev)} EGP"
            page.update()
        except Exception:
            pass

    def export_history_to_excel(e=None, is_shift_close=False):
        try:
            names, rows = db.get_history_for_export(only_open=is_shift_close)
            if rows:
                filename = write_rows_to_csv(names, rows)
                if not is_shift_close:
                    page.open(
                        ft.SnackBar(
                            ft.Text(f"تم التصدير إلى: {filename}"),
                            bgcolor=THEME["success"],
                        )
                    )
        except Exception as ex:
            if not is_shift_close:
                page.open(
                    ft.SnackBar(
                        ft.Text(f"خطأ أثناء التصدير: {ex}"), bgcolor=THEME["danger"]
                    )
                )

    view = ft.Container(
        visible=False,
        expand=True,
        padding=32,
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.Row(
                            [
                                btn_filter_all,
                                btn_filter_today,
                                btn_filter_yest,
                                btn_filter_custom,
                            ]
                        ),
                        ft.Row(
                            [
                                btn_clear_history,
                                ft.ElevatedButton(
                                    "تصدير للإكسيل",
                                    icon="table_chart",
                                    on_click=export_history_to_excel,
                                    style=ft.ButtonStyle(
                                        bgcolor=THEME["success"],
                                        color="white",
                                        padding=15,
                                    ),
                                ),
                            ]
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Container(height=10),
                ft.Row(
                    [
                        ft.Container(
                            expand=True,
                            bgcolor=THEME["card"],
                            border=ft.border.all(1, THEME["success"]),
                            border_radius=12,
                            padding=20,
                            content=ft.Column(
                                [
                                    ft.Text(
                                        "إجمالي الإيرادات المفلترة",
                                        color=THEME["text_muted"],
                                    ),
                                    lbl_total_revenue,
                                ]
                            ),
                        ),
                        ft.Container(
                            expand=True,
                            bgcolor=THEME["card"],
                            border=ft.border.all(1, THEME["border"]),
                            border_radius=12,
                            padding=20,
                            content=ft.Column(
                                [
                                    ft.Text("إيرادات الأجهزة", color=THEME["text_muted"]),
                                    lbl_devices_revenue,
                                ]
                            ),
                        ),
                        ft.Container(
                            expand=True,
                            bgcolor=THEME["card"],
                            border=ft.border.all(1, THEME["border"]),
                            border_radius=12,
                            padding=20,
                            content=ft.Column(
                                [
                                    ft.Text("مبيعات الكافيتريا", color=THEME["text_muted"]),
                                    lbl_orders_revenue,
                                ]
                            ),
                        ),
                    ],
                    spacing=20,
                ),
                ft.Container(height=20),
                history_list,
            ]
        ),
    )

    return {
        "view": view,
        "load_data": load_history_data,
        "export_shift": lambda: export_history_to_excel(None, is_shift_close=True),
        "btn_clear_history": btn_clear_history,
    }
