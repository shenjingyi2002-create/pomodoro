#!/usr/bin/env python3
"""
🍅 桌面番茄钟 — Apple 风格迷你浮窗
Step 4: 动画过渡 + 桌面通知 + 声音 + 收尾
"""

import tkinter as tk
import subprocess
import platform
from enum import Enum


# ═══════════════════════════════════════════════════════
#  计时配置
# ═══════════════════════════════════════════════════════
WORK_MINUTES = 25
SHORT_BREAK_MINUTES = 5
LONG_BREAK_MINUTES = 15
SESSIONS_BEFORE_LONG_BREAK = 4


# ═══════════════════════════════════════════════════════
#  配色系统 — 模拟毛玻璃的半透明质感
# ═══════════════════════════════════════════════════════

DARK = {
    "glass_bg":     "#1e1e2e",
    "glass_border": "#45475a",
    "text":         "#cdd6f4",
    "subtext":      "#9399b2",
    "surface":      "#313244",
    "surface_hover":"#45475a",
    "work":         "#f38ba8",
    "short_break":  "#a6e3a1",
    "long_break":   "#89b4fa",
    "ring_bg":      "#45475a",
    "btn_start":    "#a6e3a1",
    "btn_disabled": "#585b70",
}

LIGHT = {
    "glass_bg":     "#eff1f5",
    "glass_border": "#ccd0da",
    "text":         "#4c4f69",
    "subtext":      "#9ca0b0",
    "surface":      "#e6e9ef",
    "surface_hover":"#dce0e8",
    "work":         "#e64553",
    "short_break":  "#40a02b",
    "long_break":   "#1e66f5",
    "ring_bg":      "#ccd0da",
    "btn_start":    "#40a02b",
    "btn_disabled": "#acb0be",
}


def detect_appearance():
    """检测 macOS 系统外观模式: 'dark' | 'light'"""
    if platform.system() != "Darwin":
        return "dark"
    try:
        result = subprocess.run(
            ["defaults", "read", "-g", "AppleInterfaceStyle"],
            capture_output=True, text=True, timeout=2
        )
        return "dark" if result.stdout.strip() == "Dark" else "light"
    except Exception:
        return "dark"


COLORS = DARK if detect_appearance() == "dark" else LIGHT


# ═══════════════════════════════════════════════════════
#  状态枚举
# ═══════════════════════════════════════════════════════

class Phase(Enum):
    WORK = "work"
    SHORT_BREAK = "short_break"
    LONG_BREAK = "long_break"


class AppState(Enum):
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"


# ═══════════════════════════════════════════════════════
#  主应用
# ═══════════════════════════════════════════════════════

class PomodoroApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("🍅 番茄钟")

        # ── 窗口尺寸 ──
        self.W = 280
        self.H = 380
        self.R = 20

        # ── 无边框 + 毛玻璃模拟 ──
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", 0.92)

        # ── 居中 ──
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - self.W) // 2
        y = (sh - self.H) // 2
        self.root.geometry(f"{self.W}x{self.H}+{x}+{y}")

        # ── 状态变量 ──
        self.work_seconds = WORK_MINUTES * 60
        self.short_break_seconds = SHORT_BREAK_MINUTES * 60
        self.long_break_seconds = LONG_BREAK_MINUTES * 60

        self.phase = Phase.WORK
        self.state = AppState.IDLE
        self.remaining = self.work_seconds
        self.total_seconds = self.work_seconds
        self.sessions_done = 0
        self.after_id = None

        # ── 配色 ──
        self.colors = COLORS
        self.bg = self.colors["glass_bg"]

        # ── 主画布 ──
        self.canvas = tk.Canvas(
            self.root, width=self.W, height=self.H,
            bg=self.bg, highlightthickness=0
        )
        self.canvas.pack(fill="both", expand=True)

        self._draw_glass_bg()

        # ── 进度环参数 ──
        self.ring_cx = self.W // 2
        self.ring_cy = 150
        self.ring_r = 88
        self.ring_w = 10

        self._draw_progress_ring(1.0, self.colors["work"])

        # ── 计时器数字 ──
        self.timer_label = tk.Label(
            self.root, text="25:00", fg=self.colors["text"],
            bg=self.bg, font=("Helvetica Neue", 42, "bold")
        )
        self.timer_label.place(x=0, y=self.ring_cy - 28, width=self.W, height=56)

        # ── 阶段标签 ──
        self.phase_label = tk.Label(
            self.root, text="🔥 专注时间", fg=self.colors["work"],
            bg=self.bg, font=("Helvetica Neue", 12)
        )
        self.phase_label.place(x=0, y=self.ring_cy + self.ring_r + 6, width=self.W, height=20)

        # ── 控制按钮 ──
        self._make_buttons()

        # ── 番茄计数 ──
        self.sessions_label = tk.Label(
            self.root, text="", fg=self.colors["subtext"],
            bg=self.bg, font=("Helvetica Neue", 11)
        )
        self.sessions_label.place(x=0, y=340, width=self.W, height=16)

        # ── 置顶切换 ──
        self._make_pin_btn()

        # ── 关闭按钮 ──
        self._make_close_btn()

        # ── 窗口拖动 ──
        self._drag_x = 0
        self._drag_y = 0
        self.root.bind("<Button-1>", self._on_drag_start)
        self.root.bind("<B1-Motion>", self._on_drag_move)

        # ── 快捷键 ──
        self.root.bind("<space>", lambda e: self._toggle_start_pause())
        self.root.bind("<Escape>", lambda e: self._quit())
        self.root.bind("q", lambda e: self._quit())

    # ═══════════════════════════════════════════════════
    #  圆角背景 + 进度环
    # ═══════════════════════════════════════════════════

    def _draw_glass_bg(self):
        """圆角矩形背景"""
        self.canvas.delete("bg")
        self._round_rect(
            0, 0, self.W, self.H, radius=self.R,
            fill=self.colors["glass_bg"],
            outline=self.colors["glass_border"], width=1, tag="bg"
        )

    def _round_rect(self, x1, y1, x2, y2, radius=20, **kwargs):
        r = radius
        points = [
            x1 + r, y1,  x2 - r, y1,  x2, y1,  x2, y1 + r,
            x2, y2 - r,  x2, y2,  x2 - r, y2,  x1 + r, y2,
            x1, y2,  x1, y2 - r,  x1, y1 + r,  x1, y1,
        ]
        return self.canvas.create_polygon(points, smooth=True, **kwargs)

    def _draw_progress_ring(self, ratio, color):
        self.canvas.delete("ring")
        cx, cy = self.ring_cx, self.ring_cy
        r, w = self.ring_r, self.ring_w

        # 背景环
        self.canvas.create_oval(
            cx - r, cy - r, cx + r, cy + r,
            outline=self.colors["ring_bg"], width=w, tags="ring"
        )
        if ratio <= 0:
            return
        # 前景弧线 (12点钟顺时针)
        self.canvas.create_arc(
            cx - r, cy - r, cx + r, cy + r,
            start=90, extent=-(360 * ratio),
            outline=color, width=w, style="arc", tags="ring"
        )

    # ═══════════════════════════════════════════════════
    #  按钮
    # ═══════════════════════════════════════════════════

    def _make_buttons(self):
        """三个控制按钮：开始、暂停、重置"""
        c = self.colors
        btn_y = 275
        btn_w = 66
        btn_h = 36
        gap = 10
        total_w = btn_w * 3 + gap * 2
        start_x = (self.W - total_w) // 2

        # ── 开始 ──
        self.start_btn = tk.Label(
            self.root, text="▶", fg=c["btn_start"], bg=c["surface"],
            font=("Helvetica Neue", 17), cursor="hand2", anchor="center"
        )
        self.start_btn.place(x=start_x, y=btn_y, width=btn_w, height=btn_h)
        self.start_btn.bind("<Button-1>", lambda e: (
            self._btn_press(self.start_btn, c["surface"]), self._start()
        ))
        self._hover(self.start_btn, c["surface"], c["surface_hover"])

        # ── 暂停 ──
        self.pause_btn = tk.Label(
            self.root, text="⏸", fg=c["subtext"], bg=c["surface"],
            font=("Helvetica Neue", 15), cursor="hand2", anchor="center"
        )
        self.pause_btn.place(x=start_x + btn_w + gap, y=btn_y, width=btn_w, height=btn_h)
        self.pause_btn.bind("<Button-1>", lambda e: (
            self._btn_press(self.pause_btn, c["surface"]), self._pause()
        ))
        self._hover(self.pause_btn, c["surface"], c["surface_hover"])

        # ── 重置 ──
        self.reset_btn = tk.Label(
            self.root, text="↺", fg=c["subtext"], bg=c["surface"],
            font=("Helvetica Neue", 18), cursor="hand2", anchor="center"
        )
        self.reset_btn.place(x=start_x + (btn_w + gap) * 2, y=btn_y, width=btn_w, height=btn_h)
        self.reset_btn.bind("<Button-1>", lambda e: (
            self._btn_press(self.reset_btn, c["surface"]), self._reset()
        ))
        self._hover(self.reset_btn, c["surface"], c["surface_hover"])

    def _hover(self, widget, normal_bg, hover_bg):
        widget.bind("<Enter>", lambda e: widget.configure(bg=hover_bg))
        widget.bind("<Leave>", lambda e: widget.configure(bg=normal_bg))

    def _rebind_hover(self, widget, normal_bg, hover_bg):
        widget.unbind("<Enter>")
        widget.unbind("<Leave>")
        self._hover(widget, normal_bg, hover_bg)

    def _set_btn_state(self, mode):
        """根据运行状态调整按钮样式"""
        c = self.colors
        if mode == "running":
            self.start_btn.configure(fg=c["btn_disabled"])
            self.pause_btn.configure(fg=c["text"])
            self._rebind_hover(self.start_btn, c["surface"], c["surface_hover"])
            self._rebind_hover(self.pause_btn, c["surface"], c["surface_hover"])
        elif mode == "paused":
            self.start_btn.configure(fg=c["btn_start"])
            self.pause_btn.configure(fg=c["btn_disabled"])
            self._rebind_hover(self.start_btn, c["surface"], c["surface_hover"])
            self._rebind_hover(self.pause_btn, c["surface"], c["surface_hover"])
        else:  # idle
            self.start_btn.configure(fg=c["btn_start"])
            self.pause_btn.configure(fg=c["subtext"])
            self._rebind_hover(self.start_btn, c["surface"], c["surface_hover"])
            self._rebind_hover(self.pause_btn, c["surface"], c["surface_hover"])

    def _make_pin_btn(self):
        c = self.colors
        self.pin_btn = tk.Label(
            self.root, text="📌", fg=c["subtext"], bg=self.bg,
            font=("Helvetica Neue", 12), cursor="hand2"
        )
        self.pin_btn.place(x=20, y=8, width=24, height=24)
        self.pin_btn.bind("<Button-1>", lambda e: self._toggle_pin())

    # ═══════════════════════════════════════════════════
    #  计时逻辑
    # ═══════════════════════════════════════════════════

    def _start(self):
        if self.state == AppState.RUNNING:
            return
        if self.state == AppState.IDLE:
            self.remaining = self.total_seconds
        self.state = AppState.RUNNING
        self._set_btn_state("running")
        self._tick()

    def _pause(self):
        if self.state != AppState.RUNNING:
            return
        self.state = AppState.PAUSED
        if self.after_id:
            self.root.after_cancel(self.after_id)
            self.after_id = None
        self._set_btn_state("paused")

    def _toggle_start_pause(self):
        if self.state == AppState.RUNNING:
            self._pause()
        else:
            self._start()

    def _reset(self):
        self.state = AppState.IDLE
        if self.after_id:
            self.root.after_cancel(self.after_id)
            self.after_id = None
        self.remaining = self.total_seconds
        self._set_btn_state("idle")
        self._update_display()

    def _tick(self):
        if self.state != AppState.RUNNING:
            return
        if self.remaining > 0:
            self.remaining -= 1
            self._update_display()
            self.after_id = self.root.after(1000, self._tick)
        else:
            self._phase_done()

    def _phase_done(self):
        if self.after_id:
            self.root.after_cancel(self.after_id)
            self.after_id = None

        # 通知 + 声音
        if self.phase == Phase.WORK:
            self.sessions_done += 1
            self._notify(
                "🍅 专注结束！",
                f"已完成 {self.sessions_done} 个番茄，休息一下吧~"
            )
        else:
            name = "短休息" if self.phase == Phase.SHORT_BREAK else "长休息"
            self._notify(f"⏰ {name}结束", "准备开始新的专注！")
        self._play_sound()

        # 切换阶段
        self._switch_phase()
        self.state = AppState.IDLE
        self.remaining = self.total_seconds
        self._set_btn_state("idle")
        self._update_display()

        # 丝滑进度环填入动画
        phase_color = {
            Phase.WORK: self.colors["work"],
            Phase.SHORT_BREAK: self.colors["short_break"],
            Phase.LONG_BREAK: self.colors["long_break"],
        }[self.phase]
        self._animate_ring_fill(phase_color)

    def _switch_phase(self):
        if self.phase == Phase.WORK:
            if self.sessions_done % SESSIONS_BEFORE_LONG_BREAK == 0:
                self.phase = Phase.LONG_BREAK
                self.total_seconds = self.long_break_seconds
            else:
                self.phase = Phase.SHORT_BREAK
                self.total_seconds = self.short_break_seconds
        else:
            self.phase = Phase.WORK
            self.total_seconds = self.work_seconds

    # ═══════════════════════════════════════════════════
    #  显示更新
    # ═══════════════════════════════════════════════════

    def _update_display(self):
        c = self.colors
        mins, secs = divmod(self.remaining, 60)
        self.timer_label.configure(text=f"{mins:02d}:{secs:02d}")

        ratio = self.remaining / max(self.total_seconds, 1)
        phase_color = {
            Phase.WORK: c["work"],
            Phase.SHORT_BREAK: c["short_break"],
            Phase.LONG_BREAK: c["long_break"],
        }[self.phase]

        self._draw_progress_ring(ratio, phase_color)

        phase_text = {
            Phase.WORK: "🔥 专注时间",
            Phase.SHORT_BREAK: "☕ 短休息",
            Phase.LONG_BREAK: "🌴 长休息",
        }
        self.phase_label.configure(text=phase_text[self.phase], fg=phase_color)

        # 最后10秒闪烁
        if self.state == AppState.RUNNING and self.remaining <= 10 and self.remaining > 0:
            blink_color = "#f9e2af" if self.remaining % 2 == 0 else c["text"]
            self.timer_label.configure(fg=blink_color)
        else:
            self.timer_label.configure(fg=c["text"])

        # 番茄计数
        if self.sessions_done > 0:
            self.sessions_label.configure(text=f"🍅  ×  {self.sessions_done}")
        else:
            self.sessions_label.configure(text="")

    # ═══════════════════════════════════════════════════
    #  关闭按钮 & 置顶
    # ═══════════════════════════════════════════════════

    def _make_close_btn(self):
        c = self.colors
        self.close_btn = tk.Label(
            self.root, text="✕", fg=c["subtext"], bg=self.bg,
            font=("Helvetica Neue", 13), cursor="hand2"
        )
        self.close_btn.place(x=self.W - 28, y=10, width=20, height=20)
        self.close_btn.bind("<Button-1>", lambda e: self._quit())
        self.close_btn.bind("<Enter>", lambda e: self.close_btn.configure(fg=c["work"]))
        self.close_btn.bind("<Leave>", lambda e: self.close_btn.configure(fg=c["subtext"]))

    def _toggle_pin(self):
        current = self.root.attributes("-topmost")
        self.root.attributes("-topmost", not current)
        c = self.colors
        self.pin_btn.configure(
            fg=c["work"] if not current else c["subtext"],
            text="📍" if not current else "📌"
        )

    # ═══════════════════════════════════════════════════
    #  窗口拖动
    # ═══════════════════════════════════════════════════

    def _on_drag_start(self, event):
        # 只在点击背景区域时拖动，避免按钮点击触发拖动
        if event.widget not in (self.root, self.canvas):
            return
        self._drag_x = event.x
        self._drag_y = event.y

    def _on_drag_move(self, event):
        x = self.root.winfo_x() + event.x - self._drag_x
        y = self.root.winfo_y() + event.y - self._drag_y
        self.root.geometry(f"+{x}+{y}")

    def _quit(self):
        if self.after_id:
            self.root.after_cancel(self.after_id)
        self.root.destroy()

    # ═══════════════════════════════════════════════════
    #  通知 & 声音
    # ═══════════════════════════════════════════════════

    def _notify(self, title, message):
        """发送 macOS 系统通知"""
        if platform.system() != "Darwin":
            return
        try:
            subprocess.run([
                "osascript", "-e",
                f'display notification "{message}" with title "{title}" sound name "Glass"'
            ], capture_output=True, timeout=3)
        except Exception:
            pass

    def _play_sound(self):
        """播放系统提示音"""
        if platform.system() == "Darwin":
            try:
                subprocess.run(
                    ["afplay", "/System/Library/Sounds/Glass.aiff"],
                    capture_output=True, timeout=3
                )
            except Exception:
                print("\a")

    # ═══════════════════════════════════════════════════
    #  按钮按下微动效
    # ═══════════════════════════════════════════════════

    def _btn_press(self, btn, original_bg):
        """按钮按下：短暂变深色，模拟被按压"""
        press_color = self.colors["ring_bg"]
        btn.configure(bg=press_color)
        self.root.after(120, lambda: btn.configure(bg=original_bg))

    # ═══════════════════════════════════════════════════
    #  阶段切换动画 — 进度环从0填满
    # ═══════════════════════════════════════════════════

    def _animate_ring_fill(self, color, steps=12, step_ms=25):
        """将进度环从 0 → 1 做渐入动画"""
        def _step(i):
            if self.state != AppState.IDLE:
                return  # 用户已开始新计时，取消动画
            ratio = (i + 1) / steps
            self._draw_progress_ring(ratio, color)
            if i + 1 < steps:
                self.root.after(step_ms, lambda: _step(i + 1))
        _step(0)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    PomodoroApp().run()
