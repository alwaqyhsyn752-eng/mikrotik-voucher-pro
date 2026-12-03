# -*- coding: utf-8 -*-
import os, sys, io, threading, asyncio, builtins

# patch stdout/stderr for Android safety
if sys.stdout is None: sys.stdout = io.StringIO()
if sys.stderr is None: sys.stderr = io.StringIO()

# patch input() to be non-interactive inside app
builtins.input = lambda *a, **k: ""

import finder_core

from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.slider import Slider
from kivy.uix.progressbar import ProgressBar
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.graphics import Color, Rectangle, RoundedRectangle
from kivy.core.window import Window
from kivy.utils import platform

Window.clearcolor = (0.05, 0.07, 0.10, 1)
TEXT_PRIMARY = (0.95, 0.95, 0.95, 1)
TEXT_SECONDARY = (0.6, 0.65, 0.75, 1)
ACCENT = (0.0, 0.85, 0.75, 1)
GREEN = (0.10, 0.85, 0.35, 1)
CARD_BG = (0.10, 0.13, 0.18, 1)


def make_card(height):
    from kivy.uix.widget import Widget
    c = BoxLayout(orientation='vertical', size_hint_y=None,
                  height=height, padding=dp(10), spacing=dp(6))
    with c.canvas.before:
        Color(*CARD_BG)
        c.bg = RoundedRectangle(pos=c.pos, size=c.size, radius=[dp(12)])
    c.bind(pos=lambda *a: setattr(c.bg, 'pos', c.pos),
           size=lambda *a: setattr(c.bg, 'size', c.size))
    return c


def make_label(text, size=dp(14), color=TEXT_PRIMARY, halign='right', bold=False):
    l = Label(text=text, font_size=size, color=color,
              halign=halign, valign='middle', bold=bold,
              text_size=(None, None))
    l.bind(size=lambda *a: setattr(l, 'text_size', (l.width, None)))
    return l


class MainScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.finder = None
        self.is_running = False
        self.last_status = {}
        self.start_clock = None

        root = BoxLayout(orientation='vertical', padding=dp(8), spacing=dp(8))
        sv = ScrollView()
        inner = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(10), padding=dp(4))
        inner.bind(minimum_height=inner.setter('height'))

        # عنوان
        inner.add_widget(make_label("🎬 MikroTik Voucher Finder Pro", dp(22), ACCENT, bold=True))
        inner.add_widget(make_label("أداة سينمائية لاكتشاف بوابات الميكروتيك وتخمين الكروت",
                                    dp(12), TEXT_SECONDARY))

        # ===== 1) التحقق من الشبكة =====
        c1 = make_card(dp(170))
        c1.add_widget(make_label("①  التحقق من الشبكة", dp(16), ACCENT, bold=True))
        self.btn_verify = Button(text="🔍  تحقق تلقائي من الشبكة المتصلة",
                                 size_hint_y=None, height=dp(44),
                                 background_color=ACCENT, color=(0,0,0,1))
        self.btn_verify.bind(on_release=self.on_verify)
        c1.add_widget(self.btn_verify)
        self.lbl_network = make_label("لم يتم التحقق بعد", dp(12), TEXT_SECONDARY)
        c1.add_widget(self.lbl_network)
        self.btn_open_login = Button(text="🌐  دخول لصفحة تسجيل الدخول",
                                     size_hint_y=None, height=dp(40),
                                     background_color=(0.2,0.5,0.8,1), disabled=True)
        self.btn_open_login.bind(on_release=self.on_open_login)
        c1.add_widget(self.btn_open_login)
        inner.add_widget(c1)

        # ===== 2) إعدادات التخمين =====
        c2 = make_card(dp(360))
        c2.add_widget(make_label("②  إعدادات نمط الكرت", dp(16), ACCENT, bold=True))
        self.ti_prefix = self._mk_ti("البادئة الثابتة (Prefix)")
        self.ti_suffix = self._mk_ti("اللاحقة الثابتة (Suffix)")
        self.ti_digits = self._mk_ti("عدد الأرقام المتغيرة", "4")
        self.ti_allowed = self._mk_ti("الأرقام المسموحة (مثال: 12345 — فارغ = 0-9)")
        self.ti_attempts = self._mk_ti("عدد المحاولات الكلي", "10000")
        for ti in (self.ti_prefix, self.ti_suffix, self.ti_digits,
                   self.ti_allowed, self.ti_attempts):
            c2.add_widget(ti)
        inner.add_widget(c2)

        # ===== 3) أشرطة التوازي والانتظار =====
        c3 = make_card(dp(200))
        c3.add_widget(make_label("③  التحكم في الأداء", dp(16), ACCENT, bold=True))
        c3.add_widget(make_label("التوازي (1 - 20):", dp(12)))
        self.sl_parallel = Slider(min=1, max=20, value=10, step=1, size_hint_y=None, height=dp(40))
        c3.add_widget(self.sl_parallel)
        self.lbl_parallel = make_label("10", dp(12), ACCENT)
        c3.add_widget(self.lbl_parallel)
        self.sl_parallel.bind(value=lambda i,v: setattr(self.lbl_parallel, 'text', str(int(v))))

        c3.add_widget(make_label("الانتظار (0.1 - 2.0 ث):", dp(12)))
        self.sl_wait = Slider(min=0.1, max=2.0, value=0.5, step=0.1, size_hint_y=None, height=dp(40))
        c3.add_widget(self.sl_wait)
        self.lbl_wait = make_label("0.5s", dp(12), ACCENT)
        c3.add_widget(self.lbl_wait)
        self.sl_wait.bind(value=lambda i,v: setattr(self.lbl_wait, 'text', f"{v:.1f}s"))
        inner.add_widget(c3)

        # ===== 4) أزرار التحكم =====
        row = BoxLayout(orientation='horizontal', size_hint_y=None,
                        height=dp(52), spacing=dp(6))
        self.btn_start = Button(text="▶ ابدأ", background_color=GREEN, color=(0,0,0,1))
        self.btn_start.bind(on_release=self.on_start)
        self.btn_stop = Button(text="⏸ إيقاف", background_color=(0.85,0.3,0.3,1), disabled=True)
        self.btn_stop.bind(on_release=self.on_stop)
        self.btn_relax = Button(text="🧘 استرخاء", background_color=(0.4,0.4,0.7,1), disabled=True)
        self.btn_relax.bind(on_release=self.on_relax)
        for b in (self.btn_start, self.btn_stop, self.btn_relax):
            row.add_widget(b)
        inner.add_widget(row)

        # ===== 5) التقدم =====
        self.progress = ProgressBar(max=100, value=0, size_hint_y=None, height=dp(24))
        inner.add_widget(self.progress)
        self.lbl_attempts = make_label("المحاولات: 0 / 0", dp(12))
        inner.add_widget(self.lbl_attempts)

        # ===== 6) الكرت الأخضر =====
        self.card_result = make_card(dp(90))
        self.card_result.canvas.before.clear()
        with self.card_result.canvas.before:
            Color(*GREEN)
            self._resbg = RoundedRectangle(pos=self.card_result.pos,
                                           size=self.card_result.size, radius=[dp(12)])
        self.card_result.bind(
            pos=lambda *a: setattr(self._resbg, 'pos', self.card_result.pos),
            size=lambda *a: setattr(self._resbg, 'size', self.card_result.size))
        self.lbl_result = make_label("لم يتم العثور على كرت بعد", dp(13), (1,1,1,1), bold=True)
        self.card_result.add_widget(self.lbl_result)
        self.card_result.opacity = 0.35
        inner.add_widget(self.card_result)

        # ===== 7) آخر 8 محاولات =====
        inner.add_widget(make_label("④  آخر 8 محاولات", dp(16), ACCENT, bold=True))
        self.last8 = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(4))
        self.last8.bind(minimum_height=self.last8.setter('height'))
        inner.add_widget(self.last8)

        # ===== 8) أدوات المطور =====
        c8 = make_card(dp(120))
        c8.add_widget(make_label("⑤  أدوات المطور", dp(16), ACCENT, bold=True))
        b1 = Button(text="📋  عرض بيانات الشبكة والكوكيز",
                    size_hint_y=None, height=dp(38),
                    background_color=(0.3,0.3,0.4,1))
        b1.bind(on_release=self.on_dev_tools)
        c8.add_widget(b1)
        inner.add_widget(c8)

        sv.add_widget(inner)
        root.add_widget(sv)
        self.add_widget(root)

    def _mk_ti(self, hint, default=""):
        return TextInput(text=default, hint_text=hint,
                         multiline=False, size_hint_y=None, height=dp(42),
                         font_size=dp(13), background_color=(0.15,0.18,0.24,1),
                         foreground_color=(1,1,1,1), cursor_color=ACCENT)

    # ===== التحقق =====
    def on_verify(self, *a):
        self.lbl_network.text = "⏳ جاري التحقق من الشبكة..."
        threading.Thread(target=self._verify_bg, daemon=True).start()

    def _verify_bg(self):
        ssid, gateway, url = "غير معروف", "192.168.1.1", "http://192.168.1.1/login"
        try:
            if platform == 'android':
                from jnius import autoclass
                PythonActivity = autoclass('org.kivy.android.PythonActivity')
                Context = autoclass('android.content.Context')
                WifiManager = autoclass('android.net.wifi.WifiManager')
                activity = PythonActivity.mActivity
                wifi = activity.getSystemService(Context.WIFI_SERVICE)
                info = wifi.getConnectionInfo()
                ssid = (info.getSSID() or "").strip('"')
                dhcp = wifi.getDhcpInfo()
                if dhcp and dhcp.gateway:
                    g = dhcp.gateway
                    gateway = f"{(g & 0xFF)}.{((g>>8)&0xFF)}.{((g>>16)&0xFF)}.{((g>>24)&0xFF)}"
                url = f"http://{gateway}/login"
        except Exception as e:
            ssid = f"خطأ: {str(e)[:30]}"
        Clock.schedule_once(lambda dt: self._verify_done(ssid, gateway, url))

    def _verify_done(self, ssid, gateway, url):
        self.network_info = {"ssid": ssid, "gateway": gateway, "url": url}
        self.lbl_network.text = f"✅ متصل: {ssid}\n🌐 الرابط: {url}"
        self.btn_open_login.disabled = False

    def on_open_login(self, *a):
        url = getattr(self, 'network_info', {}).get('url', 'http://192.168.1.1/login')
        try:
            if platform == 'android':
                from jnius import autoclass
                Intent = autoclass('android.content.Intent')
                Uri = autoclass('android.net.Uri')
                PythonActivity = autoclass('org.kivy.android.PythonActivity')
                i = Intent(Intent.ACTION_VIEW, Uri.parse(url))
                PythonActivity.mActivity.startActivity(i)
        except Exception as e:
            print("open login error:", e)

    # ===== بدء التخمين =====
    def on_start(self, *a):
        if not hasattr(self, 'network_info'):
            self.lbl_network.text = "⚠ الرجاء التحقق من الشبكة أولاً"
            return
        try:
            digits = int(self.ti_digits.text or "4")
            attempts = int(self.ti_attempts.text or "10000")
        except ValueError:
            digits, attempts = 4, 10000

        # تطبيق إعدادات الواجهة على المتغيرات العامة (بدون تعديل المنطق)
        finder_core.MAX_CONCURRENT = int(self.sl_parallel.value)
        wait = float(self.sl_wait.value)
        finder_core.DELAY_MIN = max(0.05, wait * 0.6)
        finder_core.DELAY_MAX = wait

        self.finder = finder_core.Finder(
            start_url=self.network_info['url'],
            network_name=self.network_info['ssid'],
            prefix=self.ti_prefix.text or "",
            suffix=self.ti_suffix.text or "",
            var_digits=digits,
            max_attempts=attempts,
        )

        self.is_running = True
        self.btn_start.disabled = True
        self.btn_stop.disabled = False
        self.btn_relax.disabled = False
        self.progress.value = 0

        def runner():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                loop.run_until_complete(self.finder.run())
            except Exception as e:
                print("runner error:", e)
            finally:
                loop.close()
            Clock.schedule_once(lambda dt: self._finish(), 0)

        threading.Thread(target=runner, daemon=True).start()
        self.start_clock = Clock.schedule_interval(self._update_ui, 0.4)

    def _update_ui(self, dt):
        if not self.finder:
            return False
        f = self.finder
        total = getattr(f, 'total_attempts', 0)
        mx = getattr(f, 'max_attempts', 0) or 1
        self.lbl_attempts.text = f"المحاولات: {total} / {mx}"
        self.progress.value = min(100, int(total * 100 / mx))

        v = getattr(f, 'current_voucher', None)
        if v:
            self.last8.clear_widgets()
            recent = getattr(self, '_recent', [])
            recent.insert(0, v)
            self._recent = recent[:8]
            for i, x in enumerate(self._recent):
                self.last8.add_widget(make_label(f"#{i+1}  {x}", dp(12), TEXT_SECONDARY))
        return self.is_running

    def _finish(self):
        self.is_running = False
        self.btn_start.disabled = False
        self.btn_stop.disabled = True
        self.btn_relax.disabled = True
        if self.start_clock:
            self.start_clock.cancel()
        if self.finder and self.finder.found_voucher:
            self.last_status = self.finder.last_status or {}
            v = self.finder.found_voucher
            self.card_result.opacity = 1
            self.lbl_result.text = (
                f"🎫  الكرت الصحيح: {v}\n"
                f"IP: {self.last_status.get('ip','-')}   |   Uptime: {self.last_status.get('uptime','-')}"
            )
            try:
                from plyer import notification
                notification.notify(title="✅ كرت صحيح!",
                                    message=f"الكرت: {v}", timeout=10)
            except Exception:
                pass

    def on_stop(self, *a):
        if self.finder:
            self.finder.stop_event.set()
        self.is_running = False
        self.btn_start.disabled = False
        self.btn_stop.disabled = True

    def on_relax(self, *a):
        finder_core.BATCH_SIZE = 50
        finder_core.BATCH_REST = 3
        self.lbl_result.text = "🧘 تم تفعيل وضع الاسترخاء (راحة 3s كل 50 محاولة)"
        self.card_result.opacity = 1

    def on_dev_tools(self, *a):
        info = getattr(self, 'network_info', {})
        last = getattr(self, 'last_status', {})
        txt = (
            f"SSID: {info.get('ssid','-')}\n"
            f"Gateway: {info.get('gateway','-')}\n"
            f"URL: {info.get('url','-')}\n"
            f"---\n"
            f"Last IP: {last.get('ip','-')}\n"
            f"Last Uptime: {last.get('uptime','-')}\n"
            f"---\n"
            f"Cookies: تُدار تلقائياً لكل عامل\n"
        )
        self.lbl_result.text = txt
        self.card_result.opacity = 1


class MApp(App):
    def build(self):
        self.title = "MikroTik Finder Pro"
        sm = ScreenManager()
        sm.add_widget(MainScreen(name='main'))
        return sm


if __name__ == "__main__":
    MApp().run()
