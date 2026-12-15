import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'astro/zod';

const proyectos = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/proyectos' }),
  // Las fotos van en src/assets/proyectos/<proyecto>/ y Astro las optimiza (WebP, tamaños)
  schema: ({ image }) =>
    z.object({
      titulo: z.string(),
      resumen: z.string(),
      fecha: z.coerce.date().optional(), // sin fecha: se muestra el contexto
      contexto: z.string().optional(), // curso o lugar, p. ej. «Robótica I»
      etiquetas: z.array(z.string()).default([]),
      destacado: z.boolean().default(false),
      orden: z.number().default(100), // menor = aparece primero
      enlace: z.union([z.string().url(), z.string().startsWith('/')]).optional(),
      portada: image().optional(),
      portadaAlt: z.string().optional(),
      galeria: z.array(z.object({ src: image(), alt: z.string() })).default([]),
      // Los videos NO van en git: viven en /srv/datos/apps/blog/videos (ver README)
      videos: z
        .array(z.object({ src: z.string().regex(/^\/videos\/[\w-]+\.mp4$/), titulo: z.string() }))
        .default([]),
    }),
});

const logros = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/logros' }),
  schema: ({ image }) =>
    z.object({
      titulo: z.string(),
      fecha: z.coerce.date(),
      lugar: z.string().optional(),
      foto: image().optional(),
      fotoAlt: z.string().optional(),
    }),
});

const certificados = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/certificados' }),
  schema: z.object({
    titulo: z.string(),
    emisor: z.string(),
    lugar: z.string().optional(),
    fecha: z.coerce.date(),
    credencial: z.string().url().optional(),
    etiquetas: z.array(z.string()).default([]),
  }),
});

export const collections = { proyectos, logros, certificados };
