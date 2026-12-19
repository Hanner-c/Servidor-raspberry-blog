# Panel OLED con ojitos y botón de apagado

Pantalla OLED I2C de 128×64 que muestra unos ojitos según el estado del servidor, y
rota con la red, los recursos y los servicios. Un botón cambia de pantalla, apaga y enciende.

## Conexión (Raspberry Pi 4, apagada y desenchufada)

| Pieza | Pin físico | GPIO |
|---|---|---|
| OLED VCC | 1 | 3.3 V |
| OLED GND | 9 | GND |
| OLED SDA | 15 | GPIO22 |
| OLED SCL | 16 | GPIO23 |
| Botón (una pata) | 5 | GPIO3 |
| Botón (otra pata) | 6 | GND |

Se usa el bus `i2c6` y no el habitual (pines 3 y 5) porque GPIO3 es el pin que puede
encender la Raspberry, y queda para el botón.

## Activar

```bash
~/servidor/panel/activar.sh          # activar, o actualizar tras cambiar panel.py
~/servidor/panel/activar.sh quitar   # desactivar
```

## Botón

- **Toque:** siguiente pantalla.
- **Mantener 3 s:** apagado seguro; soltar antes lo cancela.
- **Toque con el sistema apagado:** enciende.

## Ajustes

En `/etc/default/panel-hc`, y luego `sudo systemctl restart panel-hc`:

- `PANEL_CHIP=sh1106`: para pantallas de 1.3", o si se ve desplazada o con ruido en un borde.
- `PANEL_GIRO=2`: gira la imagen 180°.

## Desarrollo

```bash
python3 -m unittest                 # pruebas
python3 panel.py --vista vista.png  # dibuja las pantallas sin hardware
journalctl -u panel-hc -f           # registro
```
