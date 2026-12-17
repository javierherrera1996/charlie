import json, re, datetime
def parse(path="data/davivienda.jsonl"):
    out = []
    for l in open(path):
        r = json.loads(l)
        if not r["from"].startswith("BANCO_DAVIVIENDA"): continue
        b = r["body"]
        prod = re.search(r"movimiento de su\s*(.*?)\s*terminada(?: \(o\))? en \*+(\d+)", b)
        fecha = re.search(r"Fecha:\s*(\d{4}/\d{2}/\d{2})", b)
        val = re.search(r"Valor Transacci[oó]n:\s*\$?\s*([\d,\.]+)", b)
        clase = re.search(r"Clase de Movimiento:\s*(.*?)\n", b)
        lugar = re.search(r"Lugar de Transacci[oó]n:\s*(.*?)\n", b)
        if not (prod and fecha and val):
            continue
        v = val.group(1)
        v = float(v.replace(",", "")) if re.search(r",\d{3}(\D|$)", v) or "," not in v else float(v.replace(".", "").replace(",", "."))
        c = (clase.group(1) if clase else "").strip(" .,")
        c = re.sub(r"\s*\.\s*", " ", c).strip()
        if c.startswith("Lugar de"): c = ""
        lg = (lugar.group(1) if lugar else "").strip()
        out.append({"id": r["id"], "fecha": fecha.group(1).replace("/", "-"), "producto": prod.group(1) or "?",
                    "cuenta": prod.group(2), "valor": v, "clase": c, "lugar": lg})
    return out
if __name__ == "__main__":
    import collections
    t = parse(); print(len(t))
    c = collections.Counter()
    for x in t: c[x["lugar"]] += x["valor"]
    for k, v in c.most_common(120): print(f"{v:>14,.0f}  {k}")


def signo(a):
    """+1 si la alerta es plata que entra o se devuelve; −1 si sale."""
    return 1 if re.match(r"Abono|Deposito|Compra Reversada|Correccion|Anulaci", a["clase"]) else -1


def tc_sin_extracto(alertas, tc, fin_tc, dias=10):
    """Alertas de tarjeta de los `dias` antes del corte del último extracto que ese extracto no trae.

    El banco asienta algunas compras días después de hacerlas: el extracto que se cierra ese día no las
    tiene y salen en el siguiente. Mientras tanto se cuentan desde la alerta. Cada línea del extracto
    empata una sola alerta (mismo signo, valor ±3 % por el dólar, fecha ±5 días), así que lo que el
    extracto ya trae no se cuenta dos veces. Cuando llega el extracto siguiente el corte avanza, estas
    alertas quedan fuera de la ventana y desde ahí cuenta solo la línea del extracto."""
    if not tc or not re.match(r"\d{4}-\d{2}-\d{2}$", fin_tc or ""): return []
    corte = datetime.date.fromisoformat(fin_tc)
    desde = (corte - datetime.timedelta(days=dias)).isoformat()
    usadas, quedan = set(), []
    for a in sorted(alertas, key=lambda a: a["fecha"]):
        if not a["producto"].startswith("Tarjeta") or not a["valor"] or not desde < a["fecha"] <= fin_tc: continue
        valor, f = signo(a) * a["valor"], datetime.date.fromisoformat(a["fecha"])
        par = next((i for i, x in enumerate(tc) if i not in usadas and x.get("cuenta", a["cuenta"]) == a["cuenta"]
                    and (x["valor"] > 0) == (valor > 0) and abs(x["valor"] - valor) <= max(1, 0.03 * abs(valor))
                    and abs((datetime.date.fromisoformat(x["fecha"]) - f).days) <= 5), None)
        if par is None: quedan.append(a)
        else: usadas.add(par)
    return quedan
