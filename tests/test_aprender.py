"""El sistema aprende de las correcciones del usuario y no repite la misma falla (local/aprender.py, compromisos.py).

Casos que pasaron de verdad, con datos inventados: una cadena de comida que el banco escribe pegada ('MCDONALDS') y la regla
general pedía separada; un pago mensual que una vez costó menos y llegó en una alerta sin destinatario, y el sistema seguía
diciendo que no se había pagado aunque el usuario ya lo había confirmado."""
import json, os, re, shutil, sys, tempfile, unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "local"))
import aprender


def mov(i, fecha, valor, desc, cat="Otros", tipo="Gasto", manual="", sub=""):
    return {"ID": i, "Fecha": fecha, "Valor": valor, "Descripción": desc, "Comercio": "", "Fuente": "Banco X Ahorros *1111",
            "Tipo": tipo, "Categoría": manual or cat, "Subcategoría": sub, "Categoría manual": manual}


class Clave(unittest.TestCase):
    def test_el_mismo_comercio_escrito_distinto(self):
        k = aprender.clave("Compra MCDONALDS CENTRO NORTE")
        self.assertEqual(k, "MCDONALDS")
        self.assertTrue(aprender._coincide(k, "MC DONALD'S 12 PLAZA"))
        self.assertTrue(aprender._coincide(aprender.clave("MC DONALD'S 12"), "Compra MCDONALDS CENTRO NORTE"))

    def test_pasarelas_y_palabras_del_banco_no_son_el_comercio(self):
        self.assertEqual(aprender.clave("Compra BOLD*TIENDA LUNA"), "TIENDA LUNA")
        self.assertEqual(aprender.clave("Compra Reversada(o) DLO UBER*RIDES"), "UBER RIDES")
        self.assertIsNone(aprender.clave("MERCADO PAGO*MERCADOPA"))
        self.assertEqual(aprender.clave("Compra AVENIDA SOL BOGOTA"), "AVENIDA SOL")   # 'AVENIDA' sola no dice nada

    def test_transferencia_se_reconoce_por_la_cuenta_de_destino(self):
        self.assertEqual(aprender.clave("Descuento Por Transferencia De Fondos 0099887766554 107568"), "#99887766554")
        self.assertIsNone(aprender.clave("Descuento Transferencia, App Davivienda"))   # no dice a quién: se pregunta
        self.assertIsNone(aprender.clave("Transferencia A Llave Otra Entidad Redeban BreB"))

    def test_el_nombre_del_usuario_nunca_es_el_comercio(self):
        aprender.propios(["LAURA PRUEBA GOMEZ"])
        try:
            self.assertEqual(aprender.clave("LAURA PRUEBA GOMEZ pagaste $20,000.00 por codigo QR desde tu cuenta *1111 a la llave 0012345678 el"),
                             "#12345678")
        finally:
            aprender.propios([])

    def test_lo_que_no_dice_a_quien_no_tiene_clave(self):
        self.assertIsNone(aprender.clave("Abono Transferencia ACH, 0000000000000000000000000"))   # cuenta en ceros
        self.assertIsNone(aprender.clave("Retiro en Cajero Automatico. CENTRO COMERCIAL LUNA"))   # el cajero no dice en qué
        self.assertIsNone(aprender.clave("Compra 0000000000000000000000000 FRANQUICIA MASTER CARD"))
        self.assertIsNone(aprender.clave("Compra EPAYCO.COM S.A.S Compras y Pagos PSE"))
        # el comercio cortado ("…a la cu") no inventa una clave
        self.assertIsNone(aprender.clave("Transferiste $90,000.00 por QR desde tu cuenta 1111 a la cuenta 2222, el 2026/03/08",
                                         "Transferiste $90,000.00 por QR desde tu cuenta 1111 a la cu"))

    def test_patron_flexible_y_mismo_nombre(self):
        self.assertTrue(re.search(aprender.patron("Mc Donalds"), "COMPRA MC-DONALD'S CENTRO", re.I))
        self.assertTrue(re.search(aprender.patron("Panadería La Espiga"), "PANADERIA LA ESPIGA", re.I))
        self.assertFalse(re.search(aprender.patron("Mc Donalds"), "COMPRA MC DONAS", re.I))
        self.assertTrue(aprender.es_el_mismo("CURSO DE INGLES (marzo)", "Curso de inglés"))
        self.assertFalse(aprender.es_el_mismo("Curso", "Curso de inglés"))


