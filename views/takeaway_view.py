import flet as ft

from config import THEME
import database as db
from utils import get_current_time_str, session_get


def build_takeaway_view(page: ft.Page):
    takeaway_orders = []
    cart_list = ft.Column(spacing=10, scroll=ft.ScrollMode.AUTO, expand=True)
    lbl_takeaway_total = ft.Text(
        "الإجمالي: 0 EGP", size=28, weight="bold", color=THEME["success"]
    )
    menu_grid = ft.Row(wrap=True, spacing=16, run_spacing=16)

    def remove_one_from_cart(item_id, item_name):
        db.increment_stock(item_id, 1)
        for i, itm in enumerate(takeaway_orders):
            if itm.get("id") == item_id or itm.get("name") == item_name:
                takeaway_orders.pop(i)
                break
        refresh_cart()
        build_takeaway_menu()

    def refresh_cart():
        cart_list.controls.clear()
        total = 0
        counts = {}
        for item in takeaway_orders:
            n = item["name"]
            if n in counts:
                counts[n]["qty"] += 1
                counts[n]["total"] += item["price"]
            else:
                counts[n] = {
                    "id": item["id"],
                    "price": item["price"],
                    "qty": 1,
                    "total": item["price"],
                }

        for n, d in counts.items():
            total += d["total"]
            iid = d["id"]
            cart_list.controls.append(
                ft.Container(
                    bgcolor=THEME["panel"],
                    padding=12,
                    border_radius=12,
                    content=ft.Row(
                        [
                            ft.Text(f"{n} (x{d['qty']})", weight="bold", size=16, color="white"),
                            ft.Row(
                                [
                                    ft.Text(
                                        f"{d['total']} EGP",
                                        color=THEME["primary"],
                                        weight="bold",
                                        size=16,
                                    ),
                                    ft.IconButton(
                                        icon="remove_circle_outline",
                                        icon_color=THEME["warning"],
                                        icon_size=22,
                                        tooltip="إنقاص 1",
                                        on_click=lambda e, i=iid, name=n: remove_one_from_cart(
                                            i, name
                                        ),
                                    ),
                                ],
                                spacing=5,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                )
            )
        lbl_takeaway_total.value = f"الإجمالي: {total} EGP"
        page.update()

    def add_to_cart(item):
        if item[3] <= 0:
            page.open(
                ft.SnackBar(
                    ft.Text("هذا الصنف نفذ من المخزون!"), bgcolor=THEME["danger"]
                )
            )
            return
        if not db.decrement_stock_atomic(item[0]):
            build_takeaway_menu()
            page.open(
                ft.SnackBar(
                    ft.Text("هذا الصنف نفذ من المخزون!"), bgcolor=THEME["danger"]
                )
            )
            return
        takeaway_orders.append({"id": item[0], "name": item[1], "price": item[2]})
        refresh_cart()
        build_takeaway_menu()

    def cancel_takeaway(e):
        if not takeaway_orders:
            return
        db.restore_inventory_bulk(takeaway_orders)
        takeaway_orders.clear()
        refresh_cart()
        build_takeaway_menu()
        page.open(
            ft.SnackBar(
                ft.Text("تم إفراغ السلة واسترجاع المخزون."),
                bgcolor=THEME["warning"],
            )
        )

    def confirm_takeaway(e):
        if not takeaway_orders:
            return
        try:
            total = sum(i["price"] for i in takeaway_orders)
            now_str = get_current_time_str()
            counts = {}
            for item in takeaway_orders:
                n = item["name"]
                if n in counts:
                    counts[n]["qty"] += 1
                    counts[n]["total"] += item["price"]
                else:
                    counts[n] = {"qty": 1, "total": item["price"]}

            receipt_items = [
                ft.Row(
                    [
                        ft.Text(f"{n} (x{d['qty']})", size=14, color="black", weight="bold"),
                        ft.Text(f"{d['total']} EGP", size=14, color="black", weight="bold"),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                )
                for n, d in counts.items()
            ]
            receipt_card = ft.Container(
                width=320,
                bgcolor="#FDFDFD",
                border_radius=8,
                padding=20,
                border=ft.border.all(1, "#E0E0E0"),
                content=ft.Column(
                    [
                        ft.Text(
                            "PS LOUNGE",
                            size=28,
                            weight="bold",
                            color="black",
                            text_align=ft.TextAlign.CENTER,
                        ),
                        ft.Text(
                            "فاتورة مبيعات - كافيتريا",
                            size=14,
                            color="#555555",
                            text_align=ft.TextAlign.CENTER,
                        ),
                        ft.Text(
                            now_str,
                            size=12,
                            color="#888888",
                            text_align=ft.TextAlign.CENTER,
                        ),
                        ft.Text(
                            "- - - - - - - - - - - - - - - - - -",
                            color="grey",
                            text_align=ft.TextAlign.CENTER,
                        ),
                        *receipt_items,
                        ft.Text(
                            "- - - - - - - - - - - - - - - - - -",
                            color="grey",
                            text_align=ft.TextAlign.CENTER,
                        ),
                        ft.Row(
                            [
                                ft.Text("الإجمالي:", size=20, weight="bold", color="black"),
                                ft.Text(f"{total} EGP", size=20, weight="bold", color="black"),
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        ),
                        ft.Container(height=10),
                        ft.Text(
                            "شكراً لزيارتكم!",
                            size=16,
                            weight="bold",
                            color="black",
                            text_align=ft.TextAlign.CENTER,
                        ),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    tight=True,
                ),
            )

            def handle_confirm_payment(ev):
                username = session_get(page, "username") or "System"
                db.record_session_history(
                    device_name="مبيعات كافيتريا",
                    play_mode="Takeaway",
                    start_time=now_str,
                    end_time=now_str,
                    duration="0h 0m",
                    device_cost=0.0,
                    orders_cost=total,
                    total_cost=total,
                    orders_list=takeaway_orders,
                    single_cost=0.0,
                    multi_cost=0.0,
                    username=username,
                )
                page.close(dlg_receipt)
                takeaway_orders.clear()
                refresh_cart()
                build_takeaway_menu()
                page.open(
                    ft.SnackBar(
                        ft.Text("تم تأكيد الدفع وحفظ الفاتورة بنجاح!"),
                        bgcolor=THEME["success"],
                    )
                )

            dlg_receipt = ft.AlertDialog(
                modal=True,
                content=receipt_card,
                content_padding=0,
                bgcolor="transparent",
                actions=[
                    ft.ElevatedButton(
                        "تأكيد الدفع",
                        icon="check_circle",
                        bgcolor=THEME["success"],
                        color="white",
                        on_click=handle_confirm_payment,
                    ),
                    ft.OutlinedButton(
                        "تعديل",
                        icon="edit",
                        on_click=lambda ev: page.close(dlg_receipt),
                        style=ft.ButtonStyle(color=THEME["primary"], bgcolor="white"),
                    ),
                ],
                actions_alignment=ft.MainAxisAlignment.CENTER,
            )
            page.open(dlg_receipt)
        except Exception as ex:
            page.open(ft.SnackBar(ft.Text(f"حدث خطأ: {ex}"), bgcolor=THEME["danger"]))

    def build_takeaway_menu():
        menu_grid.controls.clear()

        def on_item_hover(e):
            is_hov = e.data == "true"
            e.control.scale = 1.05 if is_hov else 1.0
            e.control.border = ft.border.all(
                1.5, "#00D2FF" if is_hov else THEME["border"]
            )
            e.control.shadow = (
                ft.BoxShadow(
                    spread_radius=1,
                    blur_radius=18,
                    color="#3300D2FF",
                    offset=ft.Offset(0, 4),
                )
                if is_hov
                else None
            )
            e.control.update()

        for itm in db.get_menu_items():
            stock = itm[3]
            stock_col = (
                THEME["danger"]
                if stock <= 0
                else (THEME["warning"] if stock < 5 else THEME["text_muted"])
            )
            menu_grid.controls.append(
                ft.Container(
                    width=160,
                    bgcolor=THEME["card"],
                    border_radius=16,
                    padding=16,
                    border=ft.border.all(1, THEME["border"]),
                    scale=1.0,
                    animate_scale=ft.Animation(180, ft.AnimationCurve.DECELERATE),
                    on_hover=on_item_hover,
                    content=ft.Column(
                        [
                            ft.Text(
                                itm[1],
                                weight="bold",
                                size=18,
                                color="white",
                                text_align=ft.TextAlign.CENTER,
                            ),
                            ft.Text(
                                f"{itm[2]} EGP",
                                color=THEME["primary"],
                                size=16,
                                weight="bold",
                                text_align=ft.TextAlign.CENTER,
                            ),
                            ft.Text(
                                f"متاح: {stock}",
                                color=stock_col,
                                size=13,
                                weight="bold",
                                text_align=ft.TextAlign.CENTER,
                            ),
                            ft.Container(height=5),
                            ft.ElevatedButton(
                                "إضافة",
                                icon="add_shopping_cart",
                                on_click=lambda e, i=itm: add_to_cart(i),
                                style=ft.ButtonStyle(
                                    bgcolor=THEME["panel"], color=THEME["success"]
                                ),
                                disabled=(stock <= 0),
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.CENTER,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                )
            )
        page.update()

    view = ft.Container(
        expand=True,
        padding=32,
        visible=False,
        content=ft.Row(
            [
                ft.Container(
                    width=380,
                    bgcolor=THEME["card"],
                    border_radius=20,
                    padding=24,
                    border=ft.border.all(1, THEME["border"]),
                    content=ft.Column(
                        [
                            ft.Text(
                                "الفاتورة الحالية",
                                size=24,
                                weight="bold",
                                color=THEME["warning"],
                            ),
                            ft.Divider(color=THEME["border"]),
                            cart_list,
                            ft.Divider(color=THEME["border"]),
                            lbl_takeaway_total,
                            ft.Container(height=10),
                            ft.Row(
                                [
                                    ft.ElevatedButton(
                                        "إنهاء المعاملة",
                                        icon="receipt",
                                        on_click=confirm_takeaway,
                                        style=ft.ButtonStyle(
                                            bgcolor=THEME["primary"],
                                            color="white",
                                            padding=20,
                                            shape=ft.RoundedRectangleBorder(radius=12),
                                        ),
                                        expand=True,
                                    ),
                                    ft.IconButton(
                                        icon="delete",
                                        icon_color=THEME["danger"],
                                        tooltip="إفراغ السلة",
                                        on_click=cancel_takeaway,
                                    ),
                                ]
                            ),
                        ]
                    ),
                ),
                ft.Container(width=24),
                ft.Container(
                    expand=True,
                    content=ft.Column(
                        [
                            ft.Text("المنيو المباشر", size=32, weight="bold", color="white"),
                            ft.Container(height=14),
                            ft.Column(
                                [ft.Container(content=menu_grid, padding=10)],
                                scroll=ft.ScrollMode.AUTO,
                                expand=True,
                            ),
                        ]
                    ),
                ),
            ]
        ),
    )

    return {
        "view": view,
        "refresh_menu": build_takeaway_menu,
    }
