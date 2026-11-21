"""Puertos y casos de uso para descubrir y ejecutar skills de Laia."""

from typing import Any, Protocol

from laia_skills.domain.entities import SkillDefinition, SkillExecutionResult


class ExecutableSkillPort(Protocol):
    """Contrato que debe implementar cualquier skill del ecosistema Laia."""

    def definition(self) -> SkillDefinition:
        """Devuelve la definición declarativa de la skill."""
        ...

    def execute(self, parameters: dict[str, Any]) -> SkillExecutionResult:
        """Ejecuta la skill con los parámetros recibidos."""
        ...


class SkillRegistryService:
    """Caso de uso central para registrar, validar y ejecutar skills."""

    def __init__(self, registered_skills: list[ExecutableSkillPort]) -> None:
        self._skills_by_identifier: dict[str, ExecutableSkillPort] = {
            skill.definition().identifier: skill for skill in registered_skills
        }

    def list_definitions(self) -> list[SkillDefinition]:
        """Lista todas las skills disponibles ordenadas por identificador."""
        return [
            self._skills_by_identifier[identifier].definition()
            for identifier in sorted(self._skills_by_identifier.keys())
        ]

    def execute_skill(
        self, skill_identifier: str, parameters: dict[str, Any]
    ) -> SkillExecutionResult:
        """Valida parámetros requeridos y ejecuta la skill solicitada."""
        if skill_identifier not in self._skills_by_identifier:
            return SkillExecutionResult(
                skill_identifier=skill_identifier,
                succeeded=False,
                summary=f"No existe ninguna skill registrada con identificador '{skill_identifier}'.",
            )

        target_skill = self._skills_by_identifier[skill_identifier]
        skill_definition = target_skill.definition()
        missing_parameters = [
            parameter_name
            for parameter_name in skill_definition.required_parameters
            if parameter_name not in parameters or parameters[parameter_name] in (None, "")
        ]
        if missing_parameters:
            missing_joined = ", ".join(missing_parameters)
            return SkillExecutionResult(
                skill_identifier=skill_identifier,
                succeeded=False,
                summary=f"Faltan parámetros obligatorios: {missing_joined}.",
            )

        return target_skill.execute(parameters)
