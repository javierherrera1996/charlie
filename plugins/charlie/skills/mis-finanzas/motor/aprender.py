"""Lo que el sistema aprende de las correcciones del usuario, para no repetir la misma falla.

- clave(): a quién se le pagó, igual para la misma tienda o la misma cuenta aunque el banco lo escriba distinto
  ("Compra MCDONALDS CENTRO NORTE" y "MC DONALD'S 12" → "MCDONALDS"; una transferencia a la cuenta 0055501234567 → "#55501234567").
- aprender(): después de aplicar las correcciones movimiento por movimiento, saca reglas de ellas y de lo que el usuario
  etiquetó por comercio, y las pone en los movimientos que el sistema no supo clasificar (categoría dudosa). Nunca cambia
  lo que ya clasificó una regla general ni lo que el usuario corrigió a mano.
- por_etiquetar(): lo que sigue dudoso, agrupado por comercio o destino, para que el usuario lo etiquete una sola vez.
- patron(): regex que encuentra un texto sin importar espacios, puntuación, mayúsculas ni tildes.
- es_el_mismo(): dos nombres iguales sin importar tildes ni espacios (un pago confirmado cierra su compromiso).

Cuándo aprende de una sola corrección y cuándo pide dos:
  - Compra en un comercio: con una basta (la misma tienda casi siempre es lo mismo).
  - Transferencia a una persona o a una cuenta: hacen falta 2 correcciones que digan lo mismo, porque a la misma persona
    se le paga por cosas distintas.
  - Si las correcciones de una clave no coinciden en la categoría, no hay regla (queda en 'conflictos').
  - La subcategoría solo se generaliza si se repite (o si el usuario la etiquetó por comercio).
Solo librería estándar (Python 3.9+): lo usan la versión instalada y el plugin."""
import collections, datetime, json, os, re, unicodedata

# Palabras que no dicen a quién se le pagó (las ponen los bancos alrededor del comercio).
GENERICAS = set("""
A AL APP ABONO ACH AHORROS B BANCO BANCOLOMBIA BRE BREB BTA CAJERO CODIGO COMERCIO COMPRA COMPRAS COMPRASTE
COMPROBANTE CON CONEX CORRECCION CREDITO CTA CUENTA DAVIVIENDA DAVIPLATA DE DEBITO DEL DEPOSITO DESCUENTO DESDE EFECTIVO
EL EN ENTIDAD ENVIADA ESP ESTABLECIMIENTO FONDOS FRANQ FRANQUICIA HACIA INMEDIATA INTERNACIONAL INTERNET LA LAS LLAVE LOS
MASTER MOVIL NEQUI NO NUMERO O OFICINA OTRA PAGASTE PAGO PAGOS PARA POR PROCESOS PSE QR RECIBIDA RECIBISTE REDEBAN REF
REFERENCIA RETIRO REVERSADA REVERSADO SUCURSAL TARJETA TRANSACCIONAL TRANSF TRANSFERENCIA TRANSFERENCIAS TRANSFERISTE TU
UNA VIRTUAL VISA VOLANTE Y S SA SAS LTDA COP COM CO WWW US USD DOLLAR DOLARES THE AUTOMATICO CAJERO ATM IDEN ORIGEN
DESTINO NIT CC ID DOC DOCUMENTO PAGASTE TRANSFERISTE ENVIASTE RECIBISTE COMPRASTE CODIGO
BBVA GNB SUDAMERIS OCCIDENTE POPULAR AVVILLAS AV VILLAS COLPATRIA SCOTIABANK ITAU CAJA SOCIAL BANCAMIA NU LULO FALABELLA
PICHINCHA SERFINANZA COOPCENTRAL GLOBAL66 AGRARIO BANCOOMEVA CONFIAR MOVII DALE RAPPIPAY
COLOMBIA SU LLAVES QR CARD MASTERCARD MAESTRO AMEX DINERS CREDENCIAL NACIONAL TRANSFIYA VALOR COMPARTIDO PESO PESOS COLOMBIANO
""".split())
# Pasarelas de pago: el comercio real viene después ("BOLD*TIENDA LUNA" → TIENDA LUNA). Si no hay nada después, no hay clave.
PASARELAS = {"DLO", "DLOCAL", "PAYU", "PYU", "EPAYCO", "WOMPI", "BOLD", "PLACETOPAY", "PAYPAL", "SQ", "TST", "MERCADOPAGO", "MERCADOPA",
             "AVAL", "TECNIPAGOS", "PPASARELA", "PASARELA", "ZONAPAGOS", "CREDIBANCO"}