class Aprende(unittest.TestCase):
    def test_un_comercio_corregido_una_vez_se_clasifica_solo(self):
        filas = [mov("c1", "2026-01-10", -32000, "Compra DRAGON ROJO", manual="Comida"),
                 mov("n1", "2026-03-02", -41000, "Compra DRAGON ROJO")]
        r = aprender.aprender(filas, base={"c1": "Otros"})
        self.assertEqual((filas[1]["Categoría"], filas[1]["Aprendido"]), ("Comida", "tus correcciones: DRAGON ROJO"))
        self.assertEqual(r["aplicadas"], 1)

    def test_no_toca_lo_que_ya_clasifico_una_regla_ni_lo_corregido(self):
        filas = [mov("c1", "2026-01-10", -32000, "Compra DRAGON ROJO", manual="Comida"),
                 mov("n1", "2026-03-02", -41000, "Compra DRAGON ROJO", cat="Viajes")]
        aprender.aprender(filas)
        self.assertEqual(filas[1]["Categoría"], "Viajes")
        self.assertNotIn("Aprendido", filas[1])

    def test_a_una_persona_se_le_aprende_con_dos_correcciones_iguales(self):
        desc = "Descuento Por Transferencia De Fondos 0099887766554 1"
        una = [mov("c1", "2026-01-05", -600000, desc, manual="Educación", sub="Curso de idiomas"),
               mov("n1", "2026-03-05", -600000, desc, cat="Transferencias a terceros")]
        aprender.aprender(una, base={"c1": "Transferencias a terceros"})
        self.assertEqual(una[1]["Categoría"], "Transferencias a terceros")   # una sola no basta
        dos = [mov("c1", "2026-01-05", -600000, desc, manual="Educación", sub="Curso de idiomas"),
               mov("c2", "2026-02-05", -600000, desc, manual="Educación", sub="Curso de idiomas"),
               mov("n1", "2026-03-05", -600000, desc, cat="Transferencias a terceros")]
        aprender.aprender(dos, base={"c1": "Transferencias a terceros", "c2": "Transferencias a terceros"})
        self.assertEqual((dos[2]["Categoría"], dos[2]["Subcategoría"]), ("Educación", "Curso de idiomas"))

    def test_correcciones_que_no_coinciden_no_hacen_regla(self):
        filas = [mov("c1", "2026-01-10", -10000, "Compra TIENDA LUNA", manual="Comida"),
                 mov("c2", "2026-02-10", -90000, "Compra TIENDA LUNA", manual="Regalos"),
                 mov("n1", "2026-03-10", -20000, "Compra TIENDA LUNA")]
        r = aprender.aprender(filas)
        self.assertEqual((filas[2]["Categoría"], r["conflictos"]), ("Otros", 1))

    def test_lo_etiquetado_por_comercio_gana_y_respeta_el_signo(self):
        filas = [mov("c1", "2026-01-10", -32000, "Compra DRAGON ROJO", manual="Comida"),
                 mov("n1", "2026-03-02", -41000, "Compra DRAGON ROJO"),
                 mov("n2", "2026-03-03", 41000, "Abono DRAGON ROJO", cat="Otros ingresos", tipo="Ingreso")]
        aprender.aprender(filas, etiquetadas={"-|DRAGON ROJO": {"categoria": "Comida", "subcategoria": "Restaurante chino"}})
        self.assertEqual((filas[1]["Subcategoría"], filas[1]["Aprendido"]), ("Restaurante chino", "lo que etiquetaste: DRAGON ROJO"))
        self.assertEqual(filas[2]["Categoría"], "Otros ingresos")   # una devolución no es una compra

    def test_guarda_las_reglas_para_mirarlas(self):
        d = tempfile.mkdtemp()
        try:
            ruta = os.path.join(d, "reglas.json")
            aprender.aprender([mov("c1", "2026-01-10", -32000, "Compra DRAGON ROJO", manual="Comida"),
                               mov("n1", "2026-03-02", -41000, "Compra DRAGON ROJO")], guardar=ruta)
            with open(ruta) as fh:
                doc = json.load(fh)
            self.assertEqual([(x["clave"], x["aplicada"]) for x in doc["reglas"]], [("-|DRAGON ROJO", 1)])
        finally:
            shutil.rmtree(d)

    def test_por_etiquetar_agrupa_por_comercio(self):
        filas = [mov("a", "2026-03-01", -200000, "Compra DRAGON ROJO"), mov("b", "2026-03-08", -50000, "Compra DRAGON ROJO CENTRO"),
                 mov("c", "2026-03-02", -9000, "Compra KIOSKO SOL"), mov("d", "2026-03-02", -70000, "Descuento Transferencia, App Davivienda"),
                 mov("e", "2026-03-03", -15000, "Compra PIZZA X", cat="Comida")]
        lista = aprender.por_etiquetar(filas)
        self.assertEqual([(x["nombre"], x["veces"], x["total"]) for x in lista], [("DRAGON ROJO", 2, 250000.0), ("KIOSKO SOL", 1, 9000.0)])


