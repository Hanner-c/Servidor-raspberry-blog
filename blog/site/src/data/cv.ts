import pcbJlcpcb from '../assets/sobre-mi/pcb-jlcpcb.jpg';

// Datos del currículum que se muestran en «Sobre mí» (sin teléfono ni dirección).
export const perfil = {
  nombre: 'Hanner Chuc',
  titular: 'Estudiante de Ingeniería en Electrónica · Sistemas embebidos y robótica',
  ciudad: 'Quetzaltenango, Guatemala',
  resumen:
    'Estudiante de séptimo semestre de Ingeniería en Electrónica, Informática y Ciencias de la Computación con experiencia práctica en sistemas embebidos, robótica, mantenimiento industrial, visión por computadora y dispositivos de rehabilitación. He desarrollado prototipos completos con Arduino, ESP32 y Raspberry Pi, desde el control de motores y sensores hasta interfaces HMI en Python.',
  github: 'https://github.com/Hanner-c',
};

export const experiencia: {
  puesto: string; lugar: string; periodo: string; puntos: string[];
  foto?: { src: ImageMetadata; alt: string };
}[] = [
  {
    puesto: 'Técnico de mantenimiento industrial',
    lugar: 'GES, Global Electric Systems',
    periodo: '2026 – actualidad',
    puntos: ['Mantenimiento industrial a instituciones como INTECAP, sedes Totonicapán y Quiché.'],
  },
  {
    puesto: 'Técnico en electrónica (independiente)',
    lugar: 'Hanner_C (antes «El rincón del Técnico»), Quetzaltenango',
    periodo: '2022 – actualidad',
    puntos: [
      'Servicio técnico, diagnóstico y reparación de equipos electrónicos.',
      'Elaboración de cotizaciones y hojas de servicio para clientes.',
      'Diseño e impresión 3D de piezas funcionales.',
      'Diseño de placas (PCB) en EasyEDA, fabricadas en China con JLCPCB.',
    ],
    foto: { src: pcbJlcpcb, alt: 'PCB verde fabricada por JLCPCB con un módulo ESP32 con puerto Ethernet' },
  },
];

export const educacion = [
  {
    titulo: 'Ingeniería en Electrónica, Informática y Ciencias de la Computación',
    lugar: 'Universidad Mesoamericana, sede Quetzaltenango',
    periodo: '2023 – actualidad (séptimo semestre)',
  },
  {
    titulo: 'Perito en Electrónica y Dispositivos Digitales',
    lugar: 'CEA, Centro de Estudios Avanzados, Totonicapán',
    periodo: '2022',
  },
];

export const habilidades: [string, string[]][] = [
  ['Microcontroladores y plataformas', ['Arduino', 'ESP32', 'ESP32-C3', 'ESP8266', 'Raspberry Pi 3/4/5', 'PIC18F4550', 'LaunchPad']],
  ['Programación', ['Python', 'C/C++', 'Node.js (Johnny-Five)', 'Linux']],
  ['Visión por computadora', ['YOLOv8', 'OpenCV', 'ONNX']],
  ['Automatización y control', ['PLC', 'Contactores', 'Robots industriales', 'PID', 'Motores DC, paso a paso y brushless', 'Encoders', 'L298N · DRV8825 · TMC2209 · BTS7960']],
  ['Comunicación', ['Serial UART', 'I2C', 'WebSocket', 'HTTP', 'WiFi']],
  ['Diseño y fabricación', ['FreeCAD', 'Impresión 3D', 'PCB en EasyEDA', 'Fabricación con JLCPCB', 'RoboDK (robots KUKA)']],
  ['Interfaces HMI', ['Tkinter', 'Pygame', 'Páginas web en ESP']],
  ['Documentación', ['LaTeX/Overleaf (IEEE)', 'Word (APA)']],
  ['Redes', ['Factibilidad de enlaces de fibra óptica y microondas']],
];

export const idiomas = [
  ['Español', 'nativo'],
  ['Inglés', 'intermedio (B1)'],
];