# Palabras de tipo o de lugar: nunca son la clave solas ("AVENIDA SOL", no "AVENIDA").
NO_SOLAS = set("""
ALMACEN AVENIDA CALLE CARRERA CENTRO CLINICA COMERCIAL COMERCIALIZADORA DISTRIBUIDORA DROGUERIA ESTACION FARMACIA GRUPO
INVERSIONES PANADERIA PARQUEADERO PLAZA RESTAURANTE SERVICIO SERVICIOS SUPERMERCADO TIENDA UNIVERSIDAD COLEGIO INSTITUTO
FUNDACION CORPORACION ASOCIACION COOPERATIVA LABORATORIO HOTEL
""".split())
# El nombre del propio usuario como lo escriben los bancos ("LAURA PRUEBA pagaste $…"): nunca es el comercio. build.py lo fija.
PROPIOS = []


def propios(nombres):
    """Nombres del usuario en los bancos (config: nombre_en_bancos). Se quitan antes de buscar la clave."""
    PROPIOS[:] = [n for n in (re.sub(r"[^A-Z0-9]+", " ", sin_tildes(x).upper()).strip() for x in nombres or []) if n]
# Categorías que significan "no sé qué fue": ahí (y solo ahí) se aplican las reglas aprendidas.
DUDOSAS = {"Otros", "Transferencias a terceros", "Transferencias recibidas", "Por aclarar",
           "Gastos vía Daviplata (sin detalle)", "Gastos vía billetera (sin detalle)"}
TRANSFERENCIAS = {"Transferencias a terceros", "Transferencias recibidas"}


def es_dudosa(r):
    cat, sub = r.get("Categoría") or "", r.get("Subcategoría") or ""
    return cat in DUDOSAS or (cat == "Otros ingresos" and sub in ("", "Sin identificar"))


def sin_tildes(s):
    return unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode()


def compacto(s):
    """Solo letras y números, en mayúscula y sin tildes: 'Mc Donald's' → 'MCDONALDS'."""
    return re.sub(r"[^A-Z0-9]", "", sin_tildes(s).upper())


def es_el_mismo(a, b):
    """'Curso de inglés' = 'CURSO DE INGLES' = 'Curso de inglés (diciembre)'."""
    ca, cb = compacto(a), compacto(b)
    return bool(ca and cb) and (ca == cb or (len(cb) >= 6 and ca.startswith(cb)))


def _palabras(texto):
    t = re.sub(r"MERCADO\s*PAGO", " MERCADOPAGO ", sin_tildes(texto).upper())
    t = re.sub(r"(\w)'S\b", r"\1S", t)          # MC DONALD'S → MC DONALDS
    # "LAURA PRUEBA pagaste $50.000 … a la llave 123": lo de antes del verbo es quien paga (el usuario), no a quién
    t = re.sub(r"^.*?\b(PAGASTE|TRANSFERISTE|ENVIASTE|RECIBISTE|COMPRASTE)\b", " ", t)
    t = " " + re.sub(r"[^A-Z0-9]+", " ", t) + " "
    for n in PROPIOS:
        t = t.replace(" " + n + " ", " ")
    out = []
    for w in t.split():
        if len(w) < 2 or w.isdigit() or sum(ch.isdigit() for ch in w) >= 2 or w in GENERICAS:
            continue
        out.append(w)
    while out and out[0] in PASARELAS:
        out.pop(0)
    return [w for w in out if w not in PASARELAS]


def _numeros(texto):
    # sin los ceros de la izquierda; una cuenta "000…0" (el banco no dice cuál) no es un destino
    return [n.lstrip("0") for n in re.findall(r"(?<!\d)\d{8,}(?!\d)", str(texto or "")) if len(n.lstrip("0")) >= 6]