class CompromisoSeCierra(unittest.TestCase):
    """Un pago confirmado por el usuario cierra su compromiso aunque cueste otra cosa; uno parecido sin destinatario
    queda 'probablemente pagado' (para confirmar) en vez de 'atrasado'."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, os.path.join(RAIZ, "tests"))
        from test_usuario_nuevo import CONFIG
        cls.dir = tempfile.mkdtemp()
        for f in os.listdir(os.path.join(RAIZ, "local")):
            if f.endswith(".py"):
                shutil.copyfile(os.path.join(RAIZ, "local", f), os.path.join(cls.dir, f))
        # el reemplazo de 'holidays' del plugin (solo librería estándar): así corre también sin las dependencias de local/
        shutil.copyfile(os.path.join(RAIZ, "skill", "mis-finanzas", "motor", "holidays.py"), os.path.join(cls.dir, "holidays.py"))
        with open(os.path.join(cls.dir, "config.json"), "w") as fh:
            json.dump(CONFIG, fh)
        cls.antes = os.getcwd()
        os.chdir(cls.dir)
        sys.path.insert(0, cls.dir)
        for m in ("config", "agente", "compromisos", "aprender", "holidays"):
            sys.modules.pop(m, None)
        import agente, compromisos
        cls.agente, cls.compromisos = agente, compromisos
        cls.hoy = __import__("datetime").date(2026, 3, 20)

    @classmethod
    def tearDownClass(cls):
        os.chdir(cls.antes)
        sys.path.remove(cls.dir)
        for m in ("config", "agente", "compromisos", "aprender", "holidays"):
            sys.modules.pop(m, None)
        shutil.rmtree(cls.dir)

    PAGO = {"nombre": "Curso de idiomas", "dia": 5, "monto": 600000, "tipo": "fijo", "buscar": "0099887766554"}

    def estados(self, marzo):
        movs = [dict(mov("feb", "2026-02-03", -600000, "Descuento Por Transferencia De Fondos 0099887766554 1", cat="Educación"),
                     Fuente="Banco X Ahorros *1111")] + marzo
        return {c["periodo"]: c for c in self.compromisos.lista(movs, [self.PAGO], hoy=self.hoy)}

    def test_confirmado_por_el_usuario_cierra_aunque_cueste_menos(self):
        c = self.estados([mov("mar", "2026-03-09", -450000, "Descuento Transferencia, App Davivienda",
                              manual="Educación", sub="Curso de idiomas")])["2026-03"]
        self.assertEqual((c["estado"], c["pagado"]), ("pagado", 450000))

    def test_basta_con_poner_el_nombre_del_pago_en_la_categoria(self):
        c = self.estados([mov("mar", "2026-03-09", -450000, "Descuento Transferencia, App Davivienda",
                              manual="Curso de idiomas")])["2026-03"]
        self.assertEqual(c["estado"], "pagado")

    def test_transferencia_parecida_sin_destino_queda_probable_y_lo_dice(self):
        c = self.estados([mov("mar", "2026-03-09", -450000, "Descuento Transferencia, App Davivienda",
                              cat="Transferencias a terceros")])["2026-03"]
        self.assertEqual(c["estado"], "pagado_probable")
        self.assertIn("no los $600.000 de siempre", c["deduccion"])

    def test_muy_lejos_del_monto_sigue_atrasado(self):
        c = self.estados([mov("mar", "2026-03-09", -150000, "Descuento Transferencia, App Davivienda",
                              cat="Transferencias a terceros")])["2026-03"]
        self.assertEqual(c["estado"], "atrasado")


if __name__ == "__main__":
    unittest.main()
