"""Punto de entrada CLI para consultar y ejecutar skills autónomas de Laia."""

import argparse
import json
from pathlib import Path
import sys

from laia_skills.application.registry_service import SkillRegistryService
from laia_skills.infrastructure.builtin_skills import (
    MarkdownNoteOrganizerSkill,
    ReusWeatherSkill,
)


def build_default_registry(notes_vault_path: Path) -> SkillRegistryService:
    """Construye el registro por defecto con las skills locales de Laia."""
    return SkillRegistryService(
        registered_skills=[
            ReusWeatherSkill(),
            MarkdownNoteOrganizerSkill(vault_root_directory=notes_vault_path),
        ]
    )


def main() -> int:
    argument_parser = argparse.ArgumentParser(description="Gestor CLI de laia-skills")
    argument_parser.add_argument(
        "--vault",
        default="/home/laia/notas",
        help="Ruta a la bóveda Markdown de notas",
    )
    subparsers = argument_parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("list", help="Lista todas las skills registradas")

    run_parser = subparsers.add_parser("run", help="Ejecuta una skill por identificador")
    run_parser.add_argument("skill_identifier", help="Identificador de la skill")
    run_parser.add_argument(
        "--params",
        default="{}",
        help="Objeto JSON con parámetros de entrada",
    )

    parsed_arguments = argument_parser.parse_args()
    registry_service = build_default_registry(Path(parsed_arguments.vault))

    if parsed_arguments.command == "list":
        definitions_payload = [
            {
                "identifier": definition.identifier,
                "title": definition.title,
                "description": definition.description,
                "category": definition.category,
                "required_parameters": list(definition.required_parameters),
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
