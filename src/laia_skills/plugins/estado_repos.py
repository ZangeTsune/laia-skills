"""Skill autodescubierta estado_repos: resumen rápido de repos en proyectos_ia."""

from dataclasses import dataclass, field
from pathlib import Path
import subprocess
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


class EstadoReposSkill:
    DEFAULT_ROOT = Path("/home/laia/proyectos_ia")

    def definition(self) -> SkillDefinition:
        return SkillDefinition(
            identifier="estado_repos",
            title="Estado de repositorios",
            description="Resume branch y dirty/clean de los repos principales de Laia.",
            category="devtools",
            required_parameters=(),
            trigger_phrases=("/repos", "estado de repos", "cómo están los repositorios"),
            keywords=("repos", "git", "estado", "dirty", "branch"),
        )

    def execute(self, parameters: dict[str, Any]) -> SkillExecutionResult:
        root = Path(parameters.get("projects_root") or self.DEFAULT_ROOT)
        if not root.exists():
            # En la Pi el mirror vive bajo laia-pi-stack / no siempre hay proyectos_ia
            fallback = Path("/home/laia/dsi-ui")
            if fallback.exists():
                root = fallback.parent
            else:
                return SkillExecutionResult(
                    skill_identifier="estado_repos",
                    succeeded=False,
                    summary=f"No encuentro {root}.",
                )

        lines: list[str] = []
        for child in sorted(root.iterdir()):
            if not child.is_dir() or not (child / ".git").exists():
                continue
            branch = self._git(child, ["rev-parse", "--abbrev-ref", "HEAD"]) or "?"
            status = self._git(child, ["status", "--porcelain"]) or ""
            dirty = "sucio" if status.strip() else "limpio"
            lines.append(f"- `{child.name}` @ `{branch}` · {dirty}")
            if len(lines) >= 12:
                break

        if not lines:
            return SkillExecutionResult(
                skill_identifier="estado_repos",
                succeeded=True,
                summary="No hay repositorios git visibles desde este nodo.",
            )
        return SkillExecutionResult(
            skill_identifier="estado_repos",
            succeeded=True,
            summary="Estado de repos:\n" + "\n".join(lines),
        )

    @staticmethod
    def _git(repo: Path, args: list[str]) -> str:
        result = subprocess.run(
            ["git", "-C", str(repo), *args],
            capture_output=True,
            text=True,
            timeout=8,
            check=False,
        )
        if result.returncode != 0:
            return ""
        return result.stdout.strip()

    def check_health(self) -> tuple[bool, str]:
        if self.DEFAULT_ROOT.exists() or Path("/home/laia/dsi-ui").exists():
            return (True, "Raíz de proyectos o mirror DSI accesible")
        return (False, f"Falta {self.DEFAULT_ROOT}")

    def self_heal(self) -> tuple[bool, str]:
        return self.check_health()
