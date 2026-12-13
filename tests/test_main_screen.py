"""UI-Tests über Textuals Pilot. Alle Dateien liegen in tmp_path."""

import asyncio
from collections.abc import Awaitable, Callable
from pathlib import Path

import pytest
from textual.pilot import Pilot
from textual.widgets import Label

from kanban import actions, store
from kanban.app import KanbanApp
from kanban.model import Workspace
from kanban.screens.main_screen import MainScreen
from kanban.widgets.card import CardWidget


@pytest.fixture
def files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, Path]:
    paths = {
        "board": tmp_path / "board",
        "archive": tmp_path / "archive",
        "projects": tmp_path / "projects",
    }
    monkeypatch.setattr(store, "STORAGE_FILE", paths["board"])
    monkeypatch.setattr(store, "ARCHIVE_FILE", paths["archive"])
    monkeypatch.setattr(store, "PROJECTS_FILE", paths["projects"])
    return paths


def write_board(path: Path) -> None:
    ws = Workspace()
    actions.add_lane(ws, "todo")
    actions.add_lane(ws, "done")
    actions.add_card(ws, 0, "alpha")
    actions.add_card(ws, 0, "beta")
    store.save_to(ws, path)


def run(scenario: Callable[[KanbanApp, Pilot], Awaitable[None]]) -> None:
    async def main() -> None:
        app = KanbanApp()
        async with app.run_test(size=(140, 40)) as pilot:
            await pilot.pause()
            await scenario(app, pilot)

    asyncio.run(main())


def screen(app: KanbanApp) -> MainScreen:
    assert isinstance(app.screen, MainScreen)
    return app.screen


async def focus_card(app: KanbanApp, pilot: Pilot, card_id: int) -> None:
    for widget in app.screen.query(CardWidget):
        if widget.card.ID == card_id:
            widget.focus()
    await pilot.pause()


def test_kaputtes_board_wird_nicht_ueberschrieben(files: dict[str, Path]) -> None:
    files["board"].write_text("{kaputt")

    async def scenario(app: KanbanApp, pilot: Pilot) -> None:
        await pilot.press("e", "a")
        await pilot.press(*"neu", "enter")
        await pilot.press("u")

    run(scenario)
    assert files["board"].read_text() == "{kaputt"


def test_move_next_in_letzter_lane_behaelt_card(files: dict[str, Path]) -> None:
    write_board(files["board"])

    async def scenario(app: KanbanApp, pilot: Pilot) -> None:
        await focus_card(app, pilot, 1)
        await pilot.press("l", "l")
        assert [c.Name for c in screen(app).workspace.Lanes[1].Items] == ["alpha"]

    run(scenario)
    assert [c.Name for c in store.load_from(files["board"]).Lanes[1].Items] == ["alpha"]


def test_statusbar_folgt_dem_fokus(files: dict[str, Path]) -> None:
    write_board(files["board"])

    async def scenario(app: KanbanApp, pilot: Pilot) -> None:
        await focus_card(app, pilot, 1)
        text = str(app.screen.query_one("#statusbar-text", Label).content)
        assert "Archivieren" in text

    run(scenario)


def test_undo_nach_archivieren_entfernt_card_aus_archiv(files: dict[str, Path]) -> None:
    write_board(files["board"])

    async def scenario(app: KanbanApp, pilot: Pilot) -> None:
        await focus_card(app, pilot, 1)
        await pilot.press("d")
        await pilot.click("#confirm")
        await pilot.pause()
        assert [c.ID for c in store.load_archive()] == [1]
        await pilot.press("u")
        await pilot.pause()

    run(scenario)
    assert store.load_archive() == []
    assert [c.ID for c in store.load_from(files["board"]).Lanes[0].Items] == [1, 2]


def test_suchfilter_bleibt_nach_aenderung_aktiv(files: dict[str, Path]) -> None:
    write_board(files["board"])

    async def scenario(app: KanbanApp, pilot: Pilot) -> None:
        await pilot.press("slash", *"alp")
        await focus_card(app, pilot, 1)
        await pilot.press("s")
        await pilot.pause()
        dimmed = {w.card.Name: w.has_class("dimmed") for w in app.screen.query(CardWidget)}
        assert dimmed == {"alpha": False, "beta": True}

    run(scenario)


def test_fokus_bleibt_nach_aenderung_auf_der_card(files: dict[str, Path]) -> None:
    write_board(files["board"])

    async def scenario(app: KanbanApp, pilot: Pilot) -> None:
        await focus_card(app, pilot, 2)
        await pilot.press("s", "l")
        await pilot.pause()
        assert isinstance(app.focused, CardWidget)
        assert app.focused.card.ID == 2

    run(scenario)
