"""Saldo de los créditos llevado a hoy (skill/mis-finanzas/motor/reportes.py): el de la pestaña Créditos es el del último
extracto, con su fecha; si después vencieron cuotas, el motor estima el de hoy para que se pueda comparar con la app del banco."""
import datetime, os, sys, unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "local"))
sys.path.insert(0, os.path.join(RAIZ, "skill", "mis-finanzas", "motor"))
import deudas as D
import reportes

HOY = datetime.date(2026, 12, 17)


def credito(**k):
    c = {"nombre": "Libre inversión", "entidad": "Banco X", "saldo": 10000000, "fecha_saldo": "2026-10-15", "tasa_ea": "12",
         "cuota": 500000, "dia_pago": 13, "descuento_nomina": False}
    c.update(k)
    return reportes.credito(c)


class SaldoCreditos(unittest.TestCase):
    def test_cuotas_vencidas(self):
        self.assertEqual(reportes.cuotas_vencidas("2026-10-15", 13, HOY), [datetime.date(2026, 11, 13), datetime.date(2026, 12, 13)])
        self.assertEqual(reportes.cuotas_vencidas("2026-12-13", 13, HOY), [])        # el día del saldo no cuenta
        self.assertEqual(reportes.cuotas_vencidas("2026-01-20", 31, datetime.date(2026, 3, 1)), [datetime.date(2026, 1, 31), datetime.date(2026, 2, 28)])
        self.assertEqual(reportes.cuotas_vencidas("2026-10-15", "penúltimo hábil", HOY), [])
        self.assertEqual(reportes.cuotas_vencidas(None, 13, HOY), [])

    def test_estimado_con_dos_cuotas(self):
        r = reportes.saldo_a_hoy(credito(), HOY)
        i = D.mv(0.12)
        esperado = (10000000 * (1 + i) - 500000) * (1 + i) - 500000
        self.assertEqual(r["cuotas_desde_saldo"], 2)
        self.assertEqual(r["saldo_estimado_hoy"], round(esperado))
        self.assertEqual(r["dias_saldo"], 63)
        self.assertTrue(r["saldo_viejo"])

    def test_cuota_sin_seguros(self):
        con = reportes.saldo_a_hoy(credito(cuota=600000, cuota_sin_seguros=500000), HOY)
        sin = reportes.saldo_a_hoy(credito(), HOY)
        self.assertEqual(con["saldo_estimado_hoy"], sin["saldo_estimado_hoy"])   # los seguros no bajan el saldo
        self.assertFalse(con["estimado_con_cuota_total"])
        self.assertTrue(sin["estimado_con_cuota_total"])

    def test_saldo_reciente(self):
        r = reportes.saldo_a_hoy(credito(fecha_saldo="2026-12-14"), HOY)
        self.assertEqual((r["cuotas_desde_saldo"], r["saldo_estimado_hoy"], r["saldo_viejo"]), (0, 10000000, False))

    def test_sin_fecha_es_viejo(self):
        r = reportes.saldo_a_hoy(credito(fecha_saldo=""), HOY)
        self.assertTrue(r["saldo_viejo"])
        self.assertEqual(r["saldo_estimado_hoy"], 10000000)

    def test_sin_cuota_no_se_mueve(self):
        r = reportes.saldo_a_hoy(credito(cuota=0), HOY)
        self.assertEqual((r["cuotas_desde_saldo"], r["saldo_estimado_hoy"]), (0, 10000000))

    def test_lista_deudas_guarda_el_saldo_del_extracto(self):
        deu = reportes.lista_deudas([credito(), credito(nombre="Hipoteca", saldo=50000000, tasa_ea="11", cuota=900000, fecha_saldo="2026-12-01", dia_pago=28)], [], HOY)
        libre = next(x for x in deu["deudas"] if x["nombre"] == "Libre inversión")
        self.assertEqual((libre["saldo"], libre["fecha_saldo"]), (10000000, "2026-10-15"))   # el del extracto no cambia
        self.assertLess(libre["saldo_estimado_hoy"], 10000000)
        self.assertEqual(deu["saldos_viejos"], ["Libre inversión"])
        self.assertEqual(deu["total_creditos_estimado_hoy"], libre["saldo_estimado_hoy"] + 50000000)


if __name__ == "__main__":
    unittest.main()
