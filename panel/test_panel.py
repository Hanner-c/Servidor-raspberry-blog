import unittest

from panel import Boton, Estado

BIEN = dict(ip="1.2.3.4", disco=0.1, encendido=9999, servicios={"Blog": True})


class PruebaBoton(unittest.TestCase):
    def secuencia(self, *pasos):
        b = Boton()
        return [r for r in (b.actualizar(p, t) for p, t in pasos) if r]

    def test_toque_corto(self):
        self.assertEqual(self.secuencia((False, 0), (True, 1), (False, 1.2)), ["toque"])

    def test_sostener_apaga_una_sola_vez(self):
        pasos = [(False, 0)] + [(True, 1 + i / 10) for i in range(100)]
        self.assertEqual(self.secuencia(*pasos), ["apagar"])

    def test_soltar_antes_cancela(self):
        self.assertEqual(self.secuencia((False, 0), (True, 1), (True, 3.5), (False, 3.6)), [])

    def test_presionado_al_arrancar_no_apaga(self):
        self.assertEqual(self.secuencia(*[(True, t) for t in range(20)]), [])


class PruebaAnimo(unittest.TestCase):
    def test_animos(self):
        casos = [
            ({}, "contento"),
            ({"temp": 75}, "cansado"),
            ({"servicios": {"Blog": False}}, "preocupado"),
            ({"disco": None}, "preocupado"),
            ({"servicios": {"Blog": False}, "encendido": 60}, "dormido"),
        ]
        for cambio, animo in casos:
            self.assertEqual(Estado(**{**BIEN, **cambio}).animo, animo, cambio)


if __name__ == "__main__":
    unittest.main()
