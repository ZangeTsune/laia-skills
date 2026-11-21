"""Tests unitarios para el registro hexagonal y clasificador de notas de laia-skills."""

from pathlib import Path
import tempfile
import unittest

from laia_skills.application.registry_service import SkillRegistryService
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


if __name__ == "__main__":
    unittest.main()
