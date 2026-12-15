---
titulo: Navegación de un robot con cámara y Dijkstra
resumen: Una cámara cenital ubica al robot sobre un mapa de nodos; eliges el inicio y el fin con un clic, el algoritmo de Dijkstra calcula la ruta más corta y el robot la recorre.
contexto: Robótica II
etiquetas: [Visión por computadora, Dijkstra, Python, Robótica móvil]
destacado: false
orden: 3.5
videos:
  - src: /videos/robot-dijkstra.mp4
    titulo: El robot recorriendo la ruta calculada
---

Robot móvil que navega sobre una pista de **nodos y caminos de colores**.

## Cómo funciona

1. **Visión:** una cámara ve la pista desde arriba y ubica al robot y los nodos. Un botón permite **calibrar los nodos**.
2. **Mapa:** la interfaz dibuja el grafo, y con un clic se eligen el nodo de **inicio** y el de **fin**.
3. **Ruta:** el algoritmo de **Dijkstra** calcula el camino más corto, por ejemplo *ruta 4 → 7*.
4. **Movimiento:** el robot recorre la ruta, y se puede **iniciar, detener o reiniciar** desde la interfaz.
