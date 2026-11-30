from typing import List, Tuple

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from models.course import Course
from resources.icons.vector_assets import create_course_pixmap
from views.widgets import make_nav_pill


class MyCoursesView(QWidget):
    go_home = Signal()
    course_selected = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("RootPage")

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        topbar = QFrame()
        topbar.setObjectName("SubTopBar")
        topbar.setFixedHeight(68)
        top_layout = QHBoxLayout(topbar)
        top_layout.setContentsMargins(28, 0, 32, 0)

        title = QLabel("Meus cursos")
        title.setStyleSheet("font-size: 17px; font-weight: 700; color: #18181B;")

        nav_home = make_nav_pill("🏠  Início")
        nav_home.clicked.connect(self.go_home.emit)
        nav_courses = make_nav_pill("📖  Meus cursos", active=True)

        top_layout.addWidget(title)
        top_layout.addStretch()
        top_layout.addWidget(nav_home)
        top_layout.addWidget(nav_courses)
        root.addWidget(topbar)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        content.setObjectName("ScrollContent")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(40, 34, 40, 48)
        content_layout.setAlignment(Qt.AlignTop)

        inner = QWidget()
        inner.setMaximumWidth(1000)
        self.course_list_layout = QVBoxLayout(inner)
        self.course_list_layout.setContentsMargins(0, 0, 0, 0)
        self.course_list_layout.setSpacing(16)

        center_row = QHBoxLayout()
        center_row.addStretch()
        center_row.addWidget(inner, 1)
        center_row.addStretch()
        content_layout.addLayout(center_row)

        scroll.setWidget(content)
        root.addWidget(scroll, 1)

    def set_courses(self, courses: List[Tuple[Course, int]]) -> None:
        while self.course_list_layout.count():
            item = self.course_list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not courses:
            empty = QLabel("Você ainda não está matriculado em nenhum curso.")
            empty.setAlignment(Qt.AlignCenter)
            empty.setStyleSheet("font-size: 15px; color: #6B7280; padding: 28px;")
            self.course_list_layout.addWidget(empty)
            return

        for course, progress_pct in courses:
            self.course_list_layout.addWidget(self._create_course_card(course, progress_pct))

    def _create_course_card(self, course: Course, progress_pct: int) -> QFrame:
        card = QFrame()
        card.setObjectName("CourseCard")
        card_layout = QHBoxLayout(card)
        card_layout.setContentsMargins(18, 16, 18, 16)
        card_layout.setSpacing(18)

        image = QLabel()
        image.setFixedSize(150, 100)
        image.setPixmap(create_course_pixmap(course.art_key, 150, 100, radius=12))
        card_layout.addWidget(image)

        details = QVBoxLayout()
        details.setSpacing(7)

        title = QLabel(course.name)
        title.setWordWrap(True)
        title.setStyleSheet("font-size: 17px; font-weight: 700; color: #18181B;")
        details.addWidget(title)

        summary = QLabel(course.summary or course.description)
        summary.setWordWrap(True)
        summary.setStyleSheet("font-size: 13px; color: #6B7280;")
        details.addWidget(summary)

        meta = QLabel(course.formatted_meta)
        meta.setStyleSheet("font-size: 12px; color: #6B7280;")
        details.addWidget(meta)

        progress_row = QHBoxLayout()
        progress_row.setSpacing(10)
        progress_label = QLabel(f"{progress_pct}% concluído")
        progress_label.setStyleSheet("font-size: 12px; font-weight: 600; color: #374151;")
        progress_bar = QProgressBar()
        progress_bar.setObjectName("CourseProgress")
        progress_bar.setTextVisible(False)
        progress_bar.setRange(0, 100)
        progress_bar.setValue(progress_pct)
        progress_row.addWidget(progress_label)
        progress_row.addWidget(progress_bar, 1)
        details.addLayout(progress_row)

        card_layout.addLayout(details, 1)

        access_button = QPushButton("Acessar curso")
        access_button.setObjectName("PrimaryBtn")
        access_button.setCursor(QCursor(Qt.PointingHandCursor))
        access_button.clicked.connect(
            lambda _=False, course_id=course.course_id: self.course_selected.emit(course_id)
        )
        card_layout.addWidget(access_button)
        return card
