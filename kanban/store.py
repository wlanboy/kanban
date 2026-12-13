import json
import os
import tempfile
from pathlib import Path
from typing import Any

from kanban.model import ArchivedCard, Card, Lane, ProjectEntry, Severity, Workspace

STORAGE_FILE  = Path.home() / ".kanbantabs"
ARCHIVE_FILE  = Path.home() / ".kanbantabs_archive"
PROJECTS_FILE = Path.home() / ".kanbantabs_projects"

FILE_MODE = 0o640


class StoreError(Exception):
    """Eine Datei existiert, lässt sich aber nicht lesen oder parsen.

    Der Aufrufer darf in diesem Fall nicht speichern, sonst überschreibt er die Daten des Users.
    """


def _read_json(path: Path) -> Any | None:
    """Liefert None, wenn die Datei fehlt, und wirft StoreError, wenn sie kaputt ist."""
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        raise StoreError(f"{path} kann nicht gelesen werden: {e}") from e


def _write_json(path: Path, data: Any) -> None:
    """Schreibt erst in eine Temp-Datei im selben Verzeichnis und ersetzt dann atomar."""
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, FILE_MODE)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def _parse(path: Path, raw: Any, parser):
    try:
        return parser(raw)
    except (KeyError, TypeError, ValueError, AttributeError) as e:
        raise StoreError(f"{path} hat ein unerwartetes Format: {e!r}") from e


def _parse_workspace(raw: dict) -> Workspace:
    lanes = [
        Lane(
            UUID=b["UUID"],
            Name=b["Name"],
            Items=[
                Card(ID=i["ID"], Name=i["Name"], Severity=Severity(i.get("Severity", 0)),
                     Description=i.get("Description", ""), DueDate=i.get("DueDate", ""))
                for i in b.get("Items") or []
            ],
        )
        for b in raw.get("Lanes") or []
    ]
    return Workspace(Name=raw.get("Name", "Kanban"), NextID=raw.get("NextID", 1), Lanes=lanes)


def _build_workspace_dict(ws: Workspace) -> dict:
    return {
        "Name":   ws.Name,
        "NextID": ws.NextID,
        "Lanes": [
            {
                "UUID":  lane.UUID,
                "Name":  lane.Name,
                "Items": [
                    {"ID": c.ID, "Name": c.Name, "Severity": int(c.Severity),
                     "Description": c.Description, "DueDate": c.DueDate}
                    for c in lane.Items
                ],
            }
            for lane in ws.Lanes
        ],
    }


def load_from(path: str | Path) -> Workspace:
    p = Path(path).expanduser()
    raw = _read_json(p)
    if raw is None:
        return Workspace()
    return _parse(p, raw, _parse_workspace)


def save_to(ws: Workspace, path: str | Path) -> None:
    _write_json(Path(path).expanduser(), _build_workspace_dict(ws))


def load_projects(path: Path | None = None) -> list[ProjectEntry]:
    path = path or PROJECTS_FILE
    raw = _read_json(path)
    if raw is None:
        default = [ProjectEntry(name="Kanban", path=str(STORAGE_FILE))]
        save_projects(default, path)
        return default
    return _parse(path, raw, lambda r: [ProjectEntry(name=e["name"], path=e["path"]) for e in r])


def save_projects(projects: list[ProjectEntry], path: Path | None = None) -> None:
    _write_json(path or PROJECTS_FILE, [{"name": p.name, "path": p.path} for p in projects])


def _parse_archive(raw: list) -> list[ArchivedCard]:
    return [
        ArchivedCard(
            ID=e["ID"],
            Name=e["Name"],
            Severity=Severity(e.get("Severity", 0)),
            Description=e.get("Description", ""),
            LaneName=e.get("LaneName", ""),
            DueDate=e.get("DueDate", ""),
            ArchivedAt=e.get("ArchivedAt", ""),
        )
        for e in raw
    ]


def load_archive(path: Path | None = None) -> list[ArchivedCard]:
    path = path or ARCHIVE_FILE
    raw = _read_json(path)
    if raw is None:
        return []
    return _parse(path, raw, _parse_archive)


def save_archive(archive: list[ArchivedCard], path: Path | None = None) -> None:
    _write_json(path or ARCHIVE_FILE, [
        {
            "ID":          c.ID,
            "Name":        c.Name,
            "Severity":    int(c.Severity),
            "Description": c.Description,
            "LaneName":    c.LaneName,
            "DueDate":     c.DueDate,
            "ArchivedAt":  c.ArchivedAt,
        }
        for c in archive
    ])
