# Servidor Raspberry Pi · blog, Cotizador y nube personal

Servidor casero en una **Raspberry Pi 4 (4 GB)** que aloja mi portafolio, dos herramientas de trabajo y una nube privada. Es un proyecto de aprendizaje hecho con prácticas profesionales: todo en Docker, configuración en git, pruebas automáticas y secretos fuera del repositorio.

| Servicio | Qué es | Tecnología | Acceso |
|---|---|---|---|
| [`blog/`](blog/) | Portafolio: proyectos, logros, certificados y **Calculadora de impresión 3D** | Astro (sitio estático) + Caddy | Público |
| [`cotizador/`](cotizador/) | App para gestionar proyectos: visita técnica → cotización → avance → reporte final, con PDF | Django + SQLite + WeasyPrint | Público, con inicio de sesión |
| [`nextcloud/`](nextcloud/) | Nube personal tipo Google Drive | Nextcloud + MariaDB + Redis | Privado (solo Tailscale) |

## Arquitectura

```
                 Internet                          Mis dispositivos (Tailscale)
                    │                                         │
          Tailscale Funnel (HTTPS)                 Tailscale Serve (HTTPS)
          ┌─────────┴──────────┐                              │
        :443                 :8443                          :8444
          │                    │                              │
   ┌──────▼──────┐     ┌───────▼───────┐             ┌────────▼────────┐
   │ Blog        │     │ Cotizador     │             │ Nextcloud       │
   │ Caddy       │     │ Gunicorn      │             │ Apache + PHP    │
   │ 127.0.0.1:  │     │ 127.0.0.1:    │             │ :8080           │
   │ 8081        │     │ 8082          │             │ MariaDB · Redis │
   └─────────────┘     └───────────────┘             └─────────────────┘
                 Raspberry Pi 4 · Docker · datos en disco USB (/srv/datos)
```

- **Sin puertos abiertos en el router.** Tailscale publica solo lo que debe ser público (Funnel) y deja lo privado dentro de mi red (Serve).
- **Cada servicio escucha solo en `127.0.0.1`**: no se puede llegar a ellos sin pasar por Tailscale.
- **Datos en un disco USB** (`/srv/datos`), incluidos los de Docker; la microSD solo tiene el sistema.
- **HTTPS automático** con certificados de Tailscale.

## Estructura

```
.
├── blog/          Astro → HTML estático servido por Caddy
│   └── site/src/content/   proyectos, logros y certificados en Markdown
├── cotizador/     Django: app, pruebas, PDF y Dockerfile
└── nextcloud/     docker compose de Nextcloud
```

Cada carpeta tiene su `compose.yml`. Las contraseñas van en un archivo `.env` (ignorado por git); cada servicio trae un `.env.ejemplo` de referencia.

## Desplegar

```sh
cd blog      && docker compose up -d --build   # corre las pruebas antes de construir
cd cotizador && docker compose up -d --build web
cd nextcloud && docker compose up -d
```

Pruebas del Cotizador (linter + 38 pruebas):

```sh
cd cotizador && docker compose --profile pruebas run --rm --build pruebas
```

## Bitácora

El historial de commits documenta cada paso: preparación de la Pi, Nextcloud, el blog, el Cotizador, la seguridad y la Calculadora 3D.

## Fotos y videos del blog

- **Fotos:** `blog/site/src/assets/proyectos/<proyecto>/`. Se suben sin metadatos (EXIF/GPS) y Astro las convierte a WebP al construir.
- **Videos:** no van en git, porque pesan mucho. Viven en `/srv/datos/apps/blog/videos/` (en H.264 sin audio, cada uno con su póster `.jpg`), y el contenedor del blog los sirve en `/videos/`. Se declaran en el proyecto con `videos: [{ src: /videos/nombre.mp4, titulo: ... }]`.

## Panel físico

[`panel/`](panel/): pantalla OLED con ojitos y estado del servidor, y botón para apagar y encender.
