import { defineConfig } from 'astro/config';

// SITE_URL se pasa al construir la imagen (ver Dockerfile / compose.yml)
export default defineConfig({
  site: process.env.SITE_URL || 'http://localhost',
  trailingSlash: 'never',
  build: { format: 'file' },
});
