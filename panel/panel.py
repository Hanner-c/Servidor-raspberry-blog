#!/usr/bin/env python3
"""Panel OLED: ojitos, estado del servidor y botón de apagado.

Uso:  panel.py                  funcionamiento normal (necesita pantalla y botón)
      panel.py --vista x.png    dibuja todas las pantallas en un PNG, sin tocar los pines
"""

import argparse
import math
import os
import random
import shutil
import signal
import socket
import subprocess
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field

from PIL import Image, ImageDraw, ImageFont

ANCHO, ALTO = 128, 64
DISCO = "/srv/datos"
SERVICIOS = {
    "Blog": "http://127.0.0.1:8081/",
    "Cotizador": "http://127.0.0.1:8082/login/",
    "Nextcloud": "http://127.0.0.1:8080/status.php",
}
PIN_BOTON = 3  # pin físico 5: el único que también enciende la Raspberry
SEGUNDOS_APAGAR = 3.0
SEGUNDOS_AVISO = 0.6  # desde aquí se muestra la cuenta regresiva
PANTALLAS = ("ojos", "red", "sistema", "servicios")
DURACION = {"ojos": 14, "red": 4, "sistema": 4, "servicios": 4}
PAUSA_TOQUE = 10  # tras un toque, la pantalla elegida se queda este tiempo

_F = "/usr/share/fonts/truetype/dejavu/DejaVuSans"
CHICA = ImageFont.truetype(f"{_F}.ttf", 10)
NEGRITA = ImageFont.truetype(f"{_F}-Bold.ttf", 11)


# ---------- Estado del sistema ----------
@dataclass
class Estado:
    ip: str = ""
    red: str = ""
    temp: float = 0.0
    carga: float = 0.0  # 1.0 = los 4 núcleos ocupados
    ram: float = 0.0
    sd: float = 0.0
    disco: float | None = None  # None = no está montado
    bajo_voltaje: bool = False
    encendido: float = 0.0
    servicios: dict = field(default_factory=dict)

    @property
    def animo(self) -> str:
        fallo = not self.ip or self.disco is None or self.bajo_voltaje
        if fallo or not all(self.servicios.values()):
            # Al arrancar es normal que los servicios tarden: todavía no es un fallo
            return "dormido" if self.encendido < 180 else "preocupado"
        if self.temp >= 70 or self.carga >= 0.9 or self.ram >= 0.9:
            return "cansado"
        return "contento"


def _orden(*args: str) -> str:
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def _responde(url: str) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=5):
            return True
    except urllib.error.HTTPError as e:
        return e.code < 500
    except OSError:
        return False


def _ip() -> str:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("1.1.1.1", 53))  # UDP: no envía nada, solo elige la ruta
            return s.getsockname()[0]
        except OSError:
            return ""


def _red() -> str:
    activas = {}
    for linea in _orden("nmcli", "-t", "-f", "DEVICE,STATE,CONNECTION", "device").splitlines():
        disp, estado, nombre = (linea.split(":", 2) + ["", ""])[:3]
        if estado == "connected":
            activas[disp] = nombre
    if "eth0" in activas:
        return "Cable"
    return activas.get("wlan0", "").removeprefix("netplan-wlan0-") or "Sin red"


def leer_estado() -> Estado:
    with open("/proc/meminfo") as f:
        mem = {p[0]: int(p[1]) for p in (linea.replace(":", "").split() for linea in f)}
    with open("/sys/class/thermal/thermal_zone0/temp") as f:
        temp = int(f.read()) / 1000
    with open("/proc/uptime") as f:
        encendido = float(f.read().split()[0])
    sd = shutil.disk_usage("/")
    disco = None
    if os.path.ismount(DISCO):
        d = shutil.disk_usage(DISCO)
        disco = d.used / d.total
    voltaje = _orden("vcgencmd", "get_throttled").strip().partition("=")[2]
    return Estado(
        ip=_ip(),
        red=_red(),
        temp=temp,
        carga=os.getloadavg()[0] / (os.cpu_count() or 1),
        ram=1 - mem["MemAvailable"] / mem["MemTotal"],
        sd=sd.used / sd.total,
        disco=disco,
        bajo_voltaje=bool(int(voltaje or "0", 16) & 1),
        encendido=encendido,
        servicios={n: _responde(u) for n, u in SERVICIOS.items()},
    )


# ---------- Botón ----------
class Boton:
    """Convierte «presionado sí/no» en acciones. No toca los pines: se puede probar."""

    def __init__(self):
        self.listo = False  # ignora el botón hasta verlo suelto una vez
        self.desde = None

    def actualizar(self, presionado: bool, ahora: float) -> str | None:
        if not self.listo:
            self.listo = not presionado
            return None
        if presionado:
            if self.desde is None:
                self.desde = ahora
            if ahora - self.desde >= SEGUNDOS_APAGAR:
                self.listo, self.desde = False, None
                return "apagar"
            return None
        if self.desde is None:
            return None
        duracion, self.desde = ahora - self.desde, None
        # Menos de 30 ms es ruido; si ya se veía la cuenta regresiva, soltar es cancelar
        return "toque" if 0.03 <= duracion < SEGUNDOS_AVISO else None

    def sosteniendo(self, ahora: float) -> float:
        return 0.0 if self.desde is None else ahora - self.desde


