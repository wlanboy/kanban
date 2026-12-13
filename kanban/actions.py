import uuid
from copy import deepcopy
from dataclasses import dataclass

from kanban.model import ArchivedCard, Card, Lane, Severity, Workspace

MAX_NAME_LENGTH = 20
MIN_NAME_LENGTH = 2


@dataclass
class Snapshot:
    workspace: Workspace
    archive: list[ArchivedCard]


class UndoStack:
    """Hält Kopien von Board und Archiv, damit Undo auch das Archivieren rückgängig macht."""

    def __init__(self, max_size: int = 20) -> None:
        self._stack: list[Snapshot] = []
        self._max = max_size

    def push(self, ws: Workspace, archive: list[ArchivedCard]) -> None:
        self._stack.append(Snapshot(deepcopy(ws), deepcopy(archive)))
        if len(self._stack) > self._max:
            self._stack.pop(0)

    def pop(self) -> Snapshot | None:
        return self._stack.pop() if self._stack else None


@dataclass
class CardLocation:
    lane_index: int
    position: int
    card: Card


def find_card(ws: Workspace, card_id: int) -> CardLocation | None:
    for lane_index, lane in enumerate(ws.Lanes):
        for position, card in enumerate(lane.Items):
            if card.ID == card_id:
                return CardLocation(lane_index, position, card)
    return None


def _clean_name(name: str, kind: str) -> str:
    name = name.strip()[:MAX_NAME_LENGTH]
    if len(name) < MIN_NAME_LENGTH:
        raise ValueError(f"{kind}-Name muss mindestens {MIN_NAME_LENGTH} Zeichen haben.")
    return name


def add_lane(ws: Workspace, name: str) -> None:
    ws.Lanes.append(Lane(UUID=str(uuid.uuid4()), Name=_clean_name(name, "Lane")))


def delete_lane(ws: Workspace, lane_index: int) -> None:
    ws.Lanes.pop(lane_index)


def add_card(
    ws: Workspace,
    lane_index: int,
    name: str,
    severity: Severity = Severity.LOW,
    description: str = "",
    due_date: str = "",
) -> Card:
    card = Card(
        ID=ws.NextID,
        Name=_clean_name(name, "Card"),
        Severity=severity,
        Description=description,
        DueDate=due_date,
    )
    ws.NextID += 1
    ws.Lanes[lane_index].Items.append(card)
    return card


def archive_card(ws: Workspace, card_id: int) -> ArchivedCard | None:
    loc = find_card(ws, card_id)
    if loc is None:
        return None
    lane = ws.Lanes[loc.lane_index]
    card = lane.Items.pop(loc.position)
    return ArchivedCard(
        ID=card.ID,
        Name=card.Name,
        Severity=card.Severity,
        Description=card.Description,
        LaneName=lane.Name,
        DueDate=card.DueDate,
    )


def move_card_to(ws: Workspace, card_id: int, target_lane_index: int) -> None:
    """Hängt die Card an die Ziel-Lane an. Ungültige Ziele ändern nichts."""
    if not 0 <= target_lane_index < len(ws.Lanes):
        return
    loc = find_card(ws, card_id)
    if loc is None or loc.lane_index == target_lane_index:
        return
    ws.Lanes[loc.lane_index].Items.pop(loc.position)
    ws.Lanes[target_lane_index].Items.append(loc.card)


def _move_card_by(ws: Workspace, card_id: int, step: int) -> None:
    loc = find_card(ws, card_id)
    if loc:
        move_card_to(ws, card_id, loc.lane_index + step)


def move_card_next(ws: Workspace, card_id: int) -> None:
    _move_card_by(ws, card_id, +1)


def move_card_prev(ws: Workspace, card_id: int) -> None:
    _move_card_by(ws, card_id, -1)


def _swap_card(ws: Workspace, card_id: int, step: int) -> None:
    loc = find_card(ws, card_id)
    if loc is None:
        return
    items = ws.Lanes[loc.lane_index].Items
    other = loc.position + step
    if 0 <= other < len(items):
        items[loc.position], items[other] = items[other], items[loc.position]


def move_card_up(ws: Workspace, card_id: int) -> None:
    _swap_card(ws, card_id, -1)


def move_card_down(ws: Workspace, card_id: int) -> None:
    _swap_card(ws, card_id, +1)


def rename_card(ws: Workspace, card_id: int, new_name: str) -> None:
    loc = find_card(ws, card_id)
    if loc:
        loc.card.Name = _clean_name(new_name, "Card")


def cycle_severity(ws: Workspace, card_id: int) -> None:
    loc = find_card(ws, card_id)
    if loc:
        loc.card.Severity = Severity((int(loc.card.Severity) + 1) % len(Severity))


def edit_description(ws: Workspace, card_id: int, description: str) -> None:
    loc = find_card(ws, card_id)
    if loc:
        loc.card.Description = description


def set_due_date(ws: Workspace, card_id: int, due_date: str) -> None:
    loc = find_card(ws, card_id)
    if loc:
        loc.card.DueDate = due_date
