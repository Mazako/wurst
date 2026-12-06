from .course_app import CourseApp, in_kitty
from .screens.menu import MenuScreen

__all__ = ["Wurst", "in_kitty"]


class Wurst(CourseApp):
    TITLE = "Wurst"
    CSS_PATH = "wurst.tcss"

    def on_mount(self) -> None:
        self.push_screen(MenuScreen())
