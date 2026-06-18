# 🍅 桌面番茄钟

一个简洁优雅的番茄工作法计时器，基于 Python + tkinter 构建。

## 功能

- ⏱ **25 分钟专注** + **5 分钟短休息** + **15 分钟长休息**（每 4 个番茄）
- 🎨 **圆形进度环** — 直观显示剩余时间
- 🔔 **桌面通知** — 阶段结束时弹出 macOS 系统通知
- 🔊 **声音提示** — 阶段切换时播放提示音
- 📌 **窗口置顶** — 可切换，方便随时查看
- 🖱 **无边框拖动** — 点击窗口任意位置即可拖动
- ⌨ **快捷键** — `Space` 开始/暂停，`Esc` 或 `Q` 退出
- 🍅 **番茄计数** — 记录已完成的专注次数

## 运行

```bash
# 需要 Python 3（macOS 自带 tkinter）
python3 pomodoro.py
```

## 快捷键

| 按键 | 功能 |
|------|------|
| `Space` | 开始 / 暂停 |
| `Esc` | 退出 |
| `Q` | 退出 |

## 自定义时长

编辑 `pomodoro.py` 顶部的配置常量：

```python
WORK_MINUTES = 25          # 专注时长（分钟）
SHORT_BREAK_MINUTES = 5    # 短休息时长
LONG_BREAK_MINUTES = 15    # 长休息时长
SESSIONS_BEFORE_LONG_BREAK = 4  # 每 N 个番茄后长休息
```

## 依赖

- Python 3.x
- tkinter（Python 自带，无需安装）
- macOS（通知和声音功能仅 macOS，但计时器本身跨平台可用）
