"""Entidades de dominio para el catálogo de skills autónomas, autodescubribles y autocurativas de Laia."""

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class SkillDefinition:
    """Describe los metadatos inmutables de una skill ejecutable bajo demanda."""

    identifier: str
    title: str
    description: str
    category: str
    required_parameters: tuple[str, ...] = field(default_factory=tuple)
    trigger_phrases: tuple[str, ...] = field(default_factory=tuple)
    keywords: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class SkillExecutionResult:
    """Representa el resultado estandarizado de ejecutar una skill."""

    skill_identifier: str
    succeeded: bool
    summary: str
    payload: dict[str, Any] = field(default_factory=dict)
