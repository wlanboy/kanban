# KanbanTabs TUI (Python)

Ein leichtgewichtiges, dateibasiertes Kanban-Board für das Terminal, vollständig in Python geschrieben mit [Textual](https://github.com/Textualize/textual). Das Board liegt als JSON-Datei in `~/.kanbantabs`.

Die Kommandozeilen-Variante in Go heißt [kanbantabs](https://github.com/wlanboy/kanbantabs) und liest und schreibt dieselbe Datei.


```
 KanbanTabs                                                    [?] Hilfe
┌─────────────────────┬─────────────────────┬─────────────────────┐
│  todo         [✕]   │  working      [✕]   │  done         [✕]   │  [+ Lane]
│  ─────────────────  │  ─────────────────  │  ─────────────────  │
│ ▶ [1] chromebook    │    [3] kanbanTUI    │    [4] k3s   ●●     │
│   [2] hazelcast  ●  │                     │    [6] chromebook   │
│                     │                     │                     │
│                     │                     │                     │
│   [+ Card]          │   [+ Card]          │   [+ Card]          │
└─────────────────────┴─────────────────────┴─────────────────────┘
  n:Neu  d:Archivieren  →:Weiter  m:Verschieben  r:Umbenennen  u:Undo  ?:Hilfe
```

---

## Features

- **Board-Ansicht** — alle Lanes und Cards in farbigen Spalten, immer sichtbar
- **Tastatur-Navigation** — Vim-Bindings (`j`/`k`, `h`/`l`) und Pfeiltasten
- **Card-Operationen** — anlegen, archivieren, umbenennen, Beschreibung und Fälligkeit setzen, Priorität setzen, verschieben
- **Lane-Operationen** — anlegen, löschen
- **Freies Verschieben** — Card direkt in beliebige Lane per Modal
- **Prioritäten** — LOW / MEDIUM `●` / HIGH `●●` mit Farbindikator
- **Undo** — bis zu 20 Schritte rückgängig, auch das Archivieren
- **Suche** — Filter über alle Card-Namen in Echtzeit
- **Hilfe-Overlay** — vollständige Tastatur-Referenz per `?`
- **Persistenz** — automatisches Speichern nach jeder Aktion in `~/.kanbantabs` (JSON)
- **Go-Kompatibilität** — dieselbe Datei wie die Go-CLI-Version `kanbantabs`

---

## Voraussetzungen

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)

---

## Starten

```bash
# Aus dem Repo
uv run main.py

# Als Kommando kanbantabs installieren
uv tool install .

# Mit Live-Reload (Entwicklung)
uv run textual run --dev kanban.app:KanbanApp
```

---

## Tutorial

### Erste Schritte

Beim ersten Start ist das Board leer. Lege zunächst ein paar Lanes an:

1. Drücke `a` — ein Dialog öffnet sich
2. Gib einen Lane-Namen ein, z. B. `todo`
3. Drücke `Enter` oder klicke `Anlegen`
4. Wiederhole für weitere Lanes, z. B. `doing` und `done`

```
┌─────────────────────┬─────────────────────┬─────────────────────┐
│  todo         [✕]   │  doing        [✕]   │  done         [✕]   │  [+ Lane]
│                     │                     │                     │
│   [+ Card]          │   [+ Card]          │   [+ Card]          │
└─────────────────────┴─────────────────────┴─────────────────────┘
```

---

### Cards anlegen

1. Drücke `n` (oder klicke `[+ Card]` in der gewünschten Lane)
2. Gib einen Namen ein (2–20 Zeichen)
3. Wähle die Ziel-Lane
4. Wähle eine Priorität: `LOW`, `MEDIUM` oder `HIGH`
5. Drücke `Enter`

**Prioritäten im Überblick:**

| Symbol | Bedeutung |
|--------|-----------|
| `·` (grau) | LOW — normale Aufgabe |
| `●` (gelb) | MEDIUM — erhöhte Priorität |
| `●●` (rot) | HIGH — dringend |

---

### Navigation

Bewege den Fokus mit der Tastatur durch das Board:

| Taste | Aktion |
|-------|--------|
| `j` | Nächste Card fokussieren |
| `k` | Vorherige Card fokussieren |
| `Tab` | Fokus auf das nächste Element (Lane, Card, `[+ Card]`-Button) |
| `Shift+Tab` | Fokus auf das vorherige Element |

Die aktuell fokussierte Card wird mit einem dicken blauen Rahmen hervorgehoben.

---

### Cards bearbeiten

Fokussiere eine Card (Navigation s. o.) und nutze dann:

| Taste | Aktion |
|-------|--------|
| `→` / `l` | Card in nächste Lane verschieben |
| `←` / `h` | Card in vorherige Lane verschieben |
| `m` | Card in beliebige Lane verschieben (Modal) |
| `r` | Card umbenennen |
| `↑` / `↓` | Card innerhalb der Lane nach oben/unten schieben |
| `o` | Beschreibung bearbeiten (`Ctrl+S` speichert) |
| `f` | Fälligkeitsdatum setzen (`JJJJ-MM-TT`) |
| `s` | Priorität zyklisch wechseln (LOW → MEDIUM → HIGH → LOW) |
| `d` | Card archivieren (mit Bestätigung) |

In der letzten Lane bewirkt `→` nichts, in der ersten Lane `←` ebenso. Erledigte Cards archivierst du mit `d`. Das Archiv ist ein Eintrag in der Projektliste, die `p` öffnet (siehe [Projekte und Archiv](#projekte-und-archiv)).

---

### Lanes verwalten

Lanes lassen sich nur im Bearbeiten-Modus ändern. `e` schaltet ihn ein und aus, die Statusleiste zeigt den aktuellen Modus.

| Taste | Aktion |
|-------|--------|
| `a` | Neue Lane anlegen |
| `D` | Fokussierte Lane löschen (mit Bestätigung) |
| `[✕]` | Lane über den Button im Header löschen |

---

### Suche

Drücke `/` um die Suchleiste zu öffnen. Das Board filtert sofort während der Eingabe, nicht passende Cards werden ausgegraut. `Enter` schließt die Suchleiste und hebt den Filter wieder auf. Liegt der Fokus nicht in der Suchleiste, schließt auch `/` sie.

---

### Undo

Jede Änderung am Board kann mit `u` rückgängig gemacht werden, auch das Archivieren einer Card. Der Stack hält bis zu 20 Schritte und wird beim Projektwechsel geleert.

---

### Projekte und Archiv

`p` öffnet die Projektliste. Dort wechselst du mit `Enter` oder `Öffnen` das Projekt, legst mit `Neu` ein Projekt an oder entfernst mit `Löschen` eines aus der Liste. Das aktuelle und das letzte verbliebene Projekt lassen sich nicht löschen.

Der letzte Eintrag der Liste heißt `Archiv`. Er zeigt die archivierten Cards, und mit `Kopieren` übernimmst du eine davon als Vorlage für eine neue Card.

---

### Hilfe

Drücke `?` jederzeit für das vollständige Tastatur-Overlay. `Escape` schließt es wieder. `q` beendet die App.

---

## Datenspeicherung

Alle Daten werden automatisch in `~/.kanbantabs` gespeichert — eine einzelne JSON-Datei:

```json
{
  "Name": "Kanban",
  "NextID": 7,
  "Lanes": [
    {
      "UUID": "a1b2c3d4-...",
      "Name": "todo",
      "Items": [
        { "ID": 1, "Name": "mein task", "Severity": 0 }
      ]
    }
  ]
}
```

Die Datei ist vollständig kompatibel mit der Go-CLI-Version `kanbantabs` — beide Tools können dieselbe Datei lesen und schreiben.

Archivierte Cards liegen in `~/.kanbantabs_archive`, die Projektliste in `~/.kanbantabs_projects`.

Die App schreibt jede Datei zuerst unter einem temporären Namen und benennt sie danach um. Bricht das Schreiben ab, bleibt die alte Datei unverändert. Ist eine der Dateien beim Start nicht lesbar, zeigt die App eine Fehlermeldung und speichert nichts, damit die Datei nicht mit einem leeren Board überschrieben wird.

---

## Entwicklung

```bash
# Abhängigkeiten inkl. Dev-Tools installieren
uv sync

# App mit Live-Reload und DOM-Inspector
uv run textual run --dev kanban.app:KanbanApp

# Linting
uv run ruff check .

# Typprüfung
uv run pyright

# Tests
uv run pytest
```

Der Code liegt im Paket `kanban/`: `model.py` (Datenklassen), `store.py` (Lesen und Schreiben der JSON-Dateien), `actions.py` (Board-Operationen ohne UI), `screens/` (Dialoge und Hauptansicht) und `widgets/` (Board, Lane, Card, Statusleiste). `main.py` im Root ist nur der Einstieg für `uv run main.py`.
