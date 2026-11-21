# laia-skills — Herramientas y Skills Autónomas de Laia

Repositorio modular de habilidades (*skills*) creadas y mantenidas autónomamente por **Laia** siguiendo **Arquitectura Hexagonal (Puertos y Adaptadores)**, **KISS** y **DRY**.

## Arquitectura
- `src/laia_skills/domain/`: Entidades y contratos de dominio (`SkillDefinition`, `SkillExecutionResult`).
- `src/laia_skills/application/`: Puertos y caso de uso de registro y ejecución (`SkillRegistryService`).
- `src/laia_skills/infrastructure/`: Descubrimiento en disco y adaptadores de sistema/red (`FilesystemSkillRepository`, skills integradas).
- `tests/`: Pruebas unitarias desacopladas de infraestructura externa.