def clave(desc, comercio=None):
    """La clave de a quién se le pagó, o None si la descripción no lo dice (p. ej. 'Transferencia, App Davivienda').
    Primero el nombre del comercio o la persona; si no hay, la cuenta o el celular de destino (8 dígitos o más).
    Un retiro de cajero no tiene clave: el lugar del cajero no dice en qué se gastó la plata."""
    if re.search(r"\bRetiro\b|Cajero|\bAvance\b", str(desc or ""), re.I):
        return None
    # la descripción completa primero; el comercio solo si no es un pedazo de ella (a veces viene cortado: "…a la cu")
    p = _palabras(desc) or ([] if compacto(comercio) in compacto(desc) else _palabras(comercio))
    if p:
        if len(p) == 1 or (len(p[0]) >= 8 and p[0] not in NO_SOLAS):
            return p[0]
        return p[0] + " " + p[1]
    n = _numeros(desc)
    return "#" + n[0] if n else None


def _coincide(regla_clave, desc, comercio=None):
    if regla_clave.startswith("#"):
        return regla_clave[1:] in _numeros(desc)
    k = compacto(regla_clave)
    if len(k) < 2:
        return False
    return "".join(_palabras(desc)).startswith(k) or (compacto(comercio) not in compacto(desc) and "".join(_palabras(comercio)).startswith(k))


def patron(texto):
    """Regex que encuentra `texto` sin importar espacios, puntuación, mayúsculas ni tildes (úsala con re.I).
    'Mc Donalds' encuentra 'MCDONALDS', 'MC DONALD'S' y 'Mc-Donalds'."""
    var = {"A": "AÁÀÂÄ", "E": "EÉÈÊË", "I": "IÍÌÎÏ", "O": "OÓÒÔÖ", "U": "UÚÙÛÜ", "N": "NÑ", "C": "CÇ"}
    c = compacto(texto)
    if not c:
        return re.escape(str(texto or "").strip()) or r"(?!)"
    return r"[\W_]*".join("[" + var[ch] + "]" if ch in var else ch for ch in c)


def _signo(r):
    return "-" if r["Valor"] < 0 else "+"


def reglas(filas, base=None):
    """Reglas aprendidas de las correcciones a mano. filas: movimientos ya con 'Categoría manual'.
    base: {ID: categoría que tenía antes de la corrección} (para saber si era una transferencia).
    Devuelve ({"-|MCDONALDS": regla}, [conflictos])."""
    base = base or {}
    grupos = collections.defaultdict(list)
    for r in filas:
        cat = (r.get("Categoría manual") or "").strip()
        if not cat or cat in DUDOSAS:
            continue
        k = clave(r.get("Descripción"), r.get("Comercio"))
        if k:
            grupos[_signo(r) + "|" + k].append(r)
    out, conflictos = {}, []
    for k, rs in grupos.items():
        cats = collections.Counter(r["Categoría manual"].strip() for r in rs)
        if len(cats) > 1:
            conflictos.append({"clave": k, "categorias": dict(cats)})
            continue
        transferencia = k[2:].startswith("#") or any(base.get(r.get("ID")) in TRANSFERENCIAS for r in rs)
        if transferencia and len(rs) < 2:
            continue
        subs = collections.Counter((r.get("Subcategoría") or "").strip() for r in rs)
        sub, n = subs.most_common(1)[0]
        tipos = {r.get("Tipo") for r in rs}
        out[k] = {"clave": k, "categoria": next(iter(cats)), "subcategoria": sub if n >= 2 and sub != "Clasificado a mano" else "",
                  "tipo": tipos.pop() if len(tipos) == 1 else "", "veces": len(rs), "ultima": max(r.get("Fecha", "") for r in rs),
                  "origen": "tus correcciones"}
    return out, conflictos


