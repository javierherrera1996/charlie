"""Compras con tarjeta de los días antes del corte que el extracto todavía no trae (parse_davi.tc_sin_extracto).

Antes solo se agregaban las alertas posteriores al corte: lo que el banco asentaba días después se perdía hasta el
extracto siguiente. Datos inventados."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "local"))
from parse_davi import tc_sin_extracto, signo

CORTE = "2026-03-08"


def alerta(fecha, valor, clase="Compra", lugar="TIENDA", cuenta="1111"):
    return {"id": f"{fecha}-{valor}-{lugar}", "fecha": fecha, "producto": "Tarjeta de Crédito", "cuenta": cuenta,
            "valor": valor, "clase": clase, "lugar": lugar}


def linea(fecha, valor, cuenta="1111"):
    return {"fuente": "Davivienda TC", "cuenta": cuenta, "fecha": fecha, "valor": valor, "desc": "TIENDA"}


class TcSinExtracto(unittest.TestCase):
    def test_compra_que_el_extracto_no_trae_se_queda(self):
        a = alerta("2026-03-07", 50000)
        self.assertEqual(tc_sin_extracto([a], [linea("2026-03-01", -10000)], CORTE), [a])

    def test_compra_que_el_extracto_ya_trae_no_se_cuenta_dos_veces(self):
        self.assertEqual(tc_sin_extracto([alerta("2026-03-06", 50000)], [linea("2026-03-07", -50000)], CORTE), [])

    def test_cada_linea_del_extracto_empata_una_sola_alerta(self):
        a1, a2 = alerta("2026-03-07", 6800, lugar="UBER"), alerta("2026-03-07", 6800, lugar="UBER")
        self.assertEqual(len(tc_sin_extracto([a1, a2], [linea("2026-03-07", -6800)], CORTE)), 1)

    def test_el_dolar_mueve_el_valor_unos_pesos(self):
        # cobro en dólares: la alerta dice $2.649 y el extracto $2.701
        self.assertEqual(tc_sin_extracto([alerta("2026-03-02", 2649)], [linea("2026-03-03", -2701)], CORTE), [])

    def test_fuera_de_la_ventana_no_se_toca(self):
        viejas = [alerta("2026-02-20", 9000), alerta("2026-03-12", 9000)]   # mucho antes del corte / después (va por otro lado)
        self.assertEqual(tc_sin_extracto(viejas, [linea("2026-03-01", -1)], CORTE), [])

    def test_reversion_no_empata_con_una_compra(self):
        r = alerta("2026-03-08", 6800, clase="Compra Reversada(o)")
        self.assertEqual(signo(r), 1)
        self.assertEqual(tc_sin_extracto([r], [linea("2026-03-08", -6800)], CORTE), [r])

    def test_otra_tarjeta_no_empata(self):
        a = alerta("2026-03-07", 50000, cuenta="2222")
        self.assertEqual(tc_sin_extracto([a], [linea("2026-03-07", -50000, cuenta="1111")], CORTE), [a])

    def test_con_el_extracto_siguiente_la_alerta_sale_y_cuenta_solo_la_linea(self):
        a = alerta("2026-03-07", 50000)
        tc = [linea("2026-03-07", -50000), linea("2026-04-08", -1000)]   # el extracto de abril ya la trae
        self.assertEqual(tc_sin_extracto([a], tc, "2026-04-08"), [])

    def test_sin_extracto_no_hace_nada(self):
        self.assertEqual(tc_sin_extracto([alerta("2026-03-07", 50000)], [], CORTE), [])
        self.assertEqual(tc_sin_extracto([alerta("2026-03-07", 50000)], [linea("2026-03-01", -1)], "0000"), [])


if __name__ == "__main__":
    unittest.main()
