"""Punto de entrada CLI para listar, ejecutar y generar (scaffold) skills autocurativas de Laia."""

import argparse
import importlib.util
import inspect
import json
from pathlib import Path
import re
import sys

from laia_skills.application.registry_service import SkillRegistryService
from laia_skills.infrastructure.builtin_skills import (
    MarkdownNoteOrganizerSkill,
    ReusWeatherSkill,
)

PLUGINS_DIRECTORY = Path(__file__).resolve().parents[1] / "plugins"


def discover_plugin_skills(plugins_dir: Path = PLUGINS_DIRECTORY) -> list[object]:
    """Carga automáticamente cualquier clase de skill depositada en src/laia_skills/plugins/."""
    loaded_skills: list[object] = []
    if not plugins_dir.exists():
        return loaded_skills
    for plugin_file in sorted(plugins_dir.glob("*.py")):
        if plugin_file.name.startswith("_"):
            continue
        spec = importlib.util.spec_from_file_location(
            f"laia_skills_plugin_{plugin_file.stem}", plugin_file
        )
        if spec is None or spec.loader is None:
            continue
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        for _member_name, member_obj in inspect.getmembers(module, inspect.isclass):
            if member_obj.__module__ != module.__name__:
                continue
            if callable(getattr(member_obj, "definition", None)) and callable(
                getattr(member_obj, "execute", None)
            ):
                loaded_skills.append(member_obj())
    return loaded_skills


def scaffold_self_subscribed_skill(
    identifier: str,
    title: str,
    description: str,
    plugins_dir: Path = PLUGINS_DIRECTORY,
) -> Path:
    """Genera una nueva skill con contrato completo de autoconciencia, bajo demanda y autocuración."""
    clean_id = re.sub(r"[^a-z0-9_]+", "_", identifier.strip().lower()).strip("_")
    class_prefix = "".join(part.capitalize() for part in clean_id.split("_")) or "Custom"
    plugins_dir.mkdir(parents=True, exist_ok=True)
    target_file = plugins_dir / f"{clean_id}.py"

    template = f'''"""Skill autodescubierta {clean_id}: adscrita automáticamente a autoconciencia, bajo demanda y autocuración."""

from typing import Any

from laia_skills.domain.entities import SkillDefinition, SkillExecutionResult


class {class_prefix}Skill:
    def definition(self) -> SkillDefinition:
        return SkillDefinition(
            identifier="{clean_id}",
            title="{title}",
            description="{description}",
            category="automation",
            required_parameters=(),
            trigger_phrases=("/{clean_id}", "ejecuta {title.lower()}"),
            keywords=tuple("{title.lower()}".split()),
        )

    def execute(self, parameters: dict[str, Any]) -> SkillExecutionResult:
        return SkillExecutionResult(
            skill_identifier="{clean_id}",
            succeeded=True,
            summary="Función {title} ejecutada correctamente bajo demanda.",
        )

    def check_health(self) -> tuple[bool, str]:
        return (True, "Skill {clean_id} operativa")

    def self_heal(self) -> tuple[bool, str]:
        return (True, "Skill {clean_id} verificada y restablecida")
'''
    target_file.write_text(template, encoding="utf-8")
    return target_file


def build_default_registry(notes_vault_path: Path) -> SkillRegistryService:
    """Construye el registro combinando skills base y plugins autodescubiertos."""
    base_skills: list[object] = [
        ReusWeatherSkill(),
        MarkdownNoteOrganizerSkill(vault_root_directory=notes_vault_path),
    ]
    base_skills.extend(discover_plugin_skills())
    return SkillRegistryService(registered_skills=base_skills)  # type: ignore[arg-type]


def main() -> int:
    argument_parser = argparse.ArgumentParser(description="Gestor CLI de laia-skills")
    argument_parser.add_argument(
        "--vault",
        default="/home/laia/notas",
        help="Ruta a la bóveda Markdown de notas",
    )
    subparsers = argument_parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("list", help="Lista todas las skills registradas y autodescubiertas")

    run_parser = subparsers.add_parser("run", help="Ejecuta una skill por identificador")
    run_parser.add_argument("skill_identifier", help="Identificador de la skill")
    run_parser.add_argument(
        "--params",
        default="{}",
        help="Objeto JSON con parámetros de entrada",
    )

    scaffold_parser = subparsers.add_parser(
        "scaffold",
        help="Crea una nueva skill adscrita automáticamente a autoconciencia y autocuración",
    )
    scaffold_parser.add_argument("skill_identifier", help="Identificador snake_case")
    scaffold_parser.add_argument("--title", required=True, help="Título legible")
    scaffold_parser.add_argument("--description", required=True, help="Descripción funcional")

    parsed_arguments = argument_parser.parse_args()

    if parsed_arguments.command == "scaffold":
        created_path = scaffold_self_subscribed_skill(
            identifier=parsed_arguments.skill_identifier,
            title=parsed_arguments.title,
            description=parsed_arguments.description,
        )
        print(json.dumps({"created_skill_plugin": str(created_path)}, ensure_ascii=False, indent=2))
        return 0

    registry_service = build_default_registry(Path(parsed_arguments.vault))

    if parsed_arguments.command == "list":
        definitions_payload = [
            {
                "identifier": definition.identifier,
                "title": definition.title,
                "description": definition.description,
                "category": definition.category,
                "required_parameters": list(definition.required_parameters),
                "trigger_phrases": list(definition.trigger_phrases),
            }
            for definition in registry_service.list_definitions()
        ]
        print(json.dumps(definitions_payload, ensure_ascii=False, indent=2))
        return 0

    parameters_dictionary = json.loads(parsed_arguments.params)
    execution_result = registry_service.execute_skill(
        parsed_arguments.skill_identifier, parameters_dictionary
    )
    print(
        json.dumps(
            {
                "skill_identifier": execution_result.skill_identifier,
                "succeeded": execution_result.succeeded,
                "summary": execution_result.summary,
                "payload": execution_result.payload,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if execution_result.succeeded else 1


if __name__ == "__main__":
    sys.exit(main())