# ---------- Dibujo ----------
def _lienzo():
    img = Image.new("1", (ANCHO, ALTO))
    return img, ImageDraw.Draw(img)


def _recortar(d, texto: str, ancho: int) -> str:
    if d.textlength(texto, font=CHICA) <= ancho:
        return texto
    while texto and d.textlength(texto + "…", font=CHICA) > ancho:
        texto = texto[:-1]
    return texto + "…"


def ojos(animo: str, mirada: int = 0, apertura: float = 1.0, t: float = 0.0) -> Image.Image:
    img, d = _lienzo()
    for lado, cx in ((-1, 36 + mirada), (1, 92 + mirada)):
        cy, w, h = 32, 34, 40
        if animo == "dormido":
            apertura = min(apertura, 0.12)
        alto = max(4, int(h * apertura))
        caja = (cx - w // 2, cy - alto // 2, cx + w // 2, cy + alto // 2)
        d.rounded_rectangle(caja, radius=min(10, alto // 2), fill=1)
        if alto < 16:
            continue
        izq, arr, der, aba = caja
        if animo == "contento":  # la mejilla sube: ojos sonrientes
            d.ellipse((izq - 5, cy + 7, der + 5, cy + 43), fill=0)
        elif animo == "cansado":  # párpado a media altura
            d.rectangle((izq, arr, der, cy - 2), fill=0)
        elif animo == "preocupado":  # cejas caídas hacia afuera
            fuera, dentro = (izq, der) if lado < 0 else (der, izq)
            d.polygon([(fuera, arr - 1), (dentro, arr - 1), (fuera, arr + 17)], fill=0)
    if animo == "dormido":
        for i in range(int(t * 1.5) % 4):
            d.text((100 + i * 8, 16 - i * 6), "z", font=CHICA, fill=1)
    elif animo == "preocupado" and int(t * 2) % 2 == 0:
        d.text((62, 2), "!", font=NEGRITA, fill=1)
    return img


def _titulo(d, texto: str):
    d.rectangle((0, 0, ANCHO, 13), fill=1)
    d.text((3, 0), texto, font=NEGRITA, fill=0)


def _barra(d, y: int, nombre: str, valor: float | None):
    d.text((0, y), nombre, font=CHICA, fill=1)
    if valor is None:
        d.text((40, y), "¡no conectado!", font=CHICA, fill=1)
        return
    d.rectangle((40, y + 3, 96, y + 10), outline=1)
    d.rectangle((40, y + 3, 40 + int(56 * min(1, max(0, valor))), y + 10), fill=1)
    d.text((101, y), f"{valor:.0%}", font=CHICA, fill=1)


def pantalla_red(e: Estado) -> Image.Image:
    img, d = _lienzo()
    _titulo(d, "Red")
    d.text((0, 17), _recortar(d, e.red, ANCHO), font=CHICA, fill=1)
    d.text((0, 32), e.ip or "Sin dirección IP", font=CHICA, fill=1)
    dias, resto = divmod(int(e.encendido), 86400)
    d.text((0, 47), f"Activo: {dias} d {resto // 3600} h {resto % 3600 // 60} min", font=CHICA, fill=1)
    return img


def pantalla_sistema(e: Estado) -> Image.Image:
    img, d = _lienzo()
    _titulo(d, f"Sistema  {e.temp:.0f} °C")
    _barra(d, 15, "CPU", e.carga)
    _barra(d, 27, "RAM", e.ram)
    _barra(d, 39, "SD", e.sd)
    _barra(d, 51, "Disco", e.disco)
    return img


def pantalla_servicios(e: Estado) -> Image.Image:
    img, d = _lienzo()
    _titulo(d, "¡Bajo voltaje!" if e.bajo_voltaje else "Servicios")
    for i, (nombre, ok) in enumerate(e.servicios.items()):
        y = 17 + i * 15
        d.text((0, y), nombre, font=CHICA, fill=1)
        d.text((92, y), "OK" if ok else "FALLA", font=CHICA, fill=1)
    return img


def pantalla_apagar(sosteniendo: float) -> Image.Image:
    img, d = _lienzo()
    faltan = max(1, math.ceil(SEGUNDOS_APAGAR - sosteniendo))
    d.text((64, 12), f"Apagando en {faltan}", font=NEGRITA, fill=1, anchor="mm")
    d.rectangle((8, 26, 120, 36), outline=1)
    d.rectangle((8, 26, 8 + int(112 * min(1, sosteniendo / SEGUNDOS_APAGAR)), 36), fill=1)
    d.text((64, 52), "Suelta para cancelar", font=CHICA, fill=1, anchor="mm")
    return img


class Ojos:
    """Parpadeos y miradas al azar."""

    def __init__(self):
        self.parpadeo = self.cambio = 0.0
        self.mirada = self.destino = 0.0

    def cuadro(self, animo: str, t: float) -> Image.Image:
        if t > self.parpadeo + 0.3:
            self.parpadeo = t + random.uniform(2, 6)
        if t > self.cambio:
            self.destino = random.choice((0, 0, -14, 14, -7, 7))
            self.cambio = t + random.uniform(1.5, 4)
        self.mirada += (self.destino - self.mirada) * 0.35
        avance = (t - self.parpadeo) / 0.3  # 0..1 mientras parpadea
        apertura = abs(2 * avance - 1) if 0 <= avance <= 1 else 1.0
        return ojos(animo, round(self.mirada), apertura, t)


# ---------- Programa principal ----------
def abrir_pantalla():
    from luma.core.interface.serial import i2c
    from luma.oled.device import sh1106, ssd1306

    chip = {"ssd1306": ssd1306, "sh1106": sh1106}[os.environ.get("PANEL_CHIP", "ssd1306")]
    for direccion in (0x3C, 0x3D):
        try:
            pantalla = chip(i2c(port=6, address=direccion), rotate=int(os.environ.get("PANEL_GIRO", "0")))
            pantalla.contrast(90)  # brillo moderado: la OLED dura más
            return pantalla
        except Exception as error:  # luma lanza varios tipos si no hay pantalla
            print(f"Sin pantalla en {direccion:#x}: {error}", flush=True)
    return None


def principal():
    from gpiozero import Button

    pin = Button(PIN_BOTON, pull_up=True)
    boton, animacion = Boton(), Ojos()
    estado = Estado(encendido=0)
    salir = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: salir.set())

    def vigilar():
        nonlocal estado
        while not salir.is_set():
            try:
                estado = leer_estado()
            except Exception as error:
                print(f"No se pudo leer el estado: {error}", flush=True)
            salir.wait(10)

    threading.Thread(target=vigilar, daemon=True).start()
    pantalla, reintento = None, 0.0
    actual, hasta = 0, time.monotonic() + DURACION["ojos"]

    def mostrar(img):
        nonlocal pantalla, reintento
        if pantalla is None:
            return
        try:
            pantalla.display(img)
        except Exception as error:  # cable flojo: el botón debe seguir funcionando
            print(f"Se perdió la pantalla: {error}", flush=True)
            pantalla, reintento = None, time.monotonic() + 15

    while not salir.is_set():
        ahora = time.monotonic()
        if pantalla is None and ahora >= reintento:
            pantalla, reintento = abrir_pantalla(), ahora + 60
        accion = boton.actualizar(pin.is_pressed, ahora)
        if accion == "apagar":
            print("Apagado pedido con el botón", flush=True)
            for paso in range(10, -1, -1):
                mostrar(ojos("cansado", 0, paso / 10))
            subprocess.run(["systemctl", "poweroff"], check=False)
            salir.wait(60)
            break
        if accion == "toque":
            actual, hasta = (actual + 1) % len(PANTALLAS), ahora + PAUSA_TOQUE
        elif ahora >= hasta:
            actual = (actual + 1) % len(PANTALLAS)
            hasta = ahora + DURACION[PANTALLAS[actual]]

        nombre, e = PANTALLAS[actual], estado
        if boton.sosteniendo(ahora) >= SEGUNDOS_AVISO:
            mostrar(pantalla_apagar(boton.sosteniendo(ahora)))
        elif nombre == "ojos":
            mostrar(animacion.cuadro(e.animo, ahora))
        else:
            mostrar({"red": pantalla_red, "sistema": pantalla_sistema, "servicios": pantalla_servicios}[nombre](e))
        salir.wait(0.06)

    if pantalla is not None:
        try:
            pantalla.cleanup()  # la deja en negro: sigue con corriente tras apagar
        except Exception:
            pass


def vista(ruta: str):
    e = leer_estado()
    cuadros = [ojos(a, t=2.0) for a in ("contento", "cansado", "preocupado", "dormido")]
    cuadros += [ojos("contento", 14, 0.4), pantalla_red(e), pantalla_sistema(e), pantalla_servicios(e)]
    cuadros.append(pantalla_apagar(1.2))
    hoja = Image.new("RGB", (3 * 272, 3 * 144), "#334")
    for i, c in enumerate(cuadros):
        hoja.paste(c.resize((256, 128)).convert("RGB"), (8 + i % 3 * 272, 8 + i // 3 * 144))
    hoja.save(ruta)
    print(e, "->", e.animo)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--vista", metavar="PNG")
    a = p.parse_args()
    vista(a.vista) if a.vista else principal()
