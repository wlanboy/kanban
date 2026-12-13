import pytest

from kanban import actions
from kanban.model import Severity, Workspace


@pytest.fixture
def ws() -> Workspace:
    ws = Workspace()
    for name in ("todo", "doing", "done"):
        actions.add_lane(ws, name)
    actions.add_card(ws, 0, "eins")
    actions.add_card(ws, 0, "zwei")
    actions.add_card(ws, 2, "drei")
    return ws


def names(ws: Workspace) -> list[list[str]]:
    return [[c.Name for c in lane.Items] for lane in ws.Lanes]


def test_add_card_vergibt_fortlaufende_ids(ws: Workspace) -> None:
    card = actions.add_card(ws, 1, "vier", Severity.HIGH, "beschreibung", "2026-12-24")
    assert card.ID == 4
    assert ws.NextID == 5
    assert (card.Description, card.DueDate) == ("beschreibung", "2026-12-24")


@pytest.mark.parametrize("name", ["", " ", "x", " x "])
def test_zu_kurze_namen_werden_abgelehnt(ws: Workspace, name: str) -> None:
    with pytest.raises(ValueError):
        actions.add_card(ws, 0, name)
    with pytest.raises(ValueError):
        actions.add_lane(ws, name)
    with pytest.raises(ValueError):
        actions.rename_card(ws, 1, name)


def test_namen_werden_gekuerzt(ws: Workspace) -> None:
    card = actions.add_card(ws, 0, "a" * 30)
    assert len(card.Name) == actions.MAX_NAME_LENGTH


def test_move_next_in_letzter_lane_behaelt_card(ws: Workspace) -> None:
    actions.move_card_next(ws, 3)
    assert names(ws) == [["eins", "zwei"], [], ["drei"]]


def test_move_prev_in_erster_lane_behaelt_card(ws: Workspace) -> None:
    actions.move_card_prev(ws, 1)
    assert names(ws) == [["eins", "zwei"], [], ["drei"]]


def test_move_next_und_prev(ws: Workspace) -> None:
    actions.move_card_next(ws, 1)
    assert names(ws) == [["zwei"], ["eins"], ["drei"]]
    actions.move_card_prev(ws, 1)
    assert names(ws) == [["zwei", "eins"], [], ["drei"]]


@pytest.mark.parametrize("target", [-1, 3, 0])
def test_move_to_ungueltiges_oder_gleiches_ziel_aendert_nichts(ws: Workspace, target: int) -> None:
    actions.move_card_to(ws, 1, target)
    assert names(ws) == [["eins", "zwei"], [], ["drei"]]


def test_move_up_down_an_den_raendern(ws: Workspace) -> None:
    actions.move_card_up(ws, 1)
    assert names(ws)[0] == ["eins", "zwei"]
    actions.move_card_down(ws, 1)
    assert names(ws)[0] == ["zwei", "eins"]
    actions.move_card_down(ws, 1)
    assert names(ws)[0] == ["zwei", "eins"]


def test_cycle_severity_laeuft_rund(ws: Workspace) -> None:
    seen = []
    for _ in range(4):
        actions.cycle_severity(ws, 1)
        loc = actions.find_card(ws, 1)
        assert loc
        seen.append(loc.card.Severity)
    assert seen == [Severity.MEDIUM, Severity.HIGH, Severity.LOW, Severity.MEDIUM]


def test_archive_card_merkt_lane(ws: Workspace) -> None:
    archived = actions.archive_card(ws, 3)
    assert archived is not None
    assert archived.LaneName == "done"
    assert actions.find_card(ws, 3) is None
    assert actions.archive_card(ws, 99) is None


def test_unbekannte_card_id_aendert_nichts(ws: Workspace) -> None:
    before = names(ws)
    for fn in (actions.move_card_next, actions.move_card_prev, actions.move_card_up,
               actions.move_card_down, actions.cycle_severity):
        fn(ws, 99)
    actions.move_card_to(ws, 99, 1)
    assert names(ws) == before


def test_undo_stack_haelt_unabhaengige_kopien(ws: Workspace) -> None:
    stack = actions.UndoStack(max_size=2)
    archive: list = []
    stack.push(ws, archive)
    actions.move_card_next(ws, 1)
    archive.append("x")
    snapshot = stack.pop()
    assert snapshot is not None
    assert names(snapshot.workspace) == [["eins", "zwei"], [], ["drei"]]
    assert snapshot.archive == []
    assert stack.pop() is None


def test_undo_stack_begrenzt_groesse(ws: Workspace) -> None:
    stack = actions.UndoStack(max_size=2)
    for name in ("a1", "a2", "a3"):
        ws.Name = name
        stack.push(ws, [])
    popped = [s.workspace.Name for s in iter(stack.pop, None)]
    assert popped == ["a3", "a2"]
