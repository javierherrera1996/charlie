"""Rehace las pestañas de un Google Sheet sin dejarlo a medias.

Antes eran 4 llamadas seguidas (agregar "tmp", borrar todo, crear las pestañas, borrar "tmp"). Si una corrida moría
entre ellas, o dos corrían a la vez, quedaba una pestaña "tmp" y desde ahí cada actualización fallaba con
'Ya existe una hoja con el nombre "tmp"'. Ahora:
  - pedidos(): todo va en UN batchUpdate, que Google aplica entero o no aplica (atómico). Una "tmp" que haya quedado de
    antes se borra junto con las demás pestañas viejas.
  - tomar_candado(): una sola reconstrucción a la vez en este computador.
Solo Python estándar (3.9+)."""
import itertools, os, time

try:
    import fcntl
except ImportError:   # Windows: sin candado (allí no corre la actualización automática)
    fcntl = None


def pedidos(hojas, tabs):
    """Requests de un solo batchUpdate que deja el Sheet con exactamente `tabs` (vacías, en ese orden).
    hojas: meta["sheets"] de spreadsheets().get. Un Sheet nunca puede quedar sin pestañas: por eso se crea primero una
    pestaña puente con un sheetId propio (así se puede borrar en el mismo batchUpdate) y se borra al final."""
    usados = {h["properties"]["sheetId"] for h in hojas}
    titulos = {h["properties"]["title"] for h in hojas}
    puente = next(i for i in itertools.count(1) if i not in usados)
    nombre = next(n for n in ("_rehaciendo_%d" % k for k in itertools.count(puente)) if n not in titulos and n not in tabs)
    reqs = [{"addSheet": {"properties": {"sheetId": puente, "title": nombre}}}]
    reqs += [{"deleteSheet": {"sheetId": i}} for i in sorted(usados)]
    reqs += [{"addSheet": {"properties": {"title": t}}} for t in tabs]
    reqs.append({"deleteSheet": {"sheetId": puente}})
    return reqs


def tomar_candado(ruta, espera=600):
    """Bloquea `ruta` mientras viva el proceso (el sistema lo suelta solo al terminar, aunque se caiga).
    Si otra corrida lo tiene, espera hasta `espera` segundos y luego se rinde con un error claro.
    Devuelve el archivo abierto: guárdalo en una variable para que no se cierre antes de tiempo."""
    if fcntl is None: return None
    d = os.path.dirname(ruta)
    if d: os.makedirs(d, exist_ok=True)
    f = open(ruta, "w")
    t0 = time.time()
    while True:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return f
        except (BlockingIOError, PermissionError):
            if time.time() - t0 >= espera:
                f.close()
                raise RuntimeError("Otra actualización del Sheet sigue corriendo; esta se salta y se intenta en la próxima.")
            time.sleep(min(5, max(espera, 0.05)))
