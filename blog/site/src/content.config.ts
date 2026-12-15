import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'astro/zod';

const proyectos = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/proyectos' }),
  schema: z.object({
    titulo: z.string(),
    resumen: z.string(),
    fecha: z.coerce.date(),
    etiquetas: z.array(z.string()).default([]),
    destacado: z.boolean().default(false),
    enlace: z.union([z.string().url(), z.string().startsWith('/')]).optional(),
  }),
});

const logros = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/logros' }),
  schema: z.object({
    titulo: z.string(),
    fecha: z.coerce.date(),
    lugar: z.string().optional(),
  }),
});

const certificados = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/certificados' }),
  schema: z.object({
    titulo: z.string(),
    emisor: z.string(),
    fecha: z.coerce.date(),
    credencial: z.string().url().optional(),
    etiquetas: z.array(z.string()).default([]),
  }),
});

export const collections = { proyectos, logros, certificados };