def aprender(filas, base=None, etiquetadas=None, guardar=None):
    """Aplica a los movimientos dudosos (sin corrección a mano) las reglas que el usuario etiquetó por comercio
    (etiquetadas: {"-|DRAGON ROJO": {"categoria", "subcategoria", "tipo"}}, ganan) y las que salen de sus correcciones.
    Marca cada uno con 'Aprendido' (de dónde salió). guardar: ruta de un JSON con las reglas, para mirarlas.
    Devuelve {"reglas", "aplicadas", "conflictos"}."""
    aprendidas, conflictos = reglas(filas, base)
    # lo etiquetado gana; dentro de cada grupo, la clave más larga (más específica: "AEROLINEA SUR CENTRO" antes que "AEROLINEA SUR")
    todas = sorted([(k, dict(v, origen="lo que etiquetaste")) for k, v in (etiquetadas or {}).items() if v.get("categoria")],
                   key=lambda kv: -len(kv[0]))
    todas += sorted([(k, v) for k, v in aprendidas.items() if k not in (etiquetadas or {})], key=lambda kv: -len(kv[0]))
    aplicadas = collections.Counter()
    for r in filas:
        if r.get("Categoría manual") or r.get("Tipo") == "Interno" or not es_dudosa(r):
            continue
        s = _signo(r)
        for k, v in todas:
            if k[0] == s and _coincide(k[2:], r.get("Descripción"), r.get("Comercio")):
                r["Categoría"] = v["categoria"]
                r["Subcategoría"] = v.get("subcategoria") or ""
                if v.get("tipo"):
                    r["Tipo"] = v["tipo"]
                r["Aprendido"] = v.get("origen", "") + ": " + k[2:]
                aplicadas[k] += 1
                break
    if guardar:
        doc = {"_generado": datetime.datetime.now().isoformat(timespec="seconds"),
               "_que_es": "Reglas que el sistema aprendió de tus correcciones y etiquetas; solo se aplican a lo que no supo clasificar.",
               "reglas": [dict(v, clave=k, aplicada=aplicadas.get(k, 0)) for k, v in todas], "conflictos": conflictos}
        tmp = guardar + ".tmp"
        with open(tmp, "w") as fh:
            json.dump(doc, fh, ensure_ascii=False, indent=1)
        os.replace(tmp, guardar)
    return {"reglas": len(todas), "aplicadas": sum(aplicadas.values()), "conflictos": len(conflictos)}


def por_etiquetar(filas, maximo=60):
    """Lo que sigue dudoso, agrupado por comercio o destino, de mayor a menor plata. Lo que no dice a quién fue
    (sin clave) no entra: eso se pregunta movimiento por movimiento."""
    g = {}
    for r in filas:
        if r.get("Categoría manual") or r.get("Tipo") == "Interno" or not es_dudosa(r):
            continue
        k = clave(r.get("Descripción"), r.get("Comercio"))
        if not k:
            continue
        x = g.setdefault(_signo(r) + "|" + k, {"clave": _signo(r) + "|" + k, "nombre": k, "veces": 0, "total": 0.0, "ultima": "",
                                               "ejemplo": "", "categoria_actual": r.get("Categoría", "")})
        x["veces"] += 1
        x["total"] += abs(r["Valor"])
        if r.get("Fecha", "") >= x["ultima"]:
            x["ultima"], x["ejemplo"] = r.get("Fecha", ""), (r.get("Descripción") or "")[:80]
    # "DRAGON ROJO CENTRO" va dentro de "DRAGON ROJO": una regla para la clave corta ya cubre las dos (_coincide compara el comienzo)
    raices = []
    for k in sorted(g, key=len):
        x = g[k]
        raiz = next((r for r in raices if r["clave"][0] == k[0] and not k[2:].startswith("#") and not r["nombre"].startswith("#")
                     and compacto(r["nombre"]) and compacto(k[2:]).startswith(compacto(r["nombre"]))), None)
        if raiz:
            raiz["veces"] += x["veces"]
            raiz["total"] += x["total"]
            if x["ultima"] > raiz["ultima"]:
                raiz["ultima"], raiz["ejemplo"] = x["ultima"], x["ejemplo"]
        else:
            raices.append(x)
    return sorted(raices, key=lambda x: -x["total"])[:maximo]
