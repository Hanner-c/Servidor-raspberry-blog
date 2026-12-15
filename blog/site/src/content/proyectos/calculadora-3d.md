---
titulo: Calculadora de impresión 3D
resumen: Calcula cuánto cuesta realmente una pieza impresa en 3D y a cuánto venderla, considerando material, luz, desgaste, mano de obra, fallos, margen e IVA.
fecha: 2026-12-15
contexto: Proyecto personal
etiquetas: [Impresión 3D, TypeScript, Astro]
destacado: false
orden: 21
enlace: /calculadora
---

[Abrir la calculadora →](/calculadora)

Cobrar solo el filamento es el error más común al vender impresiones 3D. Esta calculadora suma todo lo que realmente cuesta una pieza:

- **Material:** gramos × precio del kilo (PLA, PETG, ABS, TPU).
- **Electricidad:** consumo de la impresora × horas × tarifa.
- **Desgaste y mantenimiento:** el precio de la impresora repartido en su vida útil, más boquillas y camas.
- **Mano de obra:** el tiempo de preparar, laminar y hacer el postproceso.
- **Fallos:** el porcentaje de impresiones que hay que repetir.
- **Margen e IVA (12 %).**

Funciona en el navegador y recuerda tus valores. La lógica del cálculo tiene pruebas automáticas que se ejecutan antes de publicar el sitio.
