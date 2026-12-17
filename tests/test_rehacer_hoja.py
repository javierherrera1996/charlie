"""Rehacer las pestañas del Sheet sin dejar una "tmp" huérfana (local/rehacer_hoja.py).

Antes make_sheet hacía 4 llamadas; si una corrida moría a la mitad o dos corrían a la vez quedaba una pestaña "tmp" y
desde ahí todas las actualizaciones fallaban con 'Ya existe una hoja con el nombre "tmp"'. Este Google falso aplica cada
batchUpdate como Google: en orden y todo o nada, con los mismos errores (nombre repetido, pestaña que no existe, Sheet
sin pestañas)."""
import copy, os, sys, tempfile, unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "local"))
import rehacer_hoja

TABS = ["Tablero", "Suscripciones", "Deudas", "Movimientos"]


class ErrorDeGoogle(Exception):
    pass


class SheetFalso:
    def __init__(self, titulos):
        self.hojas = [{"properties": {"sheetId": 1000 + n, "title": t}} for n, t in enumerate(titulos)]

    def get(self):
        return {"sheets": copy.deepcopy(self.hojas)}

    def titulos(self):
        return [h["properties"]["title"] for h in self.hojas]

    def batch_update(self, reqs):
        hojas = copy.deepcopy(self.hojas)   # todo o nada, como Google
        for q in reqs:
            if "addSheet" in q:
                p = dict(q["addSheet"]["properties"])
                if p["title"] in [h["properties"]["title"] for h in hojas]:
                    raise ErrorDeGoogle('Ya existe una hoja con el nombre "%s".' % p["title"])
                if "sheetId" in p and p["sheetId"] in [h["properties"]["sheetId"] for h in hojas]:
                    raise ErrorDeGoogle("sheetId repetido")
                p.setdefault("sheetId", max([h["properties"]["sheetId"] for h in hojas] + [0]) + 7)
                hojas.append({"properties": p})
            elif "deleteSheet" in q:
                i = q["deleteSheet"]["sheetId"]
                if i not in [h["properties"]["sheetId"] for h in hojas]:
                    raise ErrorDeGoogle("No existe la hoja %s" % i)
                if len(hojas) == 1:
                    raise ErrorDeGoogle("No puedes quitar todas las hojas de un documento.")
                hojas = [h for h in hojas if h["properties"]["sheetId"] != i]
        self.hojas = hojas


def cuatro_llamadas_de_antes(s, tabs):
    """Lo que hacía make_sheet.py hasta dic-2026."""
    meta = s.get()
    s.batch_update([{"addSheet": {"properties": {"title": "tmp"}}}] + [{"deleteSheet": {"sheetId": h["properties"]["sheetId"]}} for h in meta["sheets"]])
    s.batch_update([{"addSheet": {"properties": {"title": t}}} for t in tabs])
    tmp = [h for h in s.get()["sheets"] if h["properties"]["title"] == "tmp"][0]["properties"]["sheetId"]
    s.batch_update([{"deleteSheet": {"sheetId": tmp}}])


class RehacerHoja(unittest.TestCase):
    def test_sheet_normal(self):
        s = SheetFalso(TABS + ["Compromisos"])
        s.batch_update(rehacer_hoja.pedidos(s.get()["sheets"], TABS))
        self.assertEqual(s.titulos(), TABS)

    def test_tmp_huerfana_se_recupera(self):
        s = SheetFalso(["tmp"] + TABS)   # lo que dejó una corrida que murió a la mitad
        with self.assertRaises(ErrorDeGoogle):   # así fallaba cada actualización desde el 9-dic
            cuatro_llamadas_de_antes(s, TABS)
        s.batch_update(rehacer_hoja.pedidos(s.get()["sheets"], TABS))
        self.assertEqual(s.titulos(), TABS)

    def test_tmp_huerfana_sola(self):
        s = SheetFalso(["tmp"])   # peor caso: las pestañas reales ya no existen
        s.batch_update(rehacer_hoja.pedidos(s.get()["sheets"], TABS))
        self.assertEqual(s.titulos(), TABS)

    def test_pestana_que_se_llama_como_la_puente(self):
        s = SheetFalso(["_rehaciendo_1", "Tablero"])
        s.batch_update(rehacer_hoja.pedidos(s.get()["sheets"], TABS))
        self.assertEqual(s.titulos(), TABS)

    def test_dos_corridas_a_la_vez_no_dejan_basura(self):
        s = SheetFalso(TABS)
        a, b = rehacer_hoja.pedidos(s.get()["sheets"], TABS), rehacer_hoja.pedidos(s.get()["sheets"], TABS)
        s.batch_update(a)
        with self.assertRaises(ErrorDeGoogle):   # la segunda leyó pestañas que ya no existen: falla entera
            s.batch_update(b)
        self.assertEqual(s.titulos(), TABS)   # y el Sheet queda bien, sin "tmp"

    def test_candado(self):
        ruta = os.path.join(tempfile.mkdtemp(prefix="candado-"), "data", ".make_sheet.lock")
        primero = rehacer_hoja.tomar_candado(ruta)
        if primero is None: self.skipTest("sin fcntl (Windows)")
        with self.assertRaises(RuntimeError):
            rehacer_hoja.tomar_candado(ruta, espera=0)
        primero.close()   # al terminar el proceso el sistema lo suelta solo
        segundo = rehacer_hoja.tomar_candado(ruta, espera=0)
        segundo.close()


if __name__ == "__main__":
    unittest.main()
