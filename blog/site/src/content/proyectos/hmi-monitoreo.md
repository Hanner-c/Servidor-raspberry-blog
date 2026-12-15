---
titulo: HMI de monitoreo en tiempo real
resumen: Interfaces web que grafican sensores en vivo, con ESP32 y WebSocket, y con Arduino, Node.js (Johnny-Five), Socket.IO y Bootstrap, además de un panel de estación meteorológica.
contexto: Microprocesadores II
etiquetas: [ESP32, Node.js, Socket.IO, WebSocket, IoT]
orden: 6
portada: ../../assets/proyectos/hmi-monitoreo/monitor-nodejs.jpg
portadaAlt: Monitor de temperatura con tres sensores, displays de 7 segmentos y gráficas en tiempo real
galeria:
  - src: ../../assets/proyectos/hmi-monitoreo/estacion-meteorologica.jpg
    alt: Panel de estación meteorológica con temperatura, humedad, viento y lluvia
---

Interfaces (HMI) para ver y controlar sensores en tiempo real desde el navegador.

## ESP32 + WebSocket

- Lectura del sensor de temperatura **LM75** (I2C).
- **Gráfico en tiempo real** por **WebSocket**.
- Registro de datos en **CSV**.
- Control remoto de actuadores desde el navegador.

## Arduino + Node.js

- Servidor en **Node.js** con **Johnny-Five** para comunicarse con el Arduino.
- Datos enviados al navegador con **Socket.IO** e interfaz hecha con **Bootstrap**.
- Tres sensores a la vez: **LM35** (analógico), **LM75** (I2C) y **DS18B20** (1-Wire), cada uno con su display y su gráfica.

## Estación meteorológica

Panel con **temperatura**, sensación térmica y punto de rocío, **humedad**, **viento** (velocidad, ráfagas y dirección) y **lluvia** acumulada, con históricos de 6 horas, 24 horas y 7 días.
