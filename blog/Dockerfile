# 1) Construir el sitio estático con Astro
FROM node:24-alpine AS build
WORKDIR /app
COPY site/package.json site/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY site/ ./
ARG SITE_URL=http://localhost
ENV SITE_URL=$SITE_URL
RUN npm test && npm run build

# 2) Servir solo los archivos generados con Caddy
FROM caddy:2-alpine
COPY Caddyfile /etc/caddy/Caddyfile
COPY --from=build /app/dist /srv
