import asyncio
import json
import math
import time
import flet as ft

from config import THEME
import database as db
from utils import get_current_time_str, session_get


class DeviceCard(ft.Container):
    def __init__(
        self,
        device_id,
        name,
        rate_single,
        rate_multi,
        cards_registry,
        on_refresh_menu=None,
        on_update_badges=None,
    ):
        super().__init__(col={"xs": 12, "sm": 6, "md": 6, "lg": 4, "xl": 3})
        self.device_id = device_id
        self.name = name
        self.rate_single = rate_single
        self.rate_multi = rate_multi
        self.cards_registry = cards_registry
        self.on_refresh_menu = on_refresh_menu
        self.on_update_badges = on_update_badges

        self.state = "IDLE"
        self.current_mode = "Single"
        self.current_rate = rate_single
        self.chunk_start = 0.0
        self.accumulated = 0.0
        self.cost_single = 0.0
        self.cost_multi = 0.0
        self.orders_total = 0.0
        self.orders_list = []
        self.time_limit = 0.0
        self.session_start_str = ""

        self.bgcolor = THEME["card"]
        self.border_radius = 16
        self.border = ft.border.all(1, THEME["border"])
        self.padding = 16
        self.shadow = ft.BoxShadow(
            spread_radius=0,
            blur_radius=20,
            color="#4D000000",
            offset=ft.Offset(0, 8),
        )

        # إعدادات حركة الماوس (Hover Animation)
        self.scale = 1.0
        self.animate_scale = ft.Animation(200, ft.AnimationCurve.DECELERATE)
        self.on_hover = self.on_card_hover

        self.build_ui()
        self.cards_registry[self.name] = self

    def on_card_hover(self, e):
        is_hovered = e.data == "true"
        self.scale = 1.01 if is_hovered else 1.0

        if self.state == "IDLE":
            if is_hovered:
                self.border = ft.border.all(1.5, "#00D2FF")
                self.shadow = ft.BoxShadow(
                    spread_radius=1,
                    blur_radius=22,
                    color="#3300D2FF",
                    offset=ft.Offset(0, 8),
                )
            else:
                self.border = ft.border.all(1, THEME["border"])
                self.shadow = ft.BoxShadow(
                    spread_radius=0,
                    blur_radius=20,
                    color="#4D000000",
                    offset=ft.Offset(0, 8),
                )
        self.update_safely()

    def build_ui(self):
        self.lbl_name = ft.Text(
            self.name, size=20, weight=ft.FontWeight.BOLD, color=THEME["text_main"]
        )
        self.lbl_status = ft.Text(
            "IDLE", size=12, weight=ft.FontWeight.BOLD, color=THEME["text_muted"]
        )
        self.status_dot = ft.Container(
            width=10,
            height=10,
            border_radius=5,
            bgcolor=THEME["text_muted"],
            animate_opacity=300,
        )
        self.status_panel = ft.Container(
            content=ft.Row(
                [self.status_dot, self.lbl_status],
                spacing=6,
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            bgcolor=THEME["panel"],
            padding=ft.padding.symmetric(horizontal=12, vertical=6),
            border_radius=8,
        )

        self.btn_transfer = ft.IconButton(
            "swap_horiz",
            tooltip="نقل الجهاز",
            on_click=self.transfer_session,
            icon_color=THEME["text_main"],
            visible=False,
        )

        self.lbl_timer = ft.Text(
            "00:00:00",
            size=36,
            weight=ft.FontWeight.BOLD,
            font_family="Consolas",
            color=THEME["text_main"],
        )
        self.lbl_limit = ft.Text(
            "",
            size=12,
            weight=ft.FontWeight.BOLD,
            font_family="Consolas",
            color=THEME["warning"],
        )
        self.progress_bar = ft.ProgressBar(
            value=0, color=THEME["warning"], bgcolor=THEME["panel"], visible=False
        )
        self.seg_single = ft.ElevatedButton(
            "Single",
            on_click=lambda e: self.switch_mode("Single"),
            style=self.get_seg_style(True),
        )
        self.seg_multi = ft.ElevatedButton(
            "Multi",
            on_click=lambda e: self.switch_mode("Multi"),
            style=self.get_seg_style(False),
        )
        self.chip_s = self.create_chip("فردي: 0")
        self.chip_m = self.create_chip("زوجي: 0")
        self.chip_o = self.create_chip("طلبات: 0")
        self.lbl_total = ft.Text(
            "الإجمالي: 0 EGP",
            size=24,
            weight=ft.FontWeight.BOLD,
            color=THEME["primary"],
        )
        self.btn_limit = ft.OutlinedButton(
            "الوقت",
            icon="access_time",
            on_click=self.open_time_limit_dialog,
            expand=True,
            style=ft.ButtonStyle(
                color=THEME["text_main"], shape=ft.RoundedRectangleBorder(radius=8)
            ),
        )
        self.btn_order = ft.OutlinedButton(
            "الطلبات",
            icon="fastfood",
            on_click=self.open_order_window,
            expand=True,
            style=ft.ButtonStyle(
                color=THEME["text_main"], shape=ft.RoundedRectangleBorder(radius=8)
            ),
        )
        self.btn_start = ft.ElevatedButton(
            "بدء الجلسة",
            icon="play_arrow",
            on_click=self.start_session,
            height=44,
            expand=True,
            style=ft.ButtonStyle(
                bgcolor=THEME["primary"],
                color="white",
                shape=ft.RoundedRectangleBorder(radius=12),
            ),
        )
        self.btn_pause = ft.OutlinedButton(
            "إيقاف",
            icon="pause",
            on_click=self.pause_session,
            height=44,
            expand=True,
            style=ft.ButtonStyle(
                color=THEME["warning"],
                side=ft.BorderSide(1, THEME["warning"]),
                shape=ft.RoundedRectangleBorder(radius=12),
            ),
        )
        self.btn_stop = ft.OutlinedButton(
            "إنهاء",
            icon="stop",
            on_click=self.stop_session,
            height=44,
            expand=True,
            style=ft.ButtonStyle(
                color=THEME["danger"],
                bgcolor="#361518",
                side=ft.BorderSide(1, THEME["danger"]),
                shape=ft.RoundedRectangleBorder(radius=12),
            ),
        )
        self.controls_row = ft.Row(
            [self.btn_start], alignment=ft.MainAxisAlignment.CENTER
        )

        self.content = ft.Column(
            controls=[
                ft.Row(
                    [
                        self.lbl_name,
                        ft.Row([self.btn_transfer, self.status_panel], spacing=5),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Container(
                    content=ft.Column(
                        [self.lbl_timer, self.progress_bar, self.lbl_limit],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    alignment=ft.alignment.center,
                    padding=ft.padding.only(top=10, bottom=5),
                ),
                ft.Row(
                    [self.seg_single, self.seg_multi],
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
                ft.Container(
                    content=ft.Row(
                        [self.chip_s, self.chip_m, self.chip_o],
                        alignment=ft.MainAxisAlignment.CENTER,
                    ),
                    padding=ft.padding.symmetric(vertical=15),
                ),
                ft.Container(content=self.lbl_total, alignment=ft.alignment.center),
                ft.Row(
                    [self.btn_order, self.btn_limit],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Container(
                    content=self.controls_row, padding=ft.padding.only(top=15)
                ),
            ]
        )

    def create_chip(self, text):
        return ft.Container(
            content=ft.Text(
                text, size=11, weight=ft.FontWeight.BOLD, color=THEME["text_muted"]
            ),
            bgcolor=THEME["panel"],
            border=ft.border.all(1, THEME["border"]),
            padding=ft.padding.symmetric(horizontal=8, vertical=4),
            border_radius=8,
        )

    def get_seg_style(self, is_active):
        return ft.ButtonStyle(
            bgcolor=THEME["primary"] if is_active else THEME["panel"],
            color="white" if is_active else THEME["text_muted"],
            shape=ft.RoundedRectangleBorder(radius=8),
            elevation=0,
        )

    def update_safely(self):
        try:
            if self.page:
                self.update()
        except Exception:
            pass

    def _notify_menu_refresh(self):
        if self.on_refresh_menu:
            self.on_refresh_menu()

    def _notify_badges_update(self):
        if self.on_update_badges:
            self.on_update_badges()

    def save_state(self):
        if self.state == "IDLE":
            return
        db.save_active_session(
            device_name=self.name,
            play_mode=self.current_mode,
            session_start_str=self.session_start_str,
            accumulated_time=self.accumulated,
            cost_single=self.cost_single,
            cost_multi=self.cost_multi,
            orders_list=self.orders_list,
            time_limit=self.time_limit,
            state=self.state,
            current_rate=self.current_rate,
        )

    def clear_state(self):
        db.clear_active_session(self.name)

    def restore_from_row(self, row):
        (
            _device_name,
            play_mode,
            start_str,
            acc_time,
            c_single,
            c_multi,
            orders_json,
            t_limit,
            saved_state,
            saved_rate,
            last_sync,
        ) = row
        self.current_mode = play_mode or "Single"
        self.session_start_str = start_str or get_current_time_str()
        self.accumulated = float(acc_time or 0.0)
        self.cost_single = float(c_single or 0.0)
        self.cost_multi = float(c_multi or 0.0)
        self.time_limit = float(t_limit or 0.0)
        self.current_rate = float(
            saved_rate
            or (self.rate_single if self.current_mode == "Single" else self.rate_multi)
        )
        try:
            self.orders_list = json.loads(orders_json) if orders_json else []
        except Exception:
            self.orders_list = []
        self.orders_total = sum(
            float(itm.get("price", 0.0)) for itm in self.orders_list
        )
        self.seg_single.style = self.get_seg_style(self.current_mode == "Single")
        self.seg_multi.style = self.get_seg_style(self.current_mode == "Multi")

        if saved_state == "RUNNING" and last_sync:
            elapsed = max(0.0, time.time() - float(last_sync))
            if elapsed > 0:
                extra_cost = (elapsed / 3600.0) * self.current_rate
                self.accumulated += elapsed
                if self.current_mode == "Single":
                    self.cost_single += extra_cost
                else:
                    self.cost_multi += extra_cost

        self._refresh_limit_label()

        self.state = saved_state if saved_state in ("RUNNING", "PAUSED") else "PAUSED"
        if self.state == "RUNNING":
            self.chunk_start = time.monotonic()
            self.save_state()
        self.update_display()
        self.update_ui_layout()
        if self.state == "RUNNING" and self.page:
            self.page.run_task(self.timer_loop)
            self.page.run_task(self.pulse_loop)

    def _refresh_limit_label(self):
        if self.time_limit > 0:
            h, r = divmod(self.time_limit, 3600)
            m, s = divmod(r, 60)
            self.lbl_limit.value = f"وقت محدد: {int(h):02}:{int(m):02}:{int(s):02}"
            self.progress_bar.visible = True
        else:
            self.lbl_limit.value = ""
            self.progress_bar.visible = False

    def switch_mode(self, mode):
        if self.state == "RUNNING":
            self.sync_chunk()
        self.current_mode = mode
        self.current_rate = self.rate_single if mode == "Single" else self.rate_multi
        self.seg_single.style = self.get_seg_style(mode == "Single")
        self.seg_multi.style = self.get_seg_style(mode == "Multi")
        if self.state != "IDLE":
            self.save_state()
        self.update_display()
        self.update_safely()

    def sync_chunk(self):
        if self.state == "RUNNING":
            now = time.monotonic()
            chunk = now - self.chunk_start
            if chunk > 0:
                cost = (chunk / 3600.0) * self.current_rate
                self.accumulated += chunk
                if self.current_mode == "Single":
                    self.cost_single += cost
                else:
                    self.cost_multi += cost
            self.chunk_start = now

    def start_session(self, e=None):
        if self.state == "IDLE":
            self.accumulated = 0.0
            self.cost_single = 0.0
            self.cost_multi = 0.0
            self.orders_total = 0.0
            self.orders_list = []
            self.session_start_str = get_current_time_str()
        self.state = "RUNNING"
        self.chunk_start = time.monotonic()
        self.save_state()
        self.update_ui_layout()
        self.page.run_task(self.timer_loop)
        self.page.run_task(self.pulse_loop)

    def pause_session(self, e=None):
        if self.state == "RUNNING":
            self.sync_chunk()
        self.state = "PAUSED"
        self.save_state()
        self.update_ui_layout()
        self.update_display()

    def stop_session(self, e=None):
        if self.state == "IDLE":
            return
        if self.state == "RUNNING":
            self.sync_chunk()

        # إبقاء الجهاز PAUSED لحين تأكيد الدفع أو الإلغاء أو الرجوع للجلسة
        self.state = "PAUSED"
        self.save_state()
        self.update_display()
        self.update_ui_layout()

        captured_time = self.accumulated
        captured_orders = list(self.orders_list)
        final_s = math.ceil(self.cost_single)
        final_m = math.ceil(self.cost_multi)

        if final_s == 0 and final_m == 0 and captured_time > 0:
            total_time_cost = (captured_time / 3600.0) * self.current_rate
            if self.current_mode == "Single":
                final_s = math.ceil(total_time_cost) if math.ceil(total_time_cost) > 0 else 1
            else:
                final_m = math.ceil(total_time_cost) if math.ceil(total_time_cost) > 0 else 1

        final_time_cost = final_s + final_m
        final_orders_cost = self.orders_total
        final_total = final_time_cost + final_orders_cost

        if final_total == 0:
            self.restore_device_inventory(captured_orders)
            self.clear_state()
            self.reset_card()
            return

        def handle_confirm(ev):
            try:
                username = session_get(self.page, "username") or "System"
                if final_s > 0 and final_m > 0:
                    mode_str = "مختلط"
                elif final_s > 0:
                    mode_str = "فردي"
                elif final_m > 0:
                    mode_str = "زوجي"
                else:
                    mode_str = "طلبات فقط"
                h, r = divmod(captured_time, 3600)
                m, _ = divmod(r, 60)
                dur_str = f"{int(h)}h {int(m)}m"
                db.record_session_history(
                    device_name=self.name,
                    play_mode=mode_str,
                    start_time=self.session_start_str,
                    end_time=get_current_time_str(),
                    duration=dur_str,
                    device_cost=final_time_cost,
                    orders_cost=final_orders_cost,
                    total_cost=final_total,
                    orders_list=captured_orders,
                    single_cost=final_s,
                    multi_cost=final_m,
                    username=username,
                )
                self.clear_state()
                self.reset_card()
                self.page.close(dlg)
                self._notify_menu_refresh()
                self.page.open(
                    ft.SnackBar(ft.Text("تم تسجيل الجلسة بنجاح!"), bgcolor=THEME["success"])
                )
            except Exception as ex:
                self.page.open(
                    ft.SnackBar(ft.Text(f"خطأ في الحفظ: {ex}"), bgcolor=THEME["danger"])
                )

        def handle_cancel(ev):
            self.restore_device_inventory(captured_orders)
            self.clear_state()
            self.reset_card()
            self.page.close(dlg)
            self.page.open(
                ft.SnackBar(
                    ft.Text("تم إلغاء الفاتورة واسترجاع الطلبات."),
                    bgcolor=THEME["warning"],
                )
            )

        def handle_back(ev):
            self.page.close(dlg)
            self.update_display()
            self.update_ui_layout()

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text(f"فاتورة {self.name}", weight=ft.FontWeight.BOLD),
            bgcolor=THEME["card"],
            content=ft.Column(
                [
                    ft.Text(f"لعب فردي: {final_s} EGP", color=THEME["text_muted"]),
                    ft.Text(f"لعب زوجي: {final_m} EGP", color=THEME["text_muted"]),
                    ft.Text(f"وقت اللعب: {final_time_cost} EGP", weight=ft.FontWeight.BOLD),
                    ft.Text(f"الطلبات: {final_orders_cost} EGP", weight=ft.FontWeight.BOLD),
                    ft.Divider(color=THEME["border"]),
                    ft.Text(
                        f"الإجمالي: {final_total} EGP",
                        size=24,
                        weight=ft.FontWeight.BOLD,
                        color=THEME["success"],
                    ),
                ],
                tight=True,
            ),
            actions=[
                ft.ElevatedButton(
                    "تأكيد الدفع",
                    on_click=handle_confirm,
                    bgcolor=THEME["success"],
                    color="white",
                ),
                ft.OutlinedButton(
                    "رجوع للجلسة",
                    on_click=handle_back,
                    style=ft.ButtonStyle(color=THEME["primary"]),
                ),
                ft.OutlinedButton(
                    "إلغاء الفاتورة",
                    on_click=handle_cancel,
                    style=ft.ButtonStyle(color=THEME["danger"]),
                ),
            ],
        )
        self.page.open(dlg)

    def reset_card(self):
        self.state = "IDLE"
        self.accumulated = 0.0
        self.cost_single = 0.0
        self.cost_multi = 0.0
        self.orders_total = 0.0
        self.orders_list = []
        self.time_limit = 0.0
        self.lbl_timer.value = "00:00:00"
        self.lbl_limit.value = ""
        self.progress_bar.visible = False
        self.update_display()
        self.update_ui_layout()
        self.update_safely()

    def restore_device_inventory(self, orders_list):
        db.restore_inventory_bulk(orders_list)
        self._notify_menu_refresh()
        try:
            self.page.update()
        except Exception:
            pass

    async def timer_loop(self):
        while self.state == "RUNNING":
            self.update_display()
            self.update_safely()
            await asyncio.sleep(1)

    async def pulse_loop(self):
        while self.state == "RUNNING":
            self.status_dot.opacity = 0.2 if self.status_dot.opacity == 1.0 else 1.0
            self.update_safely()
            await asyncio.sleep(0.8)
        self.status_dot.opacity = 1.0
        self.update_safely()

    def update_display(self):
        if self.state == "RUNNING":
            chunk = time.monotonic() - self.chunk_start
            cost = (chunk / 3600.0) * self.current_rate
            total_time = self.accumulated + chunk
            cur_s = self.cost_single + (cost if self.current_mode == "Single" else 0)
            cur_m = self.cost_multi + (cost if self.current_mode == "Multi" else 0)
        else:
            total_time = self.accumulated
            cur_s = self.cost_single
            cur_m = self.cost_multi

        h, r = divmod(total_time, 3600)
        m, s = divmod(r, 60)
        self.lbl_timer.value = f"{int(h):02}:{int(m):02}:{int(s):02}"
        self.chip_s.content.value = f"فردي: {math.ceil(cur_s)}"
        self.chip_m.content.value = f"زوجي: {math.ceil(cur_m)}"
        self.chip_o.content.value = f"طلبات: {math.ceil(self.orders_total)}"
        total_egp = math.ceil(cur_s + cur_m + self.orders_total)
        self.lbl_total.value = f"الإجمالي: {total_egp} EGP"

        if self.time_limit > 0:
            progress = min(total_time / self.time_limit, 1.0)
            self.progress_bar.value = progress
            self.progress_bar.color = (
                THEME["danger"] if progress > 0.85 else THEME["warning"]
            )
            if progress >= 1.0:
                self.time_limit = 0.0
                self.lbl_limit.value = ""
                self.progress_bar.visible = False
                self.pause_session(None)
                try:
                    import winsound
                    winsound.Beep(1000, 350)
                except Exception:
                    pass
                if self.page:
                    self.page.open(
                        ft.SnackBar(
                            ft.Text(f"⏰ انتهى الوقت المحدد للجهاز: {self.name}"),
                            bgcolor=THEME["warning"],
                        )
                    )

    def transfer_session(self, e):
        if self.state == "IDLE":
            return

        available_cards = [
            c
            for name, c in self.cards_registry.items()
            if c.state == "IDLE" and name != self.name and c.page is not None
        ]
        if not available_cards:
            self.page.open(
                ft.SnackBar(
                    ft.Text("لا يوجد أجهزة فارغة للنقل!"), bgcolor=THEME["warning"]
                )
            )
            return

        dd_target = ft.Dropdown(
            options=[ft.dropdown.Option(c.name) for c in available_cards],
            bgcolor=THEME["panel"],
            color="white",
            expand=True,
        )

        def do_transfer(ev):
            if not dd_target.value:
                return
            target_name = dd_target.value
            target_card = self.cards_registry.get(target_name)
            if target_card:
                prev_state = self.state
                if prev_state == "RUNNING":
                    self.sync_chunk()

                target_card.accumulated = self.accumulated
                target_card.cost_single = self.cost_single
                target_card.cost_multi = self.cost_multi
                target_card.orders_total = self.orders_total
                target_card.orders_list = list(self.orders_list)
                target_card.session_start_str = self.session_start_str
                target_card.time_limit = self.time_limit
                target_card.current_mode = self.current_mode
                target_card.current_rate = (
                    target_card.rate_single
                    if target_card.current_mode == "Single"
                    else target_card.rate_multi
                )
                target_card.seg_single.style = target_card.get_seg_style(
                    target_card.current_mode == "Single"
                )
                target_card.seg_multi.style = target_card.get_seg_style(
                    target_card.current_mode == "Multi"
                )
                target_card._refresh_limit_label()

                self.clear_state()
                self.reset_card()

                target_card.state = prev_state
                target_card.chunk_start = time.monotonic()
                target_card.save_state()
                target_card.update_display()
                target_card.update_ui_layout()
                if prev_state == "RUNNING":
                    target_card.page.run_task(target_card.timer_loop)
                    target_card.page.run_task(target_card.pulse_loop)

                self.page.close(dlg_trans)
                self.page.open(
                    ft.SnackBar(
                        ft.Text(f"تم النقل بنجاح إلى {target_name}!"),
                        bgcolor=THEME["success"],
                    )
                )

        dlg_trans = ft.AlertDialog(
            title=ft.Text("نقل الجلسة", weight=ft.FontWeight.BOLD),
            bgcolor=THEME["card"],
            content=ft.Row([ft.Text("انقل إلى:"), dd_target]),
            actions=[
                ft.ElevatedButton(
                    "نقل",
                    on_click=do_transfer,
                    bgcolor=THEME["primary"],
                    color="white",
                ),
                ft.OutlinedButton(
                    "إلغاء",
                    on_click=lambda ev: self.page.close(dlg_trans),
                    style=ft.ButtonStyle(color=THEME["text_main"]),
                ),
            ],
        )
        self.page.open(dlg_trans)

    def update_ui_layout(self):
        if self.state == "IDLE":
            self.lbl_status.value = "IDLE"
            self.lbl_status.color = THEME["text_muted"]
            self.status_dot.bgcolor = THEME["text_muted"]
            self.border = ft.border.all(1, THEME["border"])
            self.shadow = ft.BoxShadow(
                spread_radius=0,
                blur_radius=20,
                color="#4D000000",
                offset=ft.Offset(0, 8),
            )
            self.controls_row.controls = [self.btn_start]
            self.btn_transfer.visible = False

        elif self.state == "RUNNING":
            self.lbl_status.value = "LIVE"
            self.lbl_status.color = THEME["success"]
            self.status_dot.bgcolor = THEME["success"]
            self.border = ft.border.all(1.5, THEME["success"])
            self.shadow = ft.BoxShadow(
                spread_radius=1,
                blur_radius=25,
                color="#4D2ECC71",
                offset=ft.Offset(0, 0),
            )
            self.btn_pause.text = "إيقاف"
            self.btn_pause.icon = "pause"
            self.btn_pause.on_click = self.pause_session
            self.controls_row.controls = [self.btn_pause, self.btn_stop]
            self.btn_transfer.visible = True

        elif self.state == "PAUSED":
            self.lbl_status.value = "PAUSED"
            self.lbl_status.color = THEME["warning"]
            self.status_dot.bgcolor = THEME["warning"]
            self.border = ft.border.all(1.5, THEME["warning"])
            self.shadow = ft.BoxShadow(
                spread_radius=1,
                blur_radius=25,
                color="#4DF39C12",
                offset=ft.Offset(0, 0),
            )
            self.btn_pause.text = "استكمال"
            self.btn_pause.icon = "play_arrow"
            self.btn_pause.on_click = self.start_session
            self.controls_row.controls = [self.btn_pause, self.btn_stop]
            self.btn_transfer.visible = True

        self.update_safely()
        self._notify_badges_update()

    def open_order_window(self, e):
        if self.state == "IDLE":
            self.page.open(
                ft.SnackBar(
                    ft.Text("برجاء بدء الجلسة أولاً!"), bgcolor=THEME["danger"]
                )
            )
            return

        add_list = ft.Column(scroll=ft.ScrollMode.AUTO, expand=True)
        remove_list = ft.Column(scroll=ft.ScrollMode.AUTO, expand=True)
        feedback_txt = ft.Text(
            "", weight="bold", size=13, text_align=ft.TextAlign.CENTER
        )
        feedback_bar = ft.Container(
            content=feedback_txt,
            padding=8,
            border_radius=8,
            visible=False,
            alignment=ft.alignment.center,
        )
        tab_remove = ft.Tab(
            text=f"الطلبات الحالية ({len(self.orders_list)})", content=remove_list
        )

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("إدارة الطلبات", weight="bold"),
            bgcolor=THEME["card"],
            actions=[
                ft.ElevatedButton(
                    "إغلاق",
                    on_click=lambda ev: self.page.close(dlg),
                    bgcolor=THEME["primary"],
                    color="white",
                )
            ],
            actions_alignment=ft.MainAxisAlignment.CENTER,
        )

        def build_remove_tab():
            remove_list.controls.clear()
            tab_remove.text = f"الطلبات الحالية ({len(self.orders_list)})"
            if not self.orders_list:
                remove_list.controls.append(
                    ft.Text("لم يتم تسجيل أي طلبات.", color=THEME["text_muted"])
                )
                return
            agg = {}
            for itm in self.orders_list:
                n = itm["name"]
                if n in agg:
                    agg[n]["qty"] += 1
                    agg[n]["total"] += itm["price"]
                else:
                    agg[n] = {
                        "id": itm["id"],
                        "price": itm["price"],
                        "qty": 1,
                        "total": itm["price"],
                    }

            for n, d in agg.items():
                iid, p, q = d["id"], d["price"], d["qty"]

                def remove_one(ev, item_id=iid, item_name=n, item_price=p):
                    db.increment_stock(item_id, 1)
                    for i, itm in enumerate(self.orders_list):
                        if itm.get("id") == item_id or itm.get("name") == item_name:
                            self.orders_list.pop(i)
                            break
                    self.orders_total -= item_price

                    feedback_txt.value = (
                        f"🗑️ تم حذف: {item_name}  |  إجمالي الطلبات: {math.ceil(self.orders_total)} EGP"
                    )
                    feedback_txt.color = THEME["warning"]
                    feedback_bar.bgcolor = "#33F39C12"
                    feedback_bar.visible = True

                    self.update_display()
                    self.save_state()
                    build_add_tab()
                    build_remove_tab()
                    self._notify_menu_refresh()
                    self.page.update()

                remove_list.controls.append(
                    ft.Container(
                        bgcolor=THEME["panel"],
                        padding=10,
                        border_radius=8,
                        content=ft.Row(
                            [
                                ft.Text(f"{n} x{q} ({d['total']} EGP)", weight="bold"),
                                ft.ElevatedButton(
                                    "-1",
                                    on_click=remove_one,
                                    bgcolor=THEME["warning"],
                                    color="black",
                                ),
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        ),
                    )
                )

        def build_add_tab():
            add_list.controls.clear()
            for iid, n, p, s in db.get_menu_items():
                def add_item(ev, item_id=iid, name=n, price=p, stock=s):
                    if stock <= 0:
                        return
                    if not db.decrement_stock_atomic(item_id):
                        feedback_txt.value = f"⚠️ نفذ من المخزون: {name}"
                        feedback_txt.color = THEME["danger"]
                        feedback_bar.bgcolor = "#33E63946"
                        feedback_bar.visible = True
                        build_add_tab()
                        self._notify_menu_refresh()
                        self.page.update()
                        return

                    self.orders_list.append({"id": item_id, "name": name, "price": price})
                    self.orders_total += price

                    feedback_txt.value = (
                        f"✅ تم إضافة: {name}  |  إجمالي الطلبات: {math.ceil(self.orders_total)} EGP"
                    )
                    feedback_txt.color = THEME["success"]
                    feedback_bar.bgcolor = "#262ECC71"
                    feedback_bar.visible = True

                    self.update_display()
                    self.save_state()
                    build_add_tab()
                    build_remove_tab()
                    self._notify_menu_refresh()
                    self.page.update()

                btn_add = ft.ElevatedButton(
                    "إضافة",
                    on_click=add_item,
                    bgcolor=THEME["success"] if s > 0 else THEME["panel"],
                    color="white",
                    disabled=(s <= 0),
                )
                stock_color = (
                    THEME["danger"]
                    if s <= 0
                    else (THEME["warning"] if s < 5 else THEME["text_main"])
                )
                add_list.controls.append(
                    ft.Container(
                        bgcolor=THEME["panel"],
                        padding=10,
                        border_radius=8,
                        content=ft.Row(
                            [
                                ft.Text(
                                    f"{n} ({p} EGP) | متاح: {s}",
                                    color=stock_color,
                                ),
                                btn_add,
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        ),
                    )
                )

        build_add_tab()
        build_remove_tab()
        dlg.content = ft.Container(
            width=500,
            height=430,
            content=ft.Column(
                [
                    feedback_bar,
                    ft.Tabs(
                        selected_index=0,
                        tabs=[ft.Tab(text="إضافة طلب", content=add_list), tab_remove],
                        expand=True,
                    ),
                ],
                spacing=5,
            ),
        )
        self.page.open(dlg)

    def open_time_limit_dialog(self, e):
        if self.state == "IDLE":
            self.page.open(
                ft.SnackBar(
                    ft.Text("برجاء بدء الجلسة أولاً!"), bgcolor=THEME["danger"]
                )
            )
            return

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("تحديد وقت اللعب", weight=ft.FontWeight.BOLD),
            bgcolor=THEME["card"],
        )
        custom_input = ft.TextField(
            label="دقائق مخصصة",
            width=120,
            keyboard_type=ft.KeyboardType.NUMBER,
            border_color=THEME["primary"],
        )

        def apply_time(mins):
            self.time_limit = mins * 60.0
            self._refresh_limit_label()
            self.save_state()
            self.page.close(dlg)
            self.update_display()
            self.page.update()

        def custom_time(ev):
            try:
                mins = int(custom_input.value)
                if mins > 0:
                    apply_time(mins)
            except Exception:
                pass

        def clear_time(ev):
            self.time_limit = 0.0
            self._refresh_limit_label()
            self.save_state()
            self.page.close(dlg)
            self.update_display()
            self.page.update()

        dlg.content = ft.Column(
            [
                ft.Row(
                    [
                        ft.ElevatedButton(
                            "30 دقيقة",
                            on_click=lambda ev: apply_time(30),
                            bgcolor=THEME["panel"],
                            color="white",
                        ),
                        ft.ElevatedButton(
                            "60 دقيقة",
                            on_click=lambda ev: apply_time(60),
                            bgcolor=THEME["panel"],
                            color="white",
                        ),
                        ft.ElevatedButton(
                            "120 دقيقة",
                            on_click=lambda ev: apply_time(120),
                            bgcolor=THEME["panel"],
                            color="white",
                        ),
                    ]
                ),
                ft.Divider(color=THEME["border"]),
                ft.Row(
                    [
                        custom_input,
                        ft.ElevatedButton(
                            "تطبيق",
                            on_click=custom_time,
                            bgcolor=THEME["success"],
                            color="white",
                        ),
                    ]
                ),
                ft.Row(
                    [
                        ft.TextButton(
                            "إلغاء الوقت المحدد",
                            on_click=clear_time,
                            icon="delete",
                            style=ft.ButtonStyle(color=THEME["danger"]),
                        ),
                        ft.TextButton(
                            "رجوع",
                            on_click=lambda ev: self.page.close(dlg),
                            icon="close",
                            style=ft.ButtonStyle(color=THEME["text_muted"]),
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
            ],
            tight=True,
        )
        self.page.open(dlg)
