---
titulo: Cotizador
resumen: App web para llevar proyectos de principio a fin — visita técnica, cotización con IVA, avance con bitácora y reporte final — con PDF de cada etapa.
fecha: 2026-12-15
contexto: Proyecto personal
etiquetas: [Django, Python, Docker, Pruebas]
destacado: false
orden: 20
enlace: https://servidor-hc.tail32d48d.ts.net:8443/
---

Herramienta que uso para gestionar mis proyectos. Requiere cuenta para entrar.

## Qué hace

- **Visita técnica:** datos del cliente, mediciones, riesgos y fotos tomadas desde el celular.
- **Cotización:** las mediciones pasan solas a la cotización; calcula subtotal, IVA del 12 % y total en quetzales o dólares.
- **Avance:** cronograma por semanas, fotos por tarea y bitácora diaria de horas.
- **Reporte final:** compara lo cotizado contra lo real, fotos de antes y después, conformidad del cliente.
- **Perfiles:** varias empresas o marcas con su logo y firma, que salen en cada PDF.

## Cómo está hecho

- **Django 6** con SQLite y PDF generados con **WeasyPrint** a partir de plantillas HTML.
- **Pruebas automáticas** del flujo completo, los cálculos y la seguridad, más linter (ruff).
- Protección contra intentos repetidos de contraseña.
- Corre en **Docker** sobre una Raspberry Pi 4, publicado con Tailscale Funnel.
