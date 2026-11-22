"""Tests unitarios para el registro hexagonal, scaffolding autoadscrito y clasificador de notas de laia-skills."""

from pathlib import Path
import tempfile
import unittest

from laia_skills.application.registry_service import SkillRegistryService
from laia_skills.entrypoints.cli import (
    discover_plugin_skills,
    scaffold_self_subscribed_skill,
)
from laia_skills.infrastructure.builtin_skills import MarkdownNoteOrganizerSkill


class SkillRegistryAndNotesTest(unittest.TestCase):
    def test_note_organizer_classifies_technical_note_into_proyectos(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            vault_path = Path(temporary_directory)
            registry_service = SkillRegistryService(
                registered_skills=[MarkdownNoteOrganizerSkill(vault_root_directory=vault_path)]
            )
            execution_result = registry_service.execute_skill(
                "organize_markdown_note",
                {
                    "title": "Refactorizar API Docker en Raspberry",
                    "content": "Aplicar arquitectura hexagonal en el servicio de audio.",
                },
            )
            self.assertTrue(execution_result.succeeded)
            self.assertEqual(execution_result.payload["category"], "proyectos")
            saved_file = Path(execution_result.payload["file_path"])
            self.assertTrue(saved_file.exists())

    def test_missing_required_parameter_returns_controlled_failure(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            registry_service = SkillRegistryService(
                registered_skills=[
                    MarkdownNoteOrganizerSkill(vault_root_directory=Path(temporary_directory))
                ]
            )
            execution_result = registry_service.execute_skill(
                "organize_markdown_note",
                {"title": "Solo título"},
            )
            self.assertFalse(execution_result.succeeded)
            self.assertIn("content", execution_result.summary)

    def test_scaffold_generates_self_subscribed_skill_with_health_and_heal_hooks(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            plugins_dir = Path(temporary_directory) / "plugins"
            created_file = scaffold_self_subscribed_skill(
                identifier="auditoria_red",
                title="Auditoría de Red",
                description="Verifica latencia local bajo demanda",
                plugins_dir=plugins_dir,
            )
            self.assertTrue(created_file.exists())
            loaded_plugins = discover_plugin_skills(plugins_dir=plugins_dir)
            self.assertEqual(len(loaded_plugins), 1)
            plugin = loaded_plugins[0]
            self.assertEqual(plugin.definition().identifier, "auditoria_red")  # type: ignore[attr-defined]
            healthy, _detail = plugin.check_health()  # type: ignore[attr-defined]
            self.assertTrue(healthy)
            healed, _msg = plugin.self_heal()  # type: ignore[attr-defined]
            self.assertTrue(healed)


if __name__ == "__main__":
    unittest.main()
