from typing import Optional

from PySide6.QtCore import QObject, Signal

from models.class_model import CourseClass
from models.course import Course
from models.registry import Enrollment
from models.user import User
from services.course_service import CourseService
from services.registry_service import RegistryService
from views.student.confirmation_view import ConfirmationView
from views.student.course_access_view import CourseAccessView
from views.student.my_courses_view import MyCoursesView
from views.student.video_player_view import VideoPlayerView


class StudentController(QObject):
    open_confirmation_requested = Signal()
    open_access_requested = Signal()
    open_my_courses_requested = Signal()
    open_video_requested = Signal()
    open_home_requested = Signal()

    def __init__(
        self,
        confirmation_view: ConfirmationView,
        access_view: CourseAccessView,
        my_courses_view: MyCoursesView,
        video_player_view: VideoPlayerView,
        course_service: CourseService,
        registry_service: RegistryService,
    ) -> None:
        super().__init__()
        self.confirmation_view = confirmation_view
        self.access_view = access_view
        self.my_courses_view = my_courses_view
        self.video_player_view = video_player_view
        self.course_service = course_service
        self.registry_service = registry_service

        self.current_user: Optional[User] = None
        self.active_course: Optional[Course] = None
        self.active_enrollment: Optional[Enrollment] = None
        self._video_lesson_id: Optional[int] = None
        self._video_enrollment_id: Optional[int] = None

        self.confirmation_view.go_course_access.connect(self.open_active_course)
        self.confirmation_view.go_my_courses.connect(self.open_my_courses)
        self.access_view.go_home.connect(self.open_home_requested.emit)
        self.access_view.go_my_courses.connect(self.open_my_courses)
        self.access_view.lesson_toggled.connect(self.handle_lesson_toggle)
        self.access_view.watch_lesson.connect(self.open_video_player)
        self.video_player_view.video_finished.connect(self.handle_video_finished)
        self.video_player_view.go_back.connect(self._return_to_course_access)
        self.my_courses_view.go_home.connect(self.open_home_requested.emit)
        self.my_courses_view.course_selected.connect(self.open_enrolled_course)

    def set_current_user(self, user: User) -> None:
        self.current_user = user
        self.active_course = None
        self.active_enrollment = None
        self._video_lesson_id = None
        self._video_enrollment_id = None

    def reset_session(self) -> None:
        self.current_user = None
        self.active_course = None
        self.active_enrollment = None
        self._video_lesson_id = None
        self._video_enrollment_id = None

    def confirm_enrollment(self, course: Course, course_class: CourseClass, payment_method: str) -> None:
        if not self.current_user or self.current_user.user_id is None:
            return
        self.active_course = course
        self.active_enrollment = self.registry_service.enroll_student(
            user_id=self.current_user.user_id,
            course_id=course.course_id,
            course_class=course_class.title,
            payment_method=payment_method,
        )
        self.confirmation_view.set_confirmation_data(course, course_class)
        self.open_confirmation_requested.emit()

    def open_my_courses(self) -> None:
        if not self.current_user or self.current_user.user_id is None:
            return

        courses_with_progress: list[tuple[Course, int]] = []
        for enrollment in self.registry_service.get_student_enrollments(self.current_user.user_id):
            course = self.course_service.get_course_by_id(enrollment.course_id)
            if course is None:
                continue
            lessons = self.course_service.get_course_lessons(course.course_id)
            progress_pct = 0
            if enrollment.enrollment_id is not None:
                progress_pct = self.registry_service.calculate_progress_percentage(
                    enrollment.enrollment_id,
                    len(lessons),
                )
            courses_with_progress.append((course, progress_pct))

        self.my_courses_view.set_courses(courses_with_progress)
        self.open_my_courses_requested.emit()

    def open_enrolled_course(self, course_id: int) -> None:
        if not self.current_user or self.current_user.user_id is None:
            return

        enrollment = next(
            (
                item
                for item in self.registry_service.get_student_enrollments(self.current_user.user_id)
                if item.course_id == course_id
            ),
            None,
        )
        course = self.course_service.get_course_by_id(course_id)
        if enrollment is None or course is None:
            return

        self.active_enrollment = enrollment
        self.active_course = course
        self._display_active_course()

    def open_active_course(self) -> None:
        if not self.current_user or self.current_user.user_id is None:
            return

        if not self.active_course or not self.active_enrollment:
            enrollments = self.registry_service.get_student_enrollments(self.current_user.user_id)
            if not enrollments:
                return
            self.active_enrollment = enrollments[-1]
            self.active_course = self.course_service.get_course_by_id(self.active_enrollment.course_id)

        self._display_active_course()

    def _display_active_course(self) -> None:
        if not self.active_course or not self.active_enrollment or self.active_enrollment.enrollment_id is None:
            return

        lessons = self.course_service.get_course_lessons(self.active_course.course_id)
        completed_ids = self.registry_service.get_completed_lesson_ids(self.active_enrollment.enrollment_id)
        pct = self.registry_service.calculate_progress_percentage(
            self.active_enrollment.enrollment_id,
            len(lessons),
        )
        self.access_view.set_course_data(self.active_course, lessons, completed_ids, pct)
        self.open_access_requested.emit()

    def handle_lesson_toggle(self, lesson_id: int, completed: bool) -> None:
        if not self.active_course or not self.active_enrollment or self.active_enrollment.enrollment_id is None:
            return
        self.registry_service.set_lesson_completed(
            enrollment_id=self.active_enrollment.enrollment_id,
            lesson_id=lesson_id,
            completed=completed,
        )
        self.access_view.update_lesson_completion(lesson_id, completed)
        lessons = self.course_service.get_course_lessons(self.active_course.course_id)
        pct = self.registry_service.calculate_progress_percentage(
            self.active_enrollment.enrollment_id,
            len(lessons),
        )
        self.access_view.update_progress(pct)

    def open_video_player(
        self,
        video_url: str,
        course_title: str,
        lesson_title: str,
        duration_minutes: int,
        lesson_id: int,
    ) -> None:
        self._video_lesson_id = lesson_id
        self._video_enrollment_id = (
            self.active_enrollment.enrollment_id
            if self.active_enrollment is not None
            else None
        )
        self.video_player_view.set_video(
            video_url,
            course_title,
            lesson_title,
            duration_minutes,
            lesson_id,
        )
        self.open_video_requested.emit()

    def handle_video_finished(self, lesson_id: int) -> None:
        if (
            lesson_id != self._video_lesson_id
            or self._video_enrollment_id is None
            or self.active_enrollment is None
            or self.active_enrollment.enrollment_id != self._video_enrollment_id
        ):
            return

        self.handle_lesson_toggle(lesson_id, True)

    def _return_to_course_access(self) -> None:
        self._video_lesson_id = None
        self._video_enrollment_id = None
        self.open_access_requested.emit()
