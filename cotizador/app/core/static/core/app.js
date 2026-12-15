// Comportamiento pequeño y sin dependencias.
document.addEventListener("DOMContentLoaded", () => {
  // Confirmaciones antes de acciones importantes
  document.addEventListener("submit", (e) => {
    const msg = e.target.dataset.confirmar || e.submitter?.dataset.confirmar;
    if (msg && !confirm(msg)) e.preventDefault();
  });

  // Formsets: agregar y quitar filas (mediciones, líneas de cotización)
  document.querySelectorAll("[data-agregar]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const prefijo = btn.dataset.agregar;
      const tabla = document.querySelector(`[data-formset="${prefijo}"]`);
      const total = document.getElementById(`id_${prefijo}-TOTAL_FORMS`);
      const n = Number(total.value);
      const html = tabla.querySelector("template").innerHTML.replaceAll("__prefix__", n);
      tabla.querySelector("tbody").insertAdjacentHTML("beforeend", html);
      total.value = n + 1;
      tabla.querySelector("tbody tr:last-child input[type=text]")?.focus();
      recalcular();
    });
  });
  document.addEventListener("click", (e) => {
    const quitar = e.target.closest("[data-quitar]");
    if (!quitar) return;
    const fila = quitar.closest("tr");
    const borrar = fila.querySelector('input[name$="-DELETE"]');
    if (borrar) borrar.value = "on";
    fila.hidden = true;
    fila.querySelectorAll("[required]").forEach((i) => (i.required = false));
    recalcular();
  });

  // Totales en vivo de la cotización (el servidor vuelve a calcular al guardar)
  const tablaTot = document.querySelector("[data-totales]");
  const dl = document.querySelector(".totales");
  const fmt = (v) => `${dl?.dataset.simbolo || "Q"} ${v.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  const r2 = (v) => Math.round((v + Number.EPSILON) * 100) / 100;
  function recalcular() {
    if (!tablaTot || !dl) return;
    let subtotal = 0;
    tablaTot.querySelectorAll("tbody tr").forEach((tr) => {
      if (tr.hidden) return;
      const cant = parseFloat(tr.querySelector('[name$="-cantidad"]')?.value) || 0;
      const precio = parseFloat(tr.querySelector('[name$="-precio_unitario"]')?.value) || 0;
      const st = r2(cant * precio);
      subtotal += st;
      const celda = tr.querySelector("[data-subtotal]");
      if (celda) celda.textContent = fmt(st);
    });
    subtotal = r2(subtotal);
    const iva = r2(subtotal * 0.12);
    dl.querySelector('[data-t="subtotal"]').textContent = fmt(subtotal);
    dl.querySelector('[data-t="iva"]').textContent = fmt(iva);
    dl.querySelector('[data-t="total"]').textContent = fmt(r2(subtotal + iva));
  }
  tablaTot?.addEventListener("input", recalcular);

  // Subir foto a una tarea apenas se elige
  document.querySelectorAll("[data-enviar-al-elegir]").forEach((inp) =>
    inp.addEventListener("change", () => inp.files.length && inp.form.submit()));

  // Firma dibujada (perfil)
  const lienzo = document.querySelector(".lienzo-firma");
  if (lienzo) {
    const ctx = lienzo.getContext("2d");
    const oculto = document.querySelector('[name="firma_dibujada"]');
    let dibujando = false, trazos = 0;
    ctx.lineWidth = 2.5; ctx.lineCap = "round"; ctx.strokeStyle = "#111";
    const pos = (e) => {
      const r = lienzo.getBoundingClientRect();
      return [(e.clientX - r.left) * lienzo.width / r.width, (e.clientY - r.top) * lienzo.height / r.height];
    };
    lienzo.addEventListener("pointerdown", (e) => { dibujando = true; lienzo.setPointerCapture(e.pointerId); ctx.beginPath(); ctx.moveTo(...pos(e)); });
    lienzo.addEventListener("pointermove", (e) => { if (!dibujando) return; ctx.lineTo(...pos(e)); ctx.stroke(); });
    lienzo.addEventListener("pointerup", () => { dibujando = false; trazos++; });
    document.querySelector("[data-limpiar-firma]")?.addEventListener("click", () => { ctx.clearRect(0, 0, lienzo.width, lienzo.height); trazos = 0; oculto.value = ""; });
    lienzo.closest("form").addEventListener("submit", () => { if (trazos) oculto.value = lienzo.toDataURL("image/png"); });
  }
});
