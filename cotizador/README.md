# Cotizador

App privada para gestionar proyectos: **visita técnica → cotización → avance → reporte final**.

- Django 6.1 + SQLite · PDF con WeasyPrint · servido con Gunicorn en Docker.
- Datos (base de datos y fotos): `/srv/datos/apps/cotizador`.
- Acceso **solo por Tailscale**: https://servidor-hc.tail32d48d.ts.net:8444

## Comandos

```sh
docker compose up -d --build web                          # desplegar cambios
docker compose exec web python manage.py createsuperuser  # crear usuario
docker compose logs -f web                                # ver registros
docker compose --profile pruebas run --rm --build pruebas # linter + pruebas
```

## Estructura

| Archivo | Qué contiene |
|---|---|
| `app/core/models.py` | Datos y cálculos (IVA 12 %, avance, códigos PRY/COT) |
| `app/core/views.py` | Lógica de cada pantalla y paso entre etapas |
| `app/core/templates/core/` | Pantallas; `pdf/` son los documentos |
| `app/core/blog.py` | Exporta proyectos cerrados al portafolio (sin precios ni cliente) |
| `app/core/tests/` | Pruebas automáticas |
