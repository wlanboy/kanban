from collections.abc import Callable
from typing import Any, ClassVar

from textual.app import App
from textual.binding import BindingType
from textual.screen import Screen

from screens.help_screen import HelpScreen
from screens.main_screen import MainScreen


class KanbanApp(App):
    TITLE = "KanbanTabs"
    CSS_PATH = "app.tcss"
    SCREENS: ClassVar[dict[str, Callable[[], Screen[Any]]]] = {"help": HelpScreen}
    BINDINGS: ClassVar[list[BindingType]] = [
        ("q", "quit", "Beenden"),
        ("question_mark", "push_screen('help')", "Hilfe"),
    ]

    def on_mount(self) -> None:
        self.push_screen(MainScreen())


def main() -> None:
    KanbanApp().run()


if __name__ == "__main__":
    main()
