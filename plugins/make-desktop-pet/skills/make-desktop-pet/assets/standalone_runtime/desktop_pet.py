from __future__ import annotations

import json
import os
import random
import sys
from pathlib import Path

from PySide6.QtCore import QPoint, QSize, Qt, QTimer
from PySide6.QtGui import QAction, QCloseEvent, QIcon, QImage, QMouseEvent, QPainter, QPixmap
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon, QWidget


def resource_path(name: str) -> Path:
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / name


class DesktopPet(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.config = json.loads(resource_path("desktop_pet.json").read_text(encoding="utf-8"))
        self.states: dict[str, dict[str, object]] = self.config["states"]
        self.frame_w = int(self.config["frameWidth"])
        self.frame_h = int(self.config["frameHeight"])
        self.scale = float(self.config.get("scale", 1.0))
        self.frames: dict[str, list[QImage]] = {}
        for state, spec in self.states.items():
            images = [QImage(str(resource_path(str(path)))) for path in spec["files"]]
            if not images or any(image.isNull() for image in images):
                raise RuntimeError(f"Cannot load animation frames for {state}")
            if any(image.size() != images[0].size() for image in images):
                raise RuntimeError(f"Animation frames have mixed dimensions: {state}")
            self.frames[state] = images

        self.current_state = "idle"
        self.frame_index = 0
        self.paused = False
        self.reduced_motion = False
        self.dragging = False
        self.drag_origin = QPoint()
        self.window_origin = QPoint()
        self.last_drag_x = 0
        self.click_index = 0

        self.setWindowTitle(str(self.config.get("displayName", "Desktop Pet")))
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.setFixedSize(round(self.frame_w * self.scale), round(self.frame_h * self.scale))

        self.animation_timer = QTimer(self)
        self.animation_timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.animation_timer.timeout.connect(self.advance_frame)
        self.ambient_timer = QTimer(self)
        self.ambient_timer.timeout.connect(self.play_ambient_action)
        self.ambient_timer.start(int(self.config.get("ambientIntervalMs", 22000)))

        self.tray = QSystemTrayIcon(self)
        self.tray.setToolTip(self.windowTitle())
        self.tray_menu = self.make_menu()
        self.tray.setContextMenu(self.tray_menu)
        self.tray.activated.connect(self.on_tray_activated)

        self.restore_or_place()
        self.set_state("idle")
        self.update_tray_icon()
        self.tray.show()

    def state_spec(self, name: str) -> dict[str, object]:
        return self.states.get(name, self.states["idle"])

    def frame_duration(self) -> int:
        durations = list(self.state_spec(self.current_state).get("durationsMs", [100]))
        return max(30, int(durations[self.frame_index % len(durations)]))

    def schedule_next_frame(self) -> None:
        self.animation_timer.start(1000 if self.reduced_motion else self.frame_duration())

    def set_state(self, name: str, restart: bool = True) -> None:
        if name not in self.states:
            name = "idle"
        if name == self.current_state and not restart:
            return
        self.current_state = name
        self.frame_index = 0
        self.schedule_next_frame()
        self.update()

    def advance_frame(self) -> None:
        if self.paused:
            return
        count = len(self.frames[self.current_state])
        next_frame = self.frame_index + 1
        if next_frame >= count:
            if bool(self.state_spec(self.current_state).get("loop", False)) or self.dragging:
                next_frame = 0
            else:
                self.set_state("idle")
                return
        self.frame_index = next_frame
        self.schedule_next_frame()
        self.update()

    def current_frame(self) -> QPixmap:
        return QPixmap.fromImage(self.frames[self.current_state][self.frame_index])

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        painter.drawPixmap(self.rect(), self.current_frame())

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and not self.dragging:
            self.dragging = True
            self.drag_origin = event.globalPosition().toPoint()
            self.window_origin = self.pos()
            self.last_drag_x = self.drag_origin.x()
            event.accept()
        elif event.button() == Qt.MouseButton.RightButton:
            self.live_menu = self.make_menu()
            self.live_menu.popup(event.globalPosition().toPoint())
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if not self.dragging:
            return
        point = event.globalPosition().toPoint()
        self.move(self.clamp_position(self.window_origin + point - self.drag_origin))
        dx = point.x() - self.last_drag_x
        if abs(dx) >= 2:
            target = "running-right" if dx > 0 else "running-left"
            self.set_state(target, restart=self.current_state != target)
            self.last_drag_x = point.x()
        event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() != Qt.MouseButton.LeftButton or not self.dragging:
            return
        distance = (event.globalPosition().toPoint() - self.drag_origin).manhattanLength()
        self.dragging = False
        self.save_position()
        if distance <= int(self.config.get("clickThreshold", 7)):
            actions = list(self.config.get("clickActions", ["waving", "jumping", "failed"]))
            if actions:
                self.set_state(str(actions[self.click_index % len(actions)]))
                self.click_index += 1
        else:
            self.set_state("idle")
        event.accept()

    def play_ambient_action(self) -> None:
        if self.reduced_motion or self.dragging or self.current_state != "idle" or self.paused:
            return
        actions = list(self.config.get("ambientActions", ["waving", "review", "waiting"]))
        if actions:
            self.set_state(str(random.choice(actions)))

    def make_menu(self) -> QMenu:
        menu = QMenu()
        labels = {
            "idle": "休息", "waving": "挥手", "jumping": "跳跃", "failed": "失落",
            "waiting": "等待", "running": "工作", "review": "思考",
        }
        for state, label in labels.items():
            if state in self.states:
                action = QAction(label, menu)
                action.triggered.connect(lambda _checked=False, value=state: self.set_state(value))
                menu.addAction(action)
        menu.addSeparator()
        pause_action = QAction("继续动画" if self.paused else "暂停动画", menu)
        pause_action.triggered.connect(self.toggle_pause)
        menu.addAction(pause_action)
        reduce_action = QAction("关闭低动态模式" if self.reduced_motion else "开启低动态模式", menu)
        reduce_action.triggered.connect(self.toggle_reduced_motion)
        menu.addAction(reduce_action)
        home_action = QAction("回到屏幕右下角", menu)
        home_action.triggered.connect(self.place_bottom_right)
        menu.addAction(home_action)
        menu.addSeparator()
        exit_action = QAction("退出桌宠", menu)
        exit_action.triggered.connect(QApplication.instance().quit)
        menu.addAction(exit_action)
        return menu

    def toggle_pause(self) -> None:
        self.paused = not self.paused

    def toggle_reduced_motion(self) -> None:
        self.reduced_motion = not self.reduced_motion
        if self.reduced_motion:
            self.set_state("idle")
        else:
            self.schedule_next_frame()

    def on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.setVisible(not self.isVisible())

    def clamp_position(self, point: QPoint) -> QPoint:
        screen = QApplication.screenAt(point + QPoint(self.width() // 2, self.height() // 2))
        screen = screen or QApplication.primaryScreen()
        area = screen.availableGeometry()
        return QPoint(
            min(max(point.x(), area.left()), area.right() - self.width() + 1),
            min(max(point.y(), area.top()), area.bottom() - self.height() + 1),
        )

    def state_file(self) -> Path:
        root = Path(os.getenv("LOCALAPPDATA", Path.home())) / "MakeDesktopPet" / str(self.config["id"])
        root.mkdir(parents=True, exist_ok=True)
        return root / "state.json"

    def save_position(self) -> None:
        self.state_file().write_text(json.dumps({"x": self.x(), "y": self.y()}), encoding="utf-8")

    def restore_or_place(self) -> None:
        try:
            saved = json.loads(self.state_file().read_text(encoding="utf-8"))
            self.move(self.clamp_position(QPoint(int(saved["x"]), int(saved["y"]))))
        except Exception:
            self.place_bottom_right()

    def place_bottom_right(self) -> None:
        area = QApplication.primaryScreen().availableGeometry()
        margin = int(self.config.get("screenMargin", 24))
        self.move(area.right() - self.width() - margin, area.bottom() - self.height() - margin)
        self.save_position()

    def update_tray_icon(self) -> None:
        icon = self.current_frame().scaled(
            QSize(64, 64), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
        )
        self.tray.setIcon(QIcon(icon))

    def closeEvent(self, event: QCloseEvent) -> None:
        self.save_position()
        self.tray.hide()
        event.accept()


def main() -> int:
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    pet = DesktopPet()
    pet.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
