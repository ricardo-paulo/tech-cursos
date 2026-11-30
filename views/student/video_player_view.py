import json
import re
from typing import Optional
from urllib.parse import parse_qs, urlparse

from PySide6.QtCore import QEvent, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QCursor, QKeySequence, QMouseEvent, QShortcut
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

_PLAYER_ORIGIN = "https://tech-cursos.local"


class _VideoWebView(QWebEngineView):
    video_clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.video_clicked.emit()
            event.accept()
            return
        super().mousePressEvent(event)


class VideoPlayerView(QWidget):
    go_back = Signal()
    video_finished = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("RootPage")

        self._video_id: Optional[str] = None
        self._is_fullscreen = False
        self._window_was_maximized = False
        self._is_playing = False
        self._return_pending = False
        self._lesson_id: Optional[int] = None
        self._completion_emitted = False

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.header = QFrame()
        self.header.setObjectName("SubTopBar")
        self.header.setFixedHeight(78)
        header_layout = QHBoxLayout(self.header)
        header_layout.setContentsMargins(28, 0, 32, 0)

        back_button = QPushButton("<")
        back_button.setObjectName("BackBtn")
        back_button.setCursor(QCursor(Qt.PointingHandCursor))
        back_button.clicked.connect(self._go_back)

        titles = QVBoxLayout()
        titles.setSpacing(0)
        self.course_title_label = QLabel()
        self.course_title_label.setStyleSheet("font-size: 13px; font-weight: 600; color: #6B7280;")
        self.lesson_title_label = QLabel()
        self.lesson_title_label.setStyleSheet("font-size: 17px; font-weight: 700; color: #18181B;")
        titles.addWidget(self.course_title_label)
        titles.addWidget(self.lesson_title_label)

        self.duration_label = QLabel()
        self.duration_label.setStyleSheet("font-size: 12px; color: #6B7280;")

        header_layout.addWidget(back_button)
        header_layout.addSpacing(14)
        header_layout.addLayout(titles, 1)
        header_layout.addWidget(self.duration_label)
        root.addWidget(self.header)

        content = QWidget()
        self.content_layout = QVBoxLayout(content)
        self.content_layout.setContentsMargins(36, 28, 36, 28)
        self.content_layout.setSpacing(14)

        self.video_surface = QFrame()
        self.video_surface.setObjectName("VideoSurface")
        surface_layout = QVBoxLayout(self.video_surface)
        surface_layout.setContentsMargins(0, 0, 0, 0)

        self.video_stack = QStackedWidget()
        self.web_view = _VideoWebView()
        self.web_view.video_clicked.connect(
            lambda: self._run_player_command("window.toggleVideoPlayback()")
        )
        self.web_view.loadFinished.connect(self._enable_video_mouse_tracking)
        self.web_view.setMinimumHeight(420)
        self.web_view.setStyleSheet("background-color: #000000;")

        self.empty_state = QLabel("O link desta aula não contém um vídeo válido do YouTube.")
        self.empty_state.setAlignment(Qt.AlignCenter)
        self.empty_state.setWordWrap(True)
        self.empty_state.setStyleSheet("font-size: 15px; color: #D1D5DB; padding: 32px;")
        self.video_stack.addWidget(self.web_view)
        self.video_stack.addWidget(self.empty_state)
        surface_layout.addWidget(self.video_stack)
        self.content_layout.addWidget(self.video_surface, 1)

        self.status_label = QLabel("Reprodução integrada do YouTube")
        self.status_label.setStyleSheet("font-size: 12px; color: #6B7280;")
        self.content_layout.addWidget(self.status_label)

        self.controls = QFrame()
        self.controls.setObjectName("VideoControls")
        controls_layout = QHBoxLayout(self.controls)
        controls_layout.setContentsMargins(16, 10, 16, 10)
        controls_layout.setSpacing(10)

        self.skip_back_button = self._make_control_button("−10 s")
        self.skip_back_button.clicked.connect(lambda: self._run_player_command("window.seekVideo(-10)"))
        self.play_pause_button = self._make_control_button("▶  Reproduzir")
        self.play_pause_button.clicked.connect(
            lambda: self._run_player_command("window.toggleVideoPlayback()")
        )
        self.skip_forward_button = self._make_control_button("+10 s")
        self.skip_forward_button.clicked.connect(lambda: self._run_player_command("window.seekVideo(10)"))

        volume_label = QLabel("Volume")
        volume_label.setStyleSheet("font-size: 13px; font-weight: 600; color: #374151;")
        self.volume_slider = QSlider(Qt.Horizontal)
        self.volume_slider.setObjectName("VideoVolume")
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(100)
        self.volume_slider.setFixedWidth(150)
        self.volume_slider.valueChanged.connect(self._set_volume)

        self.fullscreen_button = self._make_control_button("Tela cheia")
        self.fullscreen_button.setObjectName("VideoFullscreenBtn")
        self.fullscreen_button.clicked.connect(self._toggle_fullscreen)

        for button in (
            self.skip_back_button,
            self.play_pause_button,
            self.skip_forward_button,
            self.fullscreen_button,
        ):
            controls_layout.addWidget(button)
        controls_layout.addSpacing(10)
        controls_layout.addWidget(volume_label)
        controls_layout.addWidget(self.volume_slider)
        controls_layout.addStretch()
        self.content_layout.addWidget(self.controls)
        for widget in (
            self.controls,
            self.skip_back_button,
            self.play_pause_button,
            self.skip_forward_button,
            self.fullscreen_button,
            self.volume_slider,
        ):
            widget.setMouseTracking(True)
        root.addWidget(content, 1)

        self._poll_timer = QTimer(self)
        self._poll_timer.setInterval(750)
        self._poll_timer.timeout.connect(self._poll_player_status)

        self._controls_hide_timer = QTimer(self)
        self._controls_hide_timer.setSingleShot(True)
        self._controls_hide_timer.setInterval(3000)
        self._controls_hide_timer.timeout.connect(self.controls.hide)

        self._application = QApplication.instance()
        if self._application is not None:
            self._application.installEventFilter(self)

        self._escape_shortcut = QShortcut(QKeySequence(Qt.Key_Escape), self)
        self._escape_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._escape_shortcut.activated.connect(self._leave_fullscreen)

        self._set_controls_enabled(False)

    def set_video(
        self,
        video_url: str,
        course_title: str,
        lesson_title: str,
        duration_minutes: int,
        lesson_id: int,
    ) -> None:
        self._leave_fullscreen()
        self._controls_hide_timer.stop()
        self._is_playing = False
        self._return_pending = False
        self._lesson_id = lesson_id
        self._completion_emitted = False
        self.controls.show()
        self.course_title_label.setText(course_title)
        self.lesson_title_label.setText(lesson_title)
        self.duration_label.setText(f"{duration_minutes} min  •  Aula em vídeo")
        self.status_label.setText("Reprodução integrada do YouTube")
        self._video_id = youtube_video_id(video_url)

        if self._video_id is None:
            self.video_stack.setCurrentWidget(self.empty_state)
            self._set_controls_enabled(False)
            self._poll_timer.stop()
            return

        self.video_stack.setCurrentWidget(self.web_view)
        self._set_controls_enabled(True)
        self.volume_slider.setValue(100)
        self.play_pause_button.setText("▶  Reproduzir")
        self.web_view.setHtml(
            self._build_player_html(self._video_id),
            QUrl(f"{_PLAYER_ORIGIN}/"),
        )
        self._poll_timer.start()

    @staticmethod
    def _make_control_button(text: str) -> QPushButton:
        button = QPushButton(text)
        button.setObjectName("VideoControlBtn")
        button.setCursor(QCursor(Qt.PointingHandCursor))
        return button

    @staticmethod
    def _build_player_html(video_id: str) -> str:
        video_id_json = json.dumps(video_id)
        origin_json = json.dumps(_PLAYER_ORIGIN)
        return f"""<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>
    html, body, #player-container {{
      width: 100%; height: 100%; margin: 0; padding: 0;
      overflow: hidden; background: #000;
    }}
    #player-container {{ position: relative; }}
    #player {{ position: absolute; inset: 0; }}
  </style>
</head>
<body>
  <div id="player-container"><div id="youtube-player"></div></div>
  <script>
    const videoId = {video_id_json};
    let player = null;
    window.playerReady = false;
    window.playerError = 0;

    function onYouTubeIframeAPIReady() {{
      player = new YT.Player("youtube-player", {{
        width: "100%",
        height: "100%",
        videoId: videoId,
        playerVars: {{
          autoplay: 0,
          controls: 0,
          enablejsapi: 1,
          fs: 0,
          cc_lang_pref: "pt",
          origin: {origin_json},
          playsinline: 1,
          rel: 0
        }},
        events: {{
          onReady: function(event) {{
            window.playerReady = true;
            event.target.setVolume(100);
          }},
          onError: function(event) {{
            window.playerError = event.data;
          }},
          onStateChange: function(event) {{
            if (event.data === YT.PlayerState.ENDED) {{
              window.playerEnded = true;
            }}
          }}
        }}
      }});
    }}

    window.playerEnded = false;
    window.toggleVideoPlayback = function() {{
      if (!window.playerReady) return;
      if (player.getPlayerState() === YT.PlayerState.PLAYING) {{
        player.pauseVideo();
      }} else {{
        player.playVideo();
      }}
    }};
    window.pauseVideo = function() {{
      if (!window.playerReady || !player) return;
      player.pauseVideo();
    }};
    window.seekVideo = function(seconds) {{
      if (!window.playerReady) return;
      player.seekTo(Math.max(0, player.getCurrentTime() + seconds), true);
    }};
    window.setVideoVolume = function(volume) {{
      if (!window.playerReady) return;
      if (volume === 0) {{
        player.mute();
      }} else {{
        player.unMute();
        player.setVolume(volume);
      }}
    }};
    window.getVideoStatus = function() {{
      if (!window.playerReady) {{
        return {{state: -1, volume: 100, error: window.playerError, ended: window.playerEnded}};
      }}
      return {{
        state: player.getPlayerState(),
        volume: player.isMuted() ? 0 : player.getVolume(),
        error: window.playerError,
        ended: window.playerEnded
      }};
    }};

    const apiScript = document.createElement("script");
    apiScript.src = "https://www.youtube.com/iframe_api";
    apiScript.onerror = function() {{
      window.playerError = "api";
    }};
    document.head.appendChild(apiScript);
  </script>
</body>
</html>"""

    def _run_player_command(self, command: str) -> None:
        if self._video_id:
            self.web_view.page().runJavaScript(command)

    def _go_back(self) -> None:
        self._poll_timer.stop()
        if self._return_pending:
            return
        self._return_pending = True

        if self._video_id is None:
            self._finish_back_navigation(None)
            return

        self.web_view.page().runJavaScript(
            "JSON.stringify(window.getVideoStatus ? window.getVideoStatus() : null)",
            self._finish_back_navigation,
        )

    def _finish_back_navigation(self, status: object) -> None:
        self._update_player_status(status)

        self._poll_timer.stop()
        self._controls_hide_timer.stop()
        self._is_playing = False
        self._run_player_command("if (window.pauseVideo) window.pauseVideo()")
        self._leave_fullscreen()
        self.go_back.emit()

    def _set_volume(self, volume: int) -> None:
        self._run_player_command(f"window.setVideoVolume({volume})")

    def _set_controls_enabled(self, enabled: bool) -> None:
        for button in (self.skip_back_button, self.play_pause_button, self.skip_forward_button):
            button.setEnabled(enabled)
        self.volume_slider.setEnabled(enabled)
        self.fullscreen_button.setEnabled(enabled)

    def eventFilter(self, watched, event) -> bool:
        if event.type() in (QEvent.Type.MouseMove, QEvent.Type.MouseButtonPress):
            watched_widget = watched if isinstance(watched, QWidget) else None
            if watched_widget is not None and (
                watched_widget is self.web_view
                or self.web_view.isAncestorOf(watched_widget)
                or watched_widget is self.controls
                or self.controls.isAncestorOf(watched_widget)
            ):
                self._show_controls()
        return super().eventFilter(watched, event)

    def _enable_video_mouse_tracking(self, _loaded: bool) -> None:
        for widget in self.web_view.findChildren(QWidget):
            widget.setMouseTracking(True)

    def _show_controls(self) -> None:
        self.controls.show()
        if self._is_playing:
            self._controls_hide_timer.start()

    def _poll_player_status(self) -> None:
        if not self._video_id:
            return
        self.web_view.page().runJavaScript(
            "JSON.stringify(window.getVideoStatus ? window.getVideoStatus() : null)",
            self._update_player_status,
        )

    def _update_player_status(self, status: object) -> None:
        if isinstance(status, str):
            try:
                status = json.loads(status)
            except json.JSONDecodeError as exc:
                self.status_label.setText("Não foi possível consultar o estado do vídeo.")
                print(f"[VideoPlayerView] Erro ao interpretar estado do player: {exc}")
                return

        if not isinstance(status, dict):
            return

        error = status.get("error")
        if error:
            self._is_playing = False
            self._controls_hide_timer.stop()
            self.controls.show()
            self.status_label.setText(
                "Não foi possível reproduzir o vídeo. Confirme se ele está disponível "
                "e permite incorporação no YouTube."
            )
            return

        is_playing = status.get("state") == 1
        if is_playing != self._is_playing:
            self._is_playing = is_playing
            if is_playing:
                self._show_controls()
            else:
                self._controls_hide_timer.stop()
                self.controls.show()

        self.status_label.setText("Reprodução integrada do YouTube")
        if (
            status.get("ended") is True
            and not self._completion_emitted
            and self._video_id is not None
            and self._lesson_id is not None
        ):
            self._completion_emitted = True
            self.video_finished.emit(self._lesson_id)
        self.play_pause_button.setText(
            "⏸  Pausar" if status.get("state") == 1 else "▶  Reproduzir"
        )
        volume = status.get("volume")
        if isinstance(volume, (int, float)):
            volume_value = round(volume)
            if self.volume_slider.value() != volume_value:
                self.volume_slider.blockSignals(True)
                self.volume_slider.setValue(volume_value)
                self.volume_slider.blockSignals(False)

    def _toggle_fullscreen(self) -> None:
        if self._is_fullscreen:
            self._leave_fullscreen()
        else:
            self._enter_fullscreen()

    def _enter_fullscreen(self) -> None:
        if not self._is_fullscreen:
            window = self.window()
            self._window_was_maximized = window.isMaximized()
            self._is_fullscreen = True
            self.header.hide()
            self.content_layout.setContentsMargins(0, 0, 0, 0)
            window.showFullScreen()

        self._show_controls()
        self.fullscreen_button.setText("Sair da tela cheia")

    def _leave_fullscreen(self) -> None:
        if not self._is_fullscreen:
            return

        self._is_fullscreen = False
        self.header.show()
        self._show_controls()
        self.content_layout.setContentsMargins(36, 28, 36, 28)
        self.fullscreen_button.setText("Tela cheia")

        if self._window_was_maximized:
            self.window().showMaximized()
        else:
            self.window().showNormal()


def youtube_video_id(video_url: str) -> Optional[str]:
    try:
        parsed = urlparse(video_url.strip())
        hostname = (parsed.hostname or "").lower()
    except ValueError:
        return None

    if parsed.scheme not in {"http", "https"}:
        return None

    youtube_hosts = {
        "youtube.com",
        "www.youtube.com",
        "m.youtube.com",
        "youtube-nocookie.com",
        "www.youtube-nocookie.com",
    }
    video_id = ""

    if hostname in {"youtu.be", "www.youtu.be"}:
        path_parts = [part for part in parsed.path.split("/") if part]
        video_id = path_parts[0] if path_parts else ""
    elif hostname in youtube_hosts:
        if parsed.path.rstrip("/") == "/watch":
            video_id = parse_qs(parsed.query).get("v", [""])[0]
        else:
            path_parts = [part for part in parsed.path.split("/") if part]
            if len(path_parts) >= 2 and path_parts[0] in {"embed", "shorts", "live"}:
                video_id = path_parts[1]

    return video_id if re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id) else None
