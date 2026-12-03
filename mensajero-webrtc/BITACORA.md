# Bitácora de trabajo — Mensajero WebRTC

| | |
|---|---|
| **Universidad** | Universidad Tecnológica de Pereira |
| **Materia** | Sistemas Distribuidos — Laboratorio práctico |
| **Profesor** | Felipe Gutiérrez Isaza |
| **Estudiante** | Estiven Muñoz Montoya |
| **Lugar y año** | Pereira, Risaralda, 2026 |

Una entrada por sesión de trabajo, con su fecha, duración, actividades, problemas y soluciones.

## Resumen de sesiones

| Sesión | Fecha | Duración | Tema |
|---|---|---|---|
| 1 | 2026-11-17 | 2 h | Investigación e informe |
| 2 | 2026-11-23 | 3,5 h | Entorno y contenedores |
| 3 | 2026-11-29 | ≈ 5,5 h | Pruebas, informe de 10 páginas y corrección del RETO |
| 4 | 2026-11-30 | No registrada | Documentación con apoyo de Codex |
| **Total registrado** | | **≈ 11 h** | |

## Declaración de uso de IA

- **Claude (Anthropic) y ChatGPT (OpenAI):** apoyo para resolver dudas sobre el código y encontrar una solución al problema de compartir pantalla.
- **Codex (OpenAI):** apoyo para organizar y redactar la documentación del proyecto.
- **Verificación personal:** realicé yo mismo las pruebas descritas en la sesión del 29 de noviembre.

## Sesión 1 — 2026-11-17 (2 horas)

- **Qué hice:** investigué los conceptos necesarios para el proyecto y elaboré el informe de investigación.
- **Problema:** fue necesario recopilar y organizar información sobre las tecnologías y la arquitectura del mensajero.
- **Solución:** consulté fuentes de investigación y documentación para desarrollar el informe.

## Sesión 2 — 2026-11-23 (3,5 horas)

- **Qué hice:** inicié el desarrollo del software, instalé las aplicaciones necesarias y comencé a programar la configuración de los contenedores.
- **Problema:** preparar el entorno y definir la configuración inicial de los contenedores.
- **Solución:** instalé las herramientas requeridas y avancé con la programación de los contenedores.

## Sesión 3 — 2026-11-29 (aproximadamente 5,5 horas)

- **Qué hice:** realicé pruebas, ajusté el informe para que quedara en 10 páginas y corregí el problema de visualización al compartir pantalla en el apartado del RETO.
- **Problema 1:** la cámara del computador no funcionaba.
- **Solución 1:** utilicé la cámara del iPhone y la conecté a OBS mediante la página Ninja.
- **Problema 2:** al compartir pantalla, el indicador visual no se mostraba correctamente.
- **Solución 2:** con apoyo de Claude y ChatGPT revisé el código y ajusté en `app/public/style.css` la regla CSS para que el elemento `.off` también se oculte en `.tile.screen`.

## Sesión 4 — 2026-11-30 (duración no registrada)

- **Qué hice:** con apoyo de Codex organicé los manuales y el material de exposición, cotejé los requisitos del taller y preparé una guía en PDF para el video de demostración.
- **Verificación:** esta sesión fue de documentación; no ejecuté pruebas de integración porque Docker Engine no estaba iniciado.
