import flet as ft

from config import THEME
import database as db
from utils import get_current_time_str, session_get


def build_expenses_view(page: ft.Page):
    expenses_list = ft.ListView(expand=True, spacing=10)
    lbl_total_expenses = ft.Text("0 EGP", size=28, weight="bold", color=THEME["danger"])

    def del_expense(idx):
        db.delete_expense_db(idx)
        load_expenses_data()
        page.open(ft.SnackBar(ft.Text("تم حذف المصروف."), bgcolor=THEME["warning"]))

    def load_expenses_data():
        expenses_list.controls.clear()
        total_exp = 0
        try:
            for r in db.get_open_expenses():
                total_exp += r[2]
                expenses_list.controls.append(
                    ft.Container(
                        bgcolor=THEME["panel"],
                        padding=15,
                        border_radius=8,
                        content=ft.Row(
                            [
                                ft.Text(r[1], expand=2, weight="bold", color="white"),
                                ft.Text(
                                    f"{r[2]} EGP",
                                    expand=1,
                                    weight="bold",
                                    color=THEME["danger"],
                                ),
                                ft.Text(
                                    r[3], expand=1, color=THEME["text_muted"], size=12
                                ),
                                ft.Text(r[4], expand=1, color=THEME["text_muted"]),
                                ft.IconButton(
                                    "delete",
                                    icon_color=THEME["danger"],
                                    tooltip="حذف",
                                    on_click=lambda e, idx=r[0]: del_expense(idx),
                                ),
                            ]
                        ),
                    )
                )
            lbl_total_expenses.value = f"{total_exp} EGP"
            page.update()
        except Exception:
            pass

    in_exp_desc = ft.TextField(
        label="بيان المصروف (مثال: نظافة، بضاعة)",
        bgcolor=THEME["panel"],
        border_color="transparent",
        expand=2,
    )
    in_exp_amt = ft.TextField(
        label="المبلغ",
        keyboard_type=ft.KeyboardType.NUMBER,
        bgcolor=THEME["panel"],
        border_color="transparent",
        expand=1,
    )

    def add_expense(e):
        desc = (in_exp_desc.value or "").strip()
        if not desc or not in_exp_amt.value:
            page.open(
                ft.SnackBar(
                    ft.Text("أدخل تفاصيل المصروف!"), bgcolor=THEME["warning"]
                )
            )
            return
        try:
            amt = float(in_exp_amt.value)
        except ValueError:
            page.open(
                ft.SnackBar(
                    ft.Text("المبلغ يجب أن يكون رقماً!"), bgcolor=THEME["danger"]
                )
            )
            return
        if amt <= 0:
            page.open(
                ft.SnackBar(
                    ft.Text("المبلغ يجب أن يكون أكبر من صفر!"),
                    bgcolor=THEME["danger"],
                )
            )
            return

        username = session_get(page, "username") or "System"
        db.add_expense_db(desc, amt, get_current_time_str(), username)
        in_exp_desc.value = ""
        in_exp_amt.value = ""
        load_expenses_data()
        page.open(
            ft.SnackBar(
                ft.Text("تم تسجيل المصروف بنجاح!"), bgcolor=THEME["success"]
            )
        )

    view = ft.Container(
        visible=False,
        expand=True,
        padding=32,
        content=ft.Column(
            [
                ft.Text(
                    "المصروفات اليومية (الخوارج)",
                    size=32,
                    weight="bold",
                    color="white",
                ),
                ft.Container(height=10),
                ft.Container(
                    bgcolor=THEME["card"],
                    padding=20,
                    border_radius=12,
                    content=ft.Row(
                        [
                            in_exp_desc,
                            in_exp_amt,
                            ft.ElevatedButton(
                                "تسجيل المصروف",
                                icon="add",
                                on_click=add_expense,
                                style=ft.ButtonStyle(
                                    bgcolor=THEME["danger"], color="white", padding=20
                                ),
                            ),
                        ]
                    ),
                ),
                ft.Container(height=20),
                ft.Row(
                    [
                        ft.Text(
                            "إجمالي مصروفات الشيفت الحالي:", size=20, color="white"
                        ),
                        lbl_total_expenses,
                    ]
                ),
                ft.Divider(color=THEME["border"]),
                expenses_list,
            ]
        ),
    )

    return {
        "view": view,
        "load_data": load_expenses_data,
    }
