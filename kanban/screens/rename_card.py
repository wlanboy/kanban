from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label

from kanban.actions import MAX_NAME_LENGTH, MIN_NAME_LENGTH


class RenameCardScreen(ModalScreen[str | None]):
    def __init__(self, current_name: str) -> None:
        super().__init__()
        self.current_name = current_name

    def compose(self) -> ComposeResult:
        with Vertical(classes="modal-container"):
            yield Label("Card umbenennen", classes="modal-title")
            yield Input(value=self.current_name, max_length=MAX_NAME_LENGTH, id="rename-input")
            yield Label("", id="rename-error", classes="modal-error")
            with Horizontal(classes="modal-buttons"):
                yield Button("Abbrechen", id="cancel")
                yield Button("Speichern", id="confirm", variant="primary")

    def on_mount(self) -> None:
        inp = self.query_one("#rename-input", Input)
        inp.focus()
        inp.cursor_position = len(inp.value)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            self.dismiss(None)
        else:
            self._submit()

    def on_key(self, event) -> None:
        if event.key == "escape":
            self.dismiss(None)
        elif event.key == "enter":
            self._submit()

    def _submit(self) -> None:
        name = self.query_one("#rename-input", Input).value.strip()
        if len(name) < MIN_NAME_LENGTH:
            self.query_one("#rename-error", Label).update(f"Mindestens {MIN_NAME_LENGTH} Zeichen.")
            return
        self.dismiss(name)
