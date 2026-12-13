from collections.abc import Callable
from typing import ClassVar

from textual import events
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.reactive import reactive
from textual.screen import Screen
from textual.widgets import Button, Header, Input

from kanban import actions, store
from kanban.actions import UndoStack
from kanban.model import ArchivedCard, Card, Severity, Workspace
from kanban.screens.add_card import AddCardScreen
from kanban.screens.add_lane import AddLaneScreen
from kanban.screens.archive_screen import ArchiveScreen
from kanban.screens.confirm import ConfirmScreen
from kanban.screens.edit_description import EditDescriptionScreen
from kanban.screens.move_card import MoveCardScreen
from kanban.screens.rename_card import RenameCardScreen
from kanban.screens.set_due_date import SetDueDateScreen
from kanban.screens.switch_project import ARCHIVE_SENTINEL, SwitchProjectScreen
from kanban.widgets.board import BoardView
from kanban.widgets.card import CardWidget
from kanban.widgets.lane import LaneWidget
from kanban.widgets.statusbar import StatusBar


class MainScreen(Screen):
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("e",         "toggle_edit",      "Bearbeiten",      show=False),
        Binding("n",         "add_card",         "Card anlegen"),
        Binding("u",         "undo",             "Undo"),
        Binding("slash",     "search",           "Suche"),
        Binding("p",         "switch_project",   "Projekt"),
        Binding("right,l",   "move_next",        "Weiter",          show=False),
        Binding("left,h",    "move_prev",        "Zurück",          show=False),
        Binding("d",         "archive_card",     "Archivieren",     show=False),
        Binding("a",         "add_lane",         "Lane anlegen",    show=False),
        Binding("D",         "delete_lane",      "Lane löschen",    show=False),
        Binding("s",         "cycle_sev",        "Priorität",       show=False),
        Binding("m",         "move_card",        "Verschieben",     show=False),
        Binding("r",         "rename_card",      "Umbenennen",      show=False),
        Binding("o",         "edit_description", "Beschreibung",    show=False),
        Binding("f",         "set_due_date",     "Fälligkeit",      show=False),
        Binding("j",         "focus_next",       "Nächste Card",    show=False),
        Binding("k",         "focus_prev",       "Vorherige Card",  show=False),
        Binding("up",        "move_card_up",     "Card nach oben",  show=False),
        Binding("down",      "move_card_down",   "Card nach unten", show=False),
    ]

    edit_mode: reactive[bool] = reactive(False)

    def __init__(self, path: str | None = None) -> None:
        super().__init__()
        self.current_path: str = path or str(store.STORAGE_FILE)
        self.undo_stack = UndoStack()
        # Ist eine Datei kaputt, steht hier der Grund. Dann wird nichts gespeichert,
        # damit die Datei des Users nicht mit leeren Daten überschrieben wird.
        self._board_error: str | None = None
        self._archive_error: str | None = None
        try:
            self.workspace: Workspace = store.load_from(self.current_path)
        except store.StoreError as e:
            self.workspace = Workspace()
            self._board_error = str(e)
        try:
            self.archive: list[ArchivedCard] = store.load_archive()
        except store.StoreError as e:
            self.archive = []
            self._archive_error = str(e)

    def compose(self) -> ComposeResult:
        yield Header()
        yield BoardView(self.workspace)
        yield Input(placeholder="Suche... (Escape zum Schließen)", id="search-bar", classes="search-bar")
        yield StatusBar()

    def on_mount(self) -> None:
        self.app.sub_title = self.workspace.Name
        self._update_statusbar()
        for error in (self._board_error, self._archive_error):
            if error:
                self.notify(f"{error}\nÄnderungen werden nicht gespeichert.", severity="error", timeout=30)

    # --- helpers ---

    @property
    def board(self) -> BoardView:
        return self.query_one(BoardView)

    def _focused_card(self) -> Card | None:
        card_id = self.board.focused_card_id()
        if card_id is None:
            return None
        loc = actions.find_card(self.workspace, card_id)
        return loc.card if loc else None

    def _board_writable(self) -> bool:
        if self._board_error:
            self.notify("Board-Datei ist beschädigt, Änderungen sind gesperrt.", severity="error")
            return False
        return True

    def _refresh(self, focus_card_id: int | None = None) -> None:
        self.call_next(self.board.refresh_board, self.workspace, focus_card_id)

    def _mutate(self, fn: Callable[..., object], *args: object, focus: int | None = None) -> None:
        if not self._board_writable():
            return
        self.undo_stack.push(self.workspace, self.archive)
        fn(self.workspace, *args)
        store.save_to(self.workspace, self.current_path)
        self._refresh(focus)

    def _mutate_card(self, fn: Callable[..., object], card_id: int, *args: object) -> None:
        self._mutate(fn, card_id, *args, focus=card_id)

    # --- edit mode and statusbar ---

    def action_toggle_edit(self) -> None:
        self.edit_mode = not self.edit_mode

    def watch_edit_mode(self, edit_mode: bool) -> None:
        self.board.set_edit_mode(edit_mode)
        self.query_one(StatusBar).set_edit_mode(edit_mode)
        self._update_statusbar()

    def _update_statusbar(self) -> None:
        bar = self.query_one(StatusBar)
        focused = self.app.focused
        if isinstance(focused, CardWidget):
            bar.set_context_card(self.edit_mode)
        elif isinstance(focused, LaneWidget):
            bar.set_context_lane(self.edit_mode)
        else:
            bar.set_context_global(self.edit_mode)

    def on_descendant_focus(self, event: events.DescendantFocus) -> None:
        # Focus selbst bubbelt nicht, DescendantFocus schon.
        self._update_statusbar()

    # --- cards ---

    def _open_add_card(self, lane_idx: int, template: ArchivedCard | None = None) -> None:
        if not self.workspace.Lanes:
            self.notify("Zuerst eine Lane anlegen (e, dann a).", severity="warning")
            return

        def on_result(result: tuple[int, str, Severity] | None) -> None:
            if not result:
                return
            idx, name, severity = result
            description = template.Description if template else ""
            due_date = template.DueDate if template else ""
            new_id = self.workspace.NextID
            self._mutate(actions.add_card, idx, name, severity, description, due_date, focus=new_id)

        self.app.push_screen(
            AddCardScreen(
                self.workspace,
                default_lane_index=lane_idx,
                prefill_name=template.Name if template else "",
                prefill_severity=template.Severity if template else Severity.LOW,
            ),
            on_result,
        )

    def action_add_card(self) -> None:
        self._open_add_card(self.board.focused_lane_index() or 0)

    def action_archive_card(self) -> None:
        card_id = self.board.focused_card_id()
        lane_idx = self.board.focused_lane_index()
        if card_id is None or lane_idx is None:
            return
        if not self._board_writable():
            return
        if self._archive_error:
            self.notify("Archiv-Datei ist beschädigt, Archivieren ist gesperrt.", severity="error")
            return
        loc = actions.find_card(self.workspace, card_id)
        pos = loc.position if loc else 0

        def on_confirm(ok: bool | None) -> None:
            if not ok:
                return
            self.undo_stack.push(self.workspace, self.archive)
            archived = actions.archive_card(self.workspace, card_id)
            if archived:
                self.archive.append(archived)
                store.save_archive(self.archive)
            store.save_to(self.workspace, self.current_path)
            remaining = self.workspace.Lanes[lane_idx].Items
            self._refresh(remaining[min(pos, len(remaining) - 1)].ID if remaining else None)

        self.app.push_screen(ConfirmScreen("Card archivieren?", "Archivieren"), on_confirm)

    def action_move_next(self) -> None:
        if (card := self._focused_card()) is not None:
            self._mutate_card(actions.move_card_next, card.ID)

    def action_move_prev(self) -> None:
        if (card := self._focused_card()) is not None:
            self._mutate_card(actions.move_card_prev, card.ID)

    def action_move_card_up(self) -> None:
        if (card := self._focused_card()) is not None:
            self._mutate_card(actions.move_card_up, card.ID)

    def action_move_card_down(self) -> None:
        if (card := self._focused_card()) is not None:
            self._mutate_card(actions.move_card_down, card.ID)

    def action_cycle_sev(self) -> None:
        if (card := self._focused_card()) is not None:
            self._mutate_card(actions.cycle_severity, card.ID)

    def action_move_card(self) -> None:
        card = self._focused_card()
        lane_idx = self.board.focused_lane_index()
        if card is None or lane_idx is None:
            return
        card_id = card.ID

        def on_result(target: int | None) -> None:
            if target is not None and target != lane_idx:
                self._mutate_card(actions.move_card_to, card_id, target)

        self.app.push_screen(MoveCardScreen(self.workspace, card, lane_idx), on_result)

    def action_rename_card(self) -> None:
        card = self._focused_card()
        if card is None:
            return
        card_id = card.ID

        def on_result(new_name: str | None) -> None:
            if new_name:
                self._mutate_card(actions.rename_card, card_id, new_name)

        self.app.push_screen(RenameCardScreen(card.Name), on_result)

    def action_edit_description(self) -> None:
        card = self._focused_card()
        if card is None:
            return
        card_id = card.ID

        def on_result(description: str | None) -> None:
            if description is not None:
                self._mutate_card(actions.edit_description, card_id, description)

        self.app.push_screen(EditDescriptionScreen(card), on_result)

    def action_set_due_date(self) -> None:
        card = self._focused_card()
        if card is None:
            return
        card_id = card.ID

        def on_result(due_date: str | None) -> None:
            if due_date is not None:
                self._mutate_card(actions.set_due_date, card_id, due_date)

        self.app.push_screen(SetDueDateScreen(card), on_result)

    # --- lanes ---

    def action_add_lane(self) -> None:
        if not self.edit_mode:
            return

        def on_result(name: str | None) -> None:
            if name:
                self._mutate(actions.add_lane, name)

        self.app.push_screen(AddLaneScreen(), on_result)

    def action_delete_lane(self, lane_idx: int | None = None) -> None:
        if not self.edit_mode:
            return
        if lane_idx is None:
            lane_idx = self.board.focused_lane_index()
        if lane_idx is None:
            return
        idx = lane_idx

        def on_confirm(ok: bool | None) -> None:
            if ok:
                self._mutate(actions.delete_lane, idx)

        self.app.push_screen(ConfirmScreen("Lane löschen?"), on_confirm)

    # --- navigation ---

    def action_focus_next(self) -> None:
        self._focus_in_lane(+1)

    def action_focus_prev(self) -> None:
        self._focus_in_lane(-1)

    def _focus_in_lane(self, direction: int) -> None:
        focused = self.app.focused
        if not isinstance(focused, CardWidget):
            self.focus_next(CardWidget)
            return
        lane_idx = self.board.focused_lane_index()
        if lane_idx is None:
            return
        ids = [c.ID for c in self.workspace.Lanes[lane_idx].Items]
        try:
            pos = ids.index(focused.card.ID)
        except ValueError:
            return
        next_pos = pos + direction
        if 0 <= next_pos < len(ids):
            self.board.focus_card(ids[next_pos])

    # --- undo ---

    def action_undo(self) -> None:
        if not self._board_writable():
            return
        snapshot = self.undo_stack.pop()
        if snapshot is None:
            return
        self.workspace = snapshot.workspace
        store.save_to(self.workspace, self.current_path)
        if snapshot.archive != self.archive:
            self.archive = snapshot.archive
            store.save_archive(self.archive)
        self._refresh()

    # --- projects and archive ---

    def action_switch_project(self) -> None:
        try:
            store.load_projects()
        except store.StoreError as e:
            self.notify(f"{e}\nProjektliste ist gesperrt.", severity="error", timeout=15)
            return

        def on_result(result: str | None) -> None:
            if result is None:
                return
            if result == ARCHIVE_SENTINEL:
                self._show_archive()
                return
            if result != self.current_path:
                self._open_project(result)

        self.app.push_screen(SwitchProjectScreen(self.current_path), on_result)

    def _open_project(self, path: str) -> None:
        try:
            workspace = store.load_from(path)
        except store.StoreError as e:
            self.notify(f"{e}\nProjekt wurde nicht geöffnet.", severity="error", timeout=15)
            return
        self.current_path = path
        self.workspace = workspace
        self._board_error = None
        self.undo_stack = UndoStack()
        self.app.sub_title = self.workspace.Name
        self._refresh()

    def _show_archive(self) -> None:
        if self._archive_error:
            self.notify("Archiv-Datei ist beschädigt.", severity="error")
            return

        def on_result(archived: ArchivedCard | None) -> None:
            if archived is not None:
                self._open_add_card(self.board.focused_lane_index() or 0, template=archived)

        self.app.push_screen(ArchiveScreen(self.archive), on_result)

    # --- search ---

    def action_search(self) -> None:
        bar = self.query_one("#search-bar", Input)
        bar.toggle_class("visible")
        if "visible" in bar.classes:
            bar.focus()
        else:
            bar.clear()
            self.board.filter_cards("")

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id == "search-bar":
            self.board.filter_cards(event.value)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "search-bar":
            self.action_search()

    # --- buttons on the board ---

    def on_button_pressed(self, event: Button.Pressed) -> None:
        btn_id = event.button.id or ""
        if btn_id == "add-lane-btn":
            self.action_add_lane()
        elif btn_id.startswith("add-card-"):
            self._open_add_card(int(btn_id.removeprefix("add-card-")))
        elif btn_id.startswith("delete-lane-"):
            self.action_delete_lane(int(btn_id.removeprefix("delete-lane-")))
