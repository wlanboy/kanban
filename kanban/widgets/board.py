from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.widget import Widget
from textual.widgets import Button

from kanban.model import Workspace
from kanban.widgets.card import CardWidget
from kanban.widgets.lane import LaneWidget


class BoardView(Widget):
    DEFAULT_CSS = "BoardView { height: 1fr; overflow-x: auto; }"

    def __init__(self, workspace: Workspace) -> None:
        super().__init__()
        self.workspace = workspace
        self._filter = ""

    def compose(self) -> ComposeResult:
        with Horizontal():
            for i, lane in enumerate(self.workspace.Lanes):
                yield LaneWidget(lane, lane_index=i)
            yield Button("+ Lane", id="add-lane-btn", classes="add-lane-column")

    def set_edit_mode(self, edit_mode: bool) -> None:
        self.set_class(edit_mode, "edit-mode")

    async def refresh_board(self, workspace: Workspace, focus_card_id: int | None = None) -> None:
        """Baut das Board neu auf und setzt Filter und Fokus erst, wenn die neuen Cards gemountet sind."""
        self.workspace = workspace
        await self.recompose()
        self._apply_filter()
        if focus_card_id is not None:
            self.focus_card(focus_card_id)

    def focus_card(self, card_id: int) -> None:
        for widget in self.query(CardWidget):
            if widget.card.ID == card_id:
                widget.focus()
                return

    def filter_cards(self, query: str) -> None:
        self._filter = query.lower()
        self._apply_filter()

    def _apply_filter(self) -> None:
        q = self._filter
        for card_widget in self.query(CardWidget):
            card_widget.set_class(bool(q) and q not in card_widget.card.Name.lower(), "dimmed")

    def focused_card_id(self) -> int | None:
        focused = self.app.focused
        if isinstance(focused, CardWidget):
            return focused.card.ID
        return None

    def focused_lane_index(self) -> int | None:
        widget = self.app.focused
        while widget is not None:
            if isinstance(widget, LaneWidget):
                return widget.lane_index
            widget = widget.parent  # type: ignore[assignment]
        return None
