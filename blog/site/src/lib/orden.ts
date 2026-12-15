// Orden de los proyectos: primero `orden`, luego los más recientes; sin fecha al final.
export function porOrdenYFecha(
  a: { data: { orden: number; fecha?: Date } },
  b: { data: { orden: number; fecha?: Date } },
): number {
  if (a.data.orden !== b.data.orden) return a.data.orden - b.data.orden;
  return (b.data.fecha?.valueOf() ?? 0) - (a.data.fecha?.valueOf() ?? 0);
}

export const porFecha = (a: { data: { fecha: Date } }, b: { data: { fecha: Date } }) =>
  b.data.fecha.valueOf() - a.data.fecha.valueOf();
