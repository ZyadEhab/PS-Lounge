import glob
import os
import shutil
import sqlite3
import time
import flet as ft

from config import THEME, save_config
import database as db


def build_settings_view(
    page: ft.Page,
    app_config: dict,
    cards_registry: dict,
    on_apply_bg,
    on_refresh_all,
):
    users_list = ft.Column(scroll=ft.ScrollMode.AUTO, expand=True)
    devs_list = ft.Column(scroll=ft.ScrollMode.AUTO, expand=True)
    menu_items_list = ft.Column(scroll=ft.ScrollMode.AUTO, expand=True)

    def load_users_settings():
        users_list.controls.clear()
        for uid, un, role in db.get_users():
            btn_del = ft.IconButton(
                "delete",
                icon_color=THEME["danger"],
                on_click=lambda e, i=uid: del_user(i),
            )
            if un.lower() == "admin":
                btn_del.visible = False
            users_list.controls.append(
                ft.Container(
                    bgcolor=THEME["panel"],
                    padding=15,
                    border_radius=12,
                    content=ft.Row(
                        [
                            ft.Text(
                                f"{un} - ({role})",
                                size=18,
                                weight="bold",
                                color="white",
                            ),
                            btn_del,
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                )
            )
        page.update()

    def load_devs_settings():
        devs_list.controls.clear()
        for d_id, d_name, d_s, d_m in db.get_devices():
            btn_del = ft.IconButton(
                "delete",
                icon_color=THEME["danger"],
                on_click=lambda e, i=d_id: del_device(i),
            )
            devs_list.controls.append(
                ft.Container(
                    bgcolor=THEME["panel"],
                    padding=15,
                    border_radius=12,
                    content=ft.Row(
                        [
                            ft.Text(
                                f"{d_name} | فردي: {d_s} | زوجي: {d_m}",
                                size=18,
                                weight="bold",
                                color="white",
                            ),
                            btn_del,
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                )
            )
        page.update()

    def load_menu_settings():
        menu_items_list.controls.clear()
        for m_id, m_name, m_price, m_stock in db.get_menu_items():
            btn_del = ft.IconButton(
                "delete",
                icon_color=THEME["danger"],
                on_click=lambda e, i=m_id: del_menu(i),
            )
            menu_items_list.controls.append(
                ft.Container(
                    bgcolor=THEME["panel"],
                    padding=15,
                    border_radius=12,
                    content=ft.Row(
                        [
                            ft.Text(
                                f"{m_name} | {m_price} EGP | مخزون: {m_stock}",
                                size=18,
                                weight="bold",
                                color="white",
                            ),
                            btn_del,
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                )
            )
        page.update()

    def del_user(uid):
        db.delete_user_db(uid)
        load_users_settings()

    def del_device(did):
        dev_name = db.get_device_name_by_id(did)
        if not dev_name:
            return
        card = cards_registry.get(dev_name)
        if (card and card.state in ("RUNNING", "PAUSED")) or db.is_device_active_in_db(
            dev_name
        ):
            page.open(
                ft.SnackBar(
                    ft.Text("لا يمكن حذف جهاز عليه جلسة مفتوحة!"),
                    bgcolor=THEME["danger"],
                )
            )
            return
        db.delete_device_db(did)
        load_devs_settings()
        on_refresh_all()

    def del_menu(mid):
        db.delete_menu_item_db(mid)
        load_menu_settings()
        on_refresh_all()

    # --- تبويب الأجهزة ---
    in_dev_name = ft.TextField(
        label="اسم الجهاز", bgcolor=THEME["panel"], border_color="transparent", expand=True
    )
    in_dev_s = ft.TextField(
        label="سعر الفردي", bgcolor=THEME["panel"], border_color="transparent", expand=True
    )
    in_dev_m = ft.TextField(
        label="سعر الزوجي", bgcolor=THEME["panel"], border_color="transparent", expand=True
    )

    def add_device(e):
        name = (in_dev_name.value or "").strip()
        if not name or not in_dev_s.value or not in_dev_m.value:
            page.open(ft.SnackBar(ft.Text("أكمل البيانات!"), bgcolor=THEME["warning"]))
            return
        try:
            rate_s = float(in_dev_s.value)
            rate_m = float(in_dev_m.value)
        except ValueError:
            page.open(ft.SnackBar(ft.Text("أرقام فقط!"), bgcolor=THEME["danger"]))
            return
        if rate_s < 0 or rate_m < 0:
            page.open(
                ft.SnackBar(
                    ft.Text("الأسعار لا يمكن أن تكون سالبة!"), bgcolor=THEME["danger"]
                )
            )
            return
        if db.device_name_exists(name):
            page.open(
                ft.SnackBar(
                    ft.Text("يوجد جهاز بنفس الاسم بالفعل!"), bgcolor=THEME["warning"]
                )
            )
            return
        try:
            db.add_device_db(name, rate_s, rate_m)
        except sqlite3.IntegrityError:
            page.open(
                ft.SnackBar(
                    ft.Text("يوجد جهاز بنفس الاسم بالفعل!"), bgcolor=THEME["warning"]
                )
            )
            return

        in_dev_name.value = ""
        in_dev_s.value = ""
        in_dev_m.value = ""
        load_devs_settings()
        on_refresh_all()
        page.open(ft.SnackBar(ft.Text("تمت الإضافة!"), bgcolor=THEME["success"]))

    tab_devices = ft.Column(
        [
            ft.Container(
                content=ft.Row(
                    [
                        in_dev_name,
                        in_dev_s,
                        in_dev_m,
                        ft.ElevatedButton(
                            "إضافة جهاز",
                            on_click=add_device,
                            bgcolor=THEME["primary"],
                            color="white",
                            height=50,
                        ),
                    ]
                ),
                bgcolor=THEME["card"],
                padding=20,
                border_radius=16,
            ),
            devs_list,
        ]
    )

    # --- تبويب المنيو ---
    in_menu_name = ft.TextField(
        label="اسم الصنف", bgcolor=THEME["panel"], border_color="transparent", expand=True
    )
    in_menu_price = ft.TextField(
        label="السعر", bgcolor=THEME["panel"], border_color="transparent", expand=True
    )
    in_menu_stock = ft.TextField(
        label="المخزون", bgcolor=THEME["panel"], border_color="transparent", expand=True
    )

    def add_menu_item(e):
        name = (in_menu_name.value or "").strip()
        if not name or not in_menu_price.value or not in_menu_stock.value:
            page.open(ft.SnackBar(ft.Text("أكمل البيانات!"), bgcolor=THEME["warning"]))
            return
        try:
            price = float(in_menu_price.value)
            stock = int(in_menu_stock.value)
        except ValueError:
            page.open(ft.SnackBar(ft.Text("أرقام فقط!"), bgcolor=THEME["danger"]))
            return
        if price < 0 or stock < 0:
            page.open(
                ft.SnackBar(
                    ft.Text("السعر والمخزون لا يمكن أن يكونا سالبين!"),
                    bgcolor=THEME["danger"],
                )
            )
            return
        db.add_menu_item_db(name, price, stock)
        in_menu_name.value = ""
        in_menu_price.value = ""
        in_menu_stock.value = ""
        load_menu_settings()
        on_refresh_all()
        page.open(ft.SnackBar(ft.Text("تمت الإضافة!"), bgcolor=THEME["success"]))

    tab_menu = ft.Column(
        [
            ft.Container(
                content=ft.Row(
                    [
                        in_menu_name,
                        in_menu_price,
                        in_menu_stock,
                        ft.ElevatedButton(
                            "إضافة صنف",
                            on_click=add_menu_item,
                            bgcolor=THEME["primary"],
                            color="white",
                            height=50,
                        ),
                    ]
                ),
                bgcolor=THEME["card"],
                padding=20,
                border_radius=16,
            ),
            menu_items_list,
        ]
    )

    # --- تبويب الموظفين ---
    in_user_name = ft.TextField(
        label="اسم المستخدم",
        bgcolor=THEME["panel"],
        border_color="transparent",
        expand=True,
    )
    in_user_pass = ft.TextField(
        label="كلمة المرور",
        bgcolor=THEME["panel"],
        border_color="transparent",
        expand=True,
    )
    in_user_role = ft.Dropdown(
        options=[ft.dropdown.Option("Cashier"), ft.dropdown.Option("Admin")],
        value="Cashier",
        bgcolor=THEME["panel"],
        border_color="transparent",
        expand=True,
    )

    def add_user(e):
        username = (in_user_name.value or "").strip()
        password = (in_user_pass.value or "").strip()
        if not username or not password:
            page.open(ft.SnackBar(ft.Text("أكمل البيانات!"), bgcolor=THEME["warning"]))
            return
        try:
            db.add_user_db(username, password, in_user_role.value)
        except sqlite3.IntegrityError:
            page.open(
                ft.SnackBar(
                    ft.Text("اسم المستخدم موجود بالفعل!"), bgcolor=THEME["warning"]
                )
            )
            return
        in_user_name.value = ""
        in_user_pass.value = ""
        load_users_settings()
        page.open(ft.SnackBar(ft.Text("تمت الإضافة!"), bgcolor=THEME["success"]))

    tab_users = ft.Column(
        [
            ft.Container(
                content=ft.Row(
                    [
                        in_user_name,
                        in_user_pass,
                        in_user_role,
                        ft.ElevatedButton(
                            "إضافة موظف",
                            on_click=add_user,
                            bgcolor=THEME["primary"],
                            color="white",
                            height=50,
                        ),
                    ]
                ),
                bgcolor=THEME["card"],
                padding=20,
                border_radius=16,
            ),
            users_list,
        ]
    )

    # --- تبويب المظهر ---
    lbl_bg_path = ft.Text(
        f"الصورة الحالية: {app_config.get('bg_path', 'بدون خلفية')}",
        color=THEME["text_muted"],
    )
    slider_opacity = ft.Slider(
        min=0,
        max=100,
        divisions=100,
        value=int(app_config.get("bg_opacity", 0.15) * 100),
        label="{value}%",
    )

    def on_bg_picked(e: ft.FilePickerResultEvent):
        if e.files and len(e.files) > 0:
            picked_path = e.files[0].path
            ext = os.path.splitext(picked_path)[1]
            local_path = f"custom_bg_{int(time.time())}{ext}"
            try:
                for old_bg in glob.glob("custom_bg_*.*"):
                    try:
                        os.remove(old_bg)
                    except Exception:
                        pass
                shutil.copy(picked_path, local_path)
                app_config["bg_path"] = local_path
                lbl_bg_path.value = f"الصورة الحالية: {local_path}"
                save_config(app_config)
                on_apply_bg()
                page.open(
                    ft.SnackBar(
                        ft.Text("تم تغيير الخلفية بنجاح!"), bgcolor=THEME["success"]
                    )
                )
            except Exception as ex:
                page.open(
                    ft.SnackBar(
                        ft.Text(f"خطأ أثناء الحفظ: {ex}"), bgcolor=THEME["danger"]
                    )
                )
        page.update()

    file_picker = ft.FilePicker(on_result=on_bg_picked)
    page.overlay.append(file_picker)

    def change_opacity(e):
        app_config["bg_opacity"] = slider_opacity.value / 100.0
        save_config(app_config)
        on_apply_bg()

    slider_opacity.on_change = change_opacity

    def remove_bg(e):
        app_config["bg_path"] = ""
        lbl_bg_path.value = "الصورة الحالية: بدون خلفية"
        save_config(app_config)
        on_apply_bg()
        for old_bg in glob.glob("custom_bg_*.*"):
            try:
                os.remove(old_bg)
            except Exception:
                pass
        page.update()

    tab_appearance = ft.Column(
        [
            ft.Container(
                bgcolor=THEME["card"],
                padding=20,
                border_radius=16,
                content=ft.Column(
                    [
                        ft.Text(
                            "تخصيص خلفية البرنامج",
                            size=20,
                            weight="bold",
                            color="white",
                        ),
                        ft.Container(height=10),
                        ft.Row(
                            [
                                ft.ElevatedButton(
                                    "اختيار صورة",
                                    icon="image",
                                    on_click=lambda _: file_picker.pick_files(
                                        allow_multiple=False,
                                        allowed_extensions=["png", "jpg", "jpeg"],
                                    ),
                                    bgcolor=THEME["primary"],
                                    color="white",
                                ),
                                ft.ElevatedButton(
                                    "إزالة الخلفية",
                                    icon="delete",
                                    on_click=remove_bg,
                                    style=ft.ButtonStyle(
                                        bgcolor=THEME["danger"], color="white"
                                    ),
                                ),
                            ]
                        ),
                        ft.Container(height=5),
                        lbl_bg_path,
                        ft.Divider(color=THEME["border"]),
                        ft.Text(
                            "شفافية الخلفية (اسحب للتعديل الفوري):", color="white"
                        ),
                        slider_opacity,
                    ]
                ),
            )
        ]
    )

    view = ft.Container(
        visible=False,
        expand=True,
        padding=32,
        content=ft.Column(
            [
                ft.Text("إعدادات النظام", size=32, weight="bold", color="white"),
                ft.Container(height=24),
                ft.Tabs(
                    selected_index=0,
                    expand=True,
                    tabs=[
                        ft.Tab(text="إدارة الأجهزة", content=tab_devices),
                        ft.Tab(text="إدارة المنيو", content=tab_menu),
                        ft.Tab(text="إدارة الموظفين", content=tab_users),
                        ft.Tab(text="المظهر", content=tab_appearance),
                    ],
                ),
            ]
        ),
    )

    def load_all():
        load_users_settings()
        load_devs_settings()
        load_menu_settings()

    return {
        "view": view,
        "load_all": load_all,
    }
