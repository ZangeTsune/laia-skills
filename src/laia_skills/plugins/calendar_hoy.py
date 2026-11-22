"""Skill autodescubierta calendar_hoy: citas CalDAV de hoy vía Radicale."""

from dataclasses import dataclass, field
from datetime import date
import os
from typing import Any


@dataclass(frozen=True)
class SkillDefinition:
    identifier: str
    title: str
    description: str
    category: str
    required_parameters: tuple[str, ...] = field(default_factory=tuple)
    trigger_phrases: tuple[str, ...] = field(default_factory=tuple)
    keywords: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class SkillExecutionResult:
    skill_identifier: str
    succeeded: bool
    summary: str
    payload: dict[str, Any] = field(default_factory=dict)


class CalendarHoySkill:
    def definition(self) -> SkillDefinition:
        return SkillDefinition(
            identifier="calendar_hoy",
            title="Agenda de hoy",
            description="Lista las citas de hoy desde Radicale/CalDAV.",
            category="agenda",
            required_parameters=(),
            trigger_phrases=("/agenda", "/calendar", "citas de hoy", "qué tengo hoy"),
            keywords=("agenda", "citas", "calendario", "hoy", "radicale"),
        )

    def execute(self, parameters: dict[str, Any]) -> SkillExecutionResult:
        try:
            from laia_system_intelligence.infrastructure.caldav_agenda_adapter import (
                RadicaleCalDavAgendaAdapter,
            )
        except Exception as import_error:
            return SkillExecutionResult(
                skill_identifier="calendar_hoy",
                succeeded=False,
                summary=f"No pude cargar el adaptador CalDAV: {import_error}",
            )

        adapter = RadicaleCalDavAgendaAdapter(
            radicale_base_url=os.environ.get("RADICALE_URL", "http://127.0.0.1:5232"),
            username=os.environ.get("RADICALE_USER", ""),
            password=os.environ.get("RADICALE_PASS", ""),
            calendar_path=os.environ.get("RADICALE_CALENDAR_PATH", ""),
        )
        summary = adapter.spoken_summary_for_day(date.today(), day_label="hoy")
        return SkillExecutionResult(
            skill_identifier="calendar_hoy",
            succeeded=True,
            summary=summary,
        )

    def check_health(self) -> tuple[bool, str]:
        url = os.environ.get("RADICALE_URL", "").strip()
        if not url:
            return (False, "RADICALE_URL no configurada")
        return (True, f"CalDAV listo contra {url}")

    def self_heal(self) -> tuple[bool, str]:
        return self.check_health()
