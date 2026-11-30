"""Résumé maintenance de la semaine, par parc, en JSON (lu par le mail PERF de la DGA).

Mêmes règles que le rapport (RAP-03, RAP-05, RAP-06, RAP-08, RAP-09) : rien n'est recalculé
autrement, le résumé reprend les objets du `WeeklyReport`.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from safetysync.report.analysis import DONE_COLORS, NOT_CONFIGURED, PANNE
from safetysync.report.collect import WeeklyReport, WeekView


def _parc(view: WeekView, parc: str) -> dict:
    done = expected = 0
    for day, cell in zip(view.days, view.day_cells.get(parc, []), strict=False):
        if day in view.open_days:
            expected += 1
            done += cell.color in DONE_COLORS
    hebdo = view.hebdo.get(parc, NOT_CONFIGURED)
    stats = view.stats.get(parc)
    games = view.games.get(parc, {})
    return {
        "journaliers_faits": done,
        "journaliers_attendus": expected,
        "hebdo_fait": hebdo.color in DONE_COLORS,
        "note_journaliers": view.note_journaliers(parc),
        "note_hebdo": hebdo.score,
        "jeux_en_panne": sorted(
            (
                {"machine": g, "semaines": s.weeks_down}
                for g, s in games.items()
                if s.state == PANNE
            ),
            key=lambda x: (-x["semaines"], x["machine"]),
        ),
        "jeux_suivis": len(games),
        "actions_creees": stats.creees if stats else 0,
        "actions_a_traiter": stats.a_traiter if stats else 0,
        "actions_plus_30j": stats.anciennes if stats else 0,
        "actions_traitees": stats.traitees_semaine if stats else 0,
    }


def snapshot(report: WeeklyReport) -> dict:
    parcs = report.referentiel.parcs
    return {
        "semaine": report.monday.isoformat(),
        "genere_le": datetime.now().isoformat(timespec="seconds"),
        "reseau": report.current.counts(parcs),
        "reseau_s1": report.previous.counts(parcs),
        "parcs": {p: _parc(report.current, p) for p in parcs},
        "parcs_s1": {p: _parc(report.previous, p) for p in parcs},
        "priorites": [
            {"parc": p.site, "score": p.score, "raisons": p.reasons}
            for p in report.priorities[: report.priority_top]
        ],
    }


def write_snapshot(report: WeeklyReport, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / f"etat-{report.monday.isoformat()}.json"
    path.write_text(
        json.dumps(snapshot(report), ensure_ascii=False, indent=1, default=str), encoding="utf-8"
    )
    return path
