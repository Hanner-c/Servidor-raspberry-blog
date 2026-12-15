---
titulo: Robot seguidor de línea con visión
resumen: Robot que detecta la línea con YOLOv8 nano en una Raspberry Pi 5 y corrige su trayectoria con control PID de motores.
contexto: Raspberry Pi 5
etiquetas: [YOLOv8, Raspberry Pi, PID, Linux]
orden: 4
---

En lugar de los sensores infrarrojos clásicos, este seguidor de línea **ve** la pista con una cámara.

- **Detección de línea** con **YOLOv8 nano** en una Raspberry Pi 5.
- **Control PID** de los motores con driver **L298N**.
- **Arranque automático** con systemd y configuración de red en Linux.
