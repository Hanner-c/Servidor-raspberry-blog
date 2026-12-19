#!/usr/bin/env bash
# Activa el panel OLED y el botón.   ./activar.sh        activar o actualizar
#                                    ./activar.sh quitar desactivar
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
CONFIG=/boot/firmware/config.txt
LINEA="dtoverlay=i2c6,pins_22_23"

if [[ "${1:-}" == quitar ]]; then
    sudo systemctl disable --now panel-hc.service 2>/dev/null || true
    sudo rm -rf /etc/systemd/system/panel-hc.service /usr/local/lib/panel-hc /etc/modules-load.d/panel-hc.conf
    sudo sed -i "/^# Panel OLED/d; /^$LINEA\$/d" "$CONFIG"
    sudo systemctl daemon-reload
    echo "Panel desactivado."
    exit 0
fi

sudo apt-get install -y -q python3-luma.oled python3-gpiozero python3-lgpio i2c-tools fonts-dejavu-core >/dev/null

if ! grep -qx "$LINEA" "$CONFIG"; then
    sudo cp "$CONFIG" "$CONFIG.antes-panel"
    printf '\n[all]\n# Panel OLED (GPIO22 = SDA, GPIO23 = SCL)\n%s\n' "$LINEA" | sudo tee -a "$CONFIG" >/dev/null
fi
echo i2c-dev | sudo tee /etc/modules-load.d/panel-hc.conf >/dev/null
sudo modprobe i2c-dev
[[ -e /dev/i2c-6 ]] || sudo dtoverlay i2c6 pins_22_23
sleep 1

sudo install -D -m 644 panel.py /usr/local/lib/panel-hc/panel.py
sudo install -m 644 panel-hc.service /etc/systemd/system/panel-hc.service
sudo systemctl daemon-reload
sudo systemctl enable -q panel-hc.service
sudo systemctl restart panel-hc.service

if sudo i2cdetect -y 6 0x3c 0x3d 2>/dev/null | grep -qE ' 3[cd]'; then
    echo "✔ Pantalla detectada. Ya deberías ver los ojitos."
else
    echo "✘ No encuentro la pantalla. Apaga, revisa los cables (VCC 1, GND 9, SDA 15, SCL 16) y enciende."
    echo "  El programa quedó activo y la mostrará cuando esté bien conectada."
fi
echo "Estado del servicio: $(systemctl is-active panel-hc.service)"
