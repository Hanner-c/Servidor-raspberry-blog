---
titulo: "GENU: movimiento pasivo continuo para rehabilitación de rodilla"
resumen: Prototipo CPM entregado formalmente al Centro de Rehabilitación FUNDABIEM Quetzaltenango, con motor brushless, sensores de ángulo, monitoreo de corriente e interfaz táctil en Raspberry Pi.
fecha: 2026-01-01
contexto: Proyecto de carrera
etiquetas: [Arduino, Raspberry Pi, Control de motores, Rehabilitación]
destacado: true
orden: 1
portada: ../../assets/proyectos/genu/prototipo.jpg
portadaAlt: Prototipo GENU montado sobre la camilla, con su gabinete de control
videos:
  - src: /videos/genu-demostracion.mp4
    titulo: Demostración del movimiento de flexo-extensión
  - src: /videos/genu-paciente.mp4
    titulo: Sesión con un paciente real de FUNDABIEM (publicado con su consentimiento)
galeria:
  - src: ../../assets/proyectos/genu/equipo.jpg
    alt: El equipo junto al prototipo GENU
  - src: ../../assets/proyectos/genu/entrega-fundabiem.jpg
    alt: Entrega formal del prototipo en FUNDABIEM Quetzaltenango
  - src: ../../assets/proyectos/genu/diseno-freecad.jpg
    alt: Diseño de la camilla y el CPM en FreeCAD
  - src: ../../assets/proyectos/genu/pcb-2d.jpg
    alt: Diseño de la PCB de control en EasyEDA
  - src: ../../assets/proyectos/genu/pcb-3d.jpg
    alt: Vista 3D de la PCB con el Arduino Nano
  - src: ../../assets/proyectos/genu/drivers-bts7960.jpg
    alt: Drivers BTS7960 sobre soportes impresos en 3D
  - src: ../../assets/proyectos/genu/motor.jpg
    alt: Motor, drivers y electrónica montados en el riel del CPM
---

Sistema inteligente de **movimiento pasivo continuo (CPM)** para la rehabilitación de rodilla, dirigido a pacientes del Centro de Rehabilitación **FUNDABIEM Quetzaltenango** y entregado formalmente a la institución.

## Cómo funciona

- **Actuación:** motor brushless de 24 V con drivers **BTS7960**, controlado por un **Arduino Nano**.
- **Medición del ángulo:** sensores Hall y encoder magnético **AS5600**.
- **Seguridad:** monitoreo de corriente con **WCS1800** y paro de emergencia físico.
- **Terapia:** calibración automática y registro de las sesiones terapéuticas.
- **Interfaz:** Raspberry Pi 4 con pantalla de 7".

Los resultados se redactaron como artículo en formato **IEEE**.
