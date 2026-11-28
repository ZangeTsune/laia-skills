"""Skill autodescubierta buscar_notas: búsqueda léxica en el vault Markdown."""

from dataclasses import dataclass, field
from pathlib import Path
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


class BuscarNotasSkill:
    def definition(self) -> SkillDefinition:
        return SkillDefinition(
            identifier="buscar_notas",
            title="Buscar notas",
            description=(
                "Devuelve el texto guardado en ~/notas. "
                "Un listado trae solo las notas con contenido, sin carpetas vacías."
            ),
            category="notes",
            required_parameters=("query",),
            trigger_phrases=("/notas", "busca en notas", "encuentra en el vault"),
            keywords=("notas", "vault", "buscar", "segundo cerebro"),
        )

    def execute(self, parameters: dict[str, Any]) -> SkillExecutionResult:
        raw_query = str(parameters.get("query") or parameters.get("q") or "").strip()
        notes_root = Path(parameters.get("notes_root") or "/home/laia/notas")
        listed = self._listing_summary(raw_query, notes_root)
        if listed is not None:
            return SkillExecutionResult(
                skill_identifier="buscar_notas",
                succeeded=True,
                summary=listed,
            )
        query = raw_query.lower()
        if not query:
            return SkillExecutionResult(
                skill_identifier="buscar_notas",
                succeeded=False,
                summary="Indica un término de búsqueda, Alejandro.",
            )
        if not notes_root.exists():
            return SkillExecutionResult(
                skill_identifier="buscar_notas",
                succeeded=False,
                summary=f"No encuentro el vault en {notes_root}.",
            )

        hits: list[str] = []
        for md_file in notes_root.rglob("*.md"):
            try:
                text = md_file.read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue
            if md_file.name.lower() == "readme.md" or "sistema" in md_file.parts:
                continue
            if query in text.lower() or query in md_file.stem.lower():
                relative = md_file.relative_to(notes_root)
                snippet = next(
                    (line.strip() for line in text.splitlines() if query in line.lower()),
                    md_file.stem,
                )
                hits.append(f"- `{relative}`: {snippet[:140]}")
            if len(hits) >= 8:
                break

        if not hits:
            return SkillExecutionResult(
                skill_identifier="buscar_notas",
                succeeded=True,
                summary=f"No encontré notas que contengan «{query}».",
            )
        return SkillExecutionResult(
            skill_identifier="buscar_notas",
            succeeded=True,
            summary=f"Encontré {len(hits)} nota(s) para «{query}»:\n" + "\n".join(hits),
        )

    @staticmethod
    def _listing_summary(query: str, notes_root: Path) -> str | None:
        try:
            from laia_core_orchestrator.domain.notes_listing import (
                is_notes_listing_request,
                render_saved_notes,
                requested_categories,
            )
        except ImportError:
            return None
        if not is_notes_listing_request(query):
            return None
        if not notes_root.exists():
            return ""
        return render_saved_notes(notes_root, requested_categories(query))

    def check_health(self) -> tuple[bool, str]:
        notes_root = Path("/home/laia/notas")
        if notes_root.exists():
            return (True, f"Vault accesible en {notes_root}")
        return (False, f"Vault ausente: {notes_root}")

    def self_heal(self) -> tuple[bool, str]:
        notes_root = Path("/home/laia/notas")
        try:
            notes_root.mkdir(parents=True, exist_ok=True)
            for folder in ("proyectos", "ideas", "personal", "recursos", "sistema"):
                (notes_root / folder).mkdir(parents=True, exist_ok=True)
            return (True, "Vault de notas recreado/verificado")
        except Exception as heal_error:
            return (False, f"No pude reparar el vault: {heal_error}")
