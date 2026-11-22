"""Skills base de infraestructura: meteorología Open-Meteo (Reus) y clasificador de notas Markdown."""

from datetime import datetime
import json
import os
from pathlib import Path
import re
from typing import Any
from urllib.request import urlopen

from laia_skills.domain.entities import SkillDefinition, SkillExecutionResult


class ReusWeatherSkill:
    """Consulta el estado meteorológico actual y diario mediante Open-Meteo usando variables de .env."""

    def __init__(
        self,
        latitude: float | None = None,
        longitude: float | None = None,
        location_name: str | None = None,
    ) -> None:
        self._latitude = (
            latitude
            if latitude is not None
            else float(os.environ.get("LOCATION_LAT", "0.0") or "0.0")
        )
        self._longitude = (
            longitude
            if longitude is not None
            else float(os.environ.get("LOCATION_LON", "0.0") or "0.0")
        )
        self._location_name = (
            location_name
            if location_name is not None
            else (os.environ.get("LOCATION_NAME", "Local").strip() or "Local")
        )

    def definition(self) -> SkillDefinition:
        return SkillDefinition(
            identifier="reus_weather_forecast",
            title="Meteorología de Reus (Open-Meteo)",
            description="Obtiene temperatura actual, máxima, mínima y probabilidad de lluvia en Reus.",
            category="daily_life",
            required_parameters=(),
        )

    def execute(self, parameters: dict[str, Any]) -> SkillExecutionResult:
        endpoint_url = (
            "https://api.open-meteo.com/v1/forecast"
            f"?latitude={self._latitude}&longitude={self._longitude}"
            "&current=temperature_2m,precipitation,weather_code,wind_speed_10m"
            "&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max"
            "&timezone=Europe%2FMadrid&forecast_days=1"
        )
        try:
            with urlopen(endpoint_url, timeout=8) as response_stream:
                weather_data = json.loads(response_stream.read().decode("utf-8"))
        except Exception as network_error:
            return SkillExecutionResult(
                skill_identifier=self.definition().identifier,
                succeeded=False,
                summary=f"No se pudo consultar Open-Meteo: {network_error}",
            )

        current_block = weather_data.get("current", {})
        daily_block = weather_data.get("daily", {})
        current_temperature = current_block.get("temperature_2m")
        max_temperature = (daily_block.get("temperature_2m_max") or [None])[0]
        min_temperature = (daily_block.get("temperature_2m_min") or [None])[0]
        rain_probability = (daily_block.get("precipitation_probability_max") or [0])[0]

        summary_text = (
            f"En {self._location_name} ahora mismo hace {current_temperature} °C "
            f"(mínima {min_temperature} °C, máxima {max_temperature} °C, "
            f"probabilidad de lluvia {rain_probability} %)."
        )
        return SkillExecutionResult(
            skill_identifier=self.definition().identifier,
            succeeded=True,
            summary=summary_text,
            payload={
                "location": self._location_name,
                "current_temperature_celsius": current_temperature,
                "min_temperature_celsius": min_temperature,
                "max_temperature_celsius": max_temperature,
                "rain_probability_percent": rain_probability,
            },
        )


class MarkdownNoteOrganizerSkill:
    """Clasifica y guarda notas estructuradas en la bóveda Markdown de Alejandro."""

    ALLOWED_CATEGORIES = ("proyectos", "ideas", "personal", "recursos")

    def __init__(self, vault_root_directory: Path) -> None:
        self._vault_root_directory = vault_root_directory

    def definition(self) -> SkillDefinition:
        return SkillDefinition(
            identifier="organize_markdown_note",
            title="Organizador de Notas en Segundo Cerebro",
            description="Guarda una nota estructurada en Markdown dentro de proyectos, ideas, personal o recursos.",
            category="second_brain",
            required_parameters=("title", "content"),
        )

    def execute(self, parameters: dict[str, Any]) -> SkillExecutionResult:
        raw_title = str(parameters["title"]).strip()
        raw_content = str(parameters["content"]).strip()
        requested_category = str(parameters.get("category", "")).strip().lower()
        selected_category = (
            requested_category
            if requested_category in self.ALLOWED_CATEGORIES
            else self._infer_category(raw_title, raw_content)
        )

        tags_list = parameters.get("tags") or [selected_category]
        formatted_tags = " ".join(
            f"#{str(tag_item).lstrip('#').strip()}" for tag_item in tags_list if str(tag_item).strip()
        )
        date_prefix = datetime.now().strftime("%Y-%m-%d")
        slug_title = re.sub(r"[^a-z0-9]+", "-", raw_title.lower()).strip("-") or "nota"

        target_directory = self._vault_root_directory / selected_category
        target_directory.mkdir(parents=True, exist_ok=True)
        target_file_path = target_directory / f"{date_prefix}-{slug_title}.md"

        markdown_document = (
            f"# {raw_title}\n\n"
            f"- **Fecha:** {datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
            f"- **Categoría:** {selected_category}\n"
            f"- **Etiquetas:** {formatted_tags}\n\n"
            f"## Contenido\n\n{raw_content}\n"
        )
        target_file_path.write_text(markdown_document, encoding="utf-8")

        return SkillExecutionResult(
            skill_identifier=self.definition().identifier,
            succeeded=True,
            summary=f"Nota guardada en {selected_category}/{target_file_path.name}.",
            payload={
                "category": selected_category,
                "file_path": str(target_file_path),
            },
        )

    def _infer_category(self, title: str, content: str) -> str:
        combined_text = f"{title} {content}".lower()
        if any(keyword in combined_text for keyword in ("http://", "https://", "youtube", "pdf", "artículo", "video")):
            return "recursos"
        if any(keyword in combined_text for keyword in ("repo", "código", "arquitectura", "docker", "api", "bug", "deploy")):
            return "proyectos"
        if any(keyword in combined_text for keyword in ("idea", "ocurrencia", "prototipo", "futuro", "concepto")):
            return "ideas"
        return "personal"
