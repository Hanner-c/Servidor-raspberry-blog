import { test } from 'node:test';
import assert from 'node:assert/strict';
import { calcular, PREDETERMINADO, type Entrada } from '../src/lib/calculo3d.ts';

const base: Entrada = {
  precioKg: 200, gramos: 100, horas: 2, watts: 100, precioKwh: 2,
  precioImpresora: 4000, vidaUtilHoras: 4000, mantenimientoHora: 0,
  minutosManoObra: 30, tarifaHora: 60, fallos: 0, margen: 0, cantidad: 1, conIva: false,
};

test('cada componente del costo', () => {
  const r = calcular(base);
  assert.equal(r.material, 20);      // 0.1 kg × Q200
  assert.equal(r.electricidad, 0.4); // 0.1 kW × 2 h × Q2
  assert.equal(r.maquina, 2);        // 2 h × (4000 / 4000)
  assert.equal(r.manoObra, 30);      // 0.5 h × Q60
  assert.equal(r.costo, 52.4);
  assert.equal(r.precio, 52.4);
});

test('fallos encarecen material, luz y máquina, pero no la mano de obra', () => {
  const r = calcular({ ...base, fallos: 10 });
  assert.equal(r.fallos, 2.24); // 10 % de 22.40
  assert.equal(r.costo, 54.64);
});

test('margen, IVA del 12 % y cantidad', () => {
  const r = calcular({ ...base, margen: 50, conIva: true, cantidad: 3 });
  assert.equal(r.precioSinIva, 78.6);
  assert.equal(r.iva, 9.43);
  assert.equal(r.precio, 88.03);
  assert.equal(r.total, 264.09);
});

test('valores vacíos, negativos o absurdos no rompen el cálculo', () => {
  const r = calcular({ ...base, gramos: NaN, horas: -5, vidaUtilHoras: 0, cantidad: 0, fallos: 500 });
  assert.equal(r.material, 0);
  assert.equal(r.maquina, 0);
  assert.equal(r.total, r.precio);
  assert.ok(Number.isFinite(r.precio));
});

test('los valores predeterminados dan un precio razonable', () => {
  const r = calcular(PREDETERMINADO);
  assert.ok(r.precio > 10 && r.precio < 100, `precio ${r.precio}`);
});
