// Costo de una impresión 3D. Funciones puras: se usan en la página y en las pruebas.

export interface Entrada {
  precioKg: number;        // Q por kilo de filamento
  gramos: number;          // peso de una pieza, incluye soportes y purga
  horas: number;           // tiempo de impresión de una pieza
  watts: number;           // consumo promedio de la impresora
  precioKwh: number;       // Q por kWh
  precioImpresora: number; // Q que costó la impresora
  vidaUtilHoras: number;   // horas que se espera que dure (con mantenimiento)
  mantenimientoHora: number; // Q por hora en boquillas, camas, correas…
  minutosManoObra: number; // preparación, laminado y postproceso por pieza
  tarifaHora: number;      // Q por hora de tu trabajo
  fallos: number;          // % de impresiones que fallan y hay que repetir
  margen: number;          // % de ganancia sobre el costo
  cantidad: number;        // piezas iguales
  conIva: boolean;         // agregar IVA (12 %)
}

export interface Resultado {
  material: number;
  electricidad: number;
  maquina: number;
  manoObra: number;
  fallos: number;
  costo: number;      // por pieza
  ganancia: number;   // por pieza
  precioSinIva: number; // por pieza
  iva: number;        // por pieza
  precio: number;     // por pieza
  total: number;      // por todas las piezas
}

export const IVA = 0.12;

const r2 = (v: number) => Math.round((v + Number.EPSILON) * 100) / 100;
const pos = (v: number) => (Number.isFinite(v) && v > 0 ? v : 0);

export function calcular(e: Entrada): Resultado {
  const material = (pos(e.gramos) / 1000) * pos(e.precioKg);
  const electricidad = (pos(e.watts) / 1000) * pos(e.horas) * pos(e.precioKwh);
  const desgaste = pos(e.vidaUtilHoras) ? pos(e.precioImpresora) / e.vidaUtilHoras : 0;
  const maquina = pos(e.horas) * (desgaste + pos(e.mantenimientoHora));
  const manoObra = (pos(e.minutosManoObra) / 60) * pos(e.tarifaHora);

  // Los fallos desperdician material, luz y máquina (no tu tiempo de postproceso).
  const fallos = (material + electricidad + maquina) * (Math.min(pos(e.fallos), 90) / 100);
  const costo = material + electricidad + maquina + manoObra + fallos;
  const ganancia = costo * (pos(e.margen) / 100);
  const precioSinIva = r2(costo + ganancia);
  const iva = e.conIva ? r2(precioSinIva * IVA) : 0;
  const precio = r2(precioSinIva + iva);
  const cantidad = Math.max(1, Math.floor(pos(e.cantidad)) || 1);

  return {
    material: r2(material),
    electricidad: r2(electricidad),
    maquina: r2(maquina),
    manoObra: r2(manoObra),
    fallos: r2(fallos),
    costo: r2(costo),
    ganancia: r2(ganancia),
    precioSinIva,
    iva,
    precio,
    total: r2(precio * cantidad),
  };
}

export const MATERIALES: Record<string, number> = {
  PLA: 180,
  PETG: 200,
  ABS: 190,
  TPU: 300,
  Otro: 0,
};

export const PREDETERMINADO: Entrada = {
  precioKg: MATERIALES.PLA,
  gramos: 50,
  horas: 3,
  watts: 120,
  precioKwh: 1.8,
  precioImpresora: 3500,
  vidaUtilHoras: 5000,
  mantenimientoHora: 0.3,
  minutosManoObra: 15,
  tarifaHora: 40,
  fallos: 10,
  margen: 30,
  cantidad: 1,
  conIva: true,
};
