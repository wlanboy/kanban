import json
import stat
from pathlib import Path

import pytest

from kanban import actions, store
from kanban.model import ArchivedCard, ProjectEntry, Severity, Workspace


def test_workspace_roundtrip(tmp_path: Path) -> None:
    ws = Workspace(Name="Test")
    actions.add_lane(ws, "todo")
    actions.add_card(ws, 0, "karte", Severity.HIGH, "text", "2026-01-31")
    path = tmp_path / "board"
    store.save_to(ws, path)
    assert store.load_from(path) == ws


def test_format_bleibt_go_kompatibel(tmp_path: Path) -> None:
    ws = Workspace()
    actions.add_lane(ws, "todo")
    actions.add_card(ws, 0, "karte")
    path = tmp_path / "board"
    store.save_to(ws, path)
    raw = json.loads(path.read_text(encoding="utf-8"))
    assert set(raw) == {"Name", "NextID", "Lanes"}
    assert set(raw["Lanes"][0]) == {"UUID", "Name", "Items"}
    assert set(raw["Lanes"][0]["Items"][0]) == {"ID", "Name", "Severity", "Description", "DueDate"}


def test_fehlende_datei_liefert_leeres_board(tmp_path: Path) -> None:
    assert store.load_from(tmp_path / "fehlt") == Workspace()


def test_go_null_listen_werden_akzeptiert(tmp_path: Path) -> None:
    path = tmp_path / "board"
    path.write_text('{"Name": "K", "NextID": 1, "Lanes": [{"UUID": "u", "Name": "n", "Items": null}]}')
    assert store.load_from(path).Lanes[0].Items == []


@pytest.mark.parametrize("content", [
    "{kaputt",
    '{"Lanes": [{"Name": "ohne UUID"}]}',
    '{"Lanes": [{"UUID": "u", "Name": "n", "Items": [{"ID": 1, "Name": "x", "Severity": 7}]}]}',
    "[]",
])
def test_kaputte_datei_wirft_store_error(tmp_path: Path, content: str) -> None:
    path = tmp_path / "board"
    path.write_text(content)
    with pytest.raises(store.StoreError):
        store.load_from(path)


def test_schreiben_ist_atomar_und_setzt_rechte(tmp_path: Path) -> None:
    path = tmp_path / "board"
    path.write_text("alt")
    store.save_to(Workspace(), path)
    assert stat.S_IMODE(path.stat().st_mode) == store.FILE_MODE
    assert [p.name for p in tmp_path.iterdir()] == ["board"]


def test_fehlgeschlagenes_schreiben_laesst_alte_datei_stehen(tmp_path: Path) -> None:
    path = tmp_path / "board"
    path.write_text("alt")
    with pytest.raises(TypeError):
        store._write_json(path, {"nicht serialisierbar": object()})
    assert path.read_text() == "alt"
    assert [p.name for p in tmp_path.iterdir()] == ["board"]


def test_archiv_roundtrip(tmp_path: Path) -> None:
    path = tmp_path / "archiv"
    assert store.load_archive(path) == []
    archive = [ArchivedCard(ID=1, Name="x", Severity=Severity.MEDIUM, Description="d", LaneName="todo")]
    store.save_archive(archive, path)
    assert store.load_archive(path) == archive


def test_projekte_default_wird_angelegt(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(store, "STORAGE_FILE", tmp_path / "board")
    path = tmp_path / "projekte"
    projects = store.load_projects(path)
    assert projects == [ProjectEntry(name="Kanban", path=str(tmp_path / "board"))]
    assert path.exists()


def test_kaputte_projektliste_wird_nicht_ueberschrieben(tmp_path: Path) -> None:
    path = tmp_path / "projekte"
    path.write_text("{kaputt")
    with pytest.raises(store.StoreError):
        store.load_projects(path)
    assert path.read_text() == "{kaputt"
