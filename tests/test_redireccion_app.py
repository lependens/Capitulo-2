"""La app antigua (site/app/) redirige a Mi riego sin tocar lo guardado en el navegador."""
import unittest
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / "prototipo_web" / "site"
URL = "https://lependens.github.io/mi-riego/"


class Redireccion(unittest.TestCase):
    def test_redirige_y_no_borra_parcelas(self):
        t = (WEB / "app/index.html").read_text(encoding="utf-8") + (WEB / "app/sw.js").read_text(encoding="utf-8")
        self.assertIn(URL, t)
        for x in ("localStorage", "clear(", "removeItem"):
            self.assertNotIn(x, t)
        self.assertEqual(t.count(r"/^riego-v\d+$/"), 2)      # solo las copias de la app antigua: las nuevas empiezan por mi-riego-
        self.assertIn(URL, (WEB / "index.html").read_text(encoding="utf-8"))

    def test_enlaces_antiguos(self):
        self.assertIn('location.replace("./" + location.search + location.hash)', (WEB / "detalle.html").read_text(encoding="utf-8"))
        self.assertTrue((WEB / "fuentes" / "ARCHIVO-OFL.txt").exists())


if __name__ == "__main__":
    unittest.main()
