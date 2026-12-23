"""Lo que ya se ha guardado, para no repetirlo: una nómina o un documento pueden llegar varias veces."""

import csv
from datetime import datetime

from ..almacen import guardar_json, leer_json
from ..config import SALIDA
from ..lectura.nominas import buscar_igual

REPARTOS = SALIDA / "registro_repartos.csv"  # cada nómina guardada
LEIDAS = SALIDA / ".nominas_leidas.json"  # sus cantidades y fechas, por persona, mes y etiqueta
DOCUMENTOS = SALIDA / ".documentos.json"  # «DOC:huella» → dónde está
_GUARDAR_CADA = 20  # anotaciones: si se va la luz, no se pierden más
_COLUMNAS = ["fecha", "documento", "nombre", "anio", "mes", "archivo", "origen", "huella"]


class Registro:
    """Se usa con «with»: al salir quedan guardadas las cantidades leídas, también si algo falla a medias."""

    def __init__(self):
        self._nominas = {(f["documento"], f["huella"]): f for f in _leer_repartos()}
        self._leidas = leer_json(LEIDAS)
        self._documentos = leer_json(DOCUMENTOS)
        self._sin_guardar = 0

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self._guardar()

    def _guardar(self):
        guardar_json(LEIDAS, self._leidas)
        guardar_json(DOCUMENTOS, self._documentos)
        self._sin_guardar = 0

    def _anotado(self):
        self._sin_guardar += 1
        if self._sin_guardar >= _GUARDAR_CADA:
            self._guardar()

    def nomina(self, doc, huella):
        """(año, mes, archivo) de esa misma nómina, si ya se guardó."""
        f = self._nominas.get((doc, huella))
        return (int(f["anio"]), int(f["mes"]), f["archivo"]) if f else None

    def otra_lectura(self, nomina, periodo, sigue_ahi):
        """Una nómina guardada que parece esta misma leída otra vez. Devuelve (la guardada o None, si es seguro)."""
        clave = _clave(nomina, periodo)
        self._leidas[clave] = [a for a in self._leidas.get(clave, []) if sigue_ahi(a["ruta"])]
        return buscar_igual(nomina.importes(), nomina.archivo.lectura.ocr, self._leidas[clave])

    def anotar_nomina(self, nomina, periodo, ficha, ruta):
        fila = {
            "fecha": datetime.now().isoformat(timespec="seconds"),
            "documento": nomina.doc,
            "nombre": ficha["nombre"],
            "anio": periodo[0],
            "mes": periodo[1],
            "archivo": ruta.rsplit("/", 1)[-1],
            "origen": f"{nomina.archivo.nombre} pág. {nomina.donde}",
            "huella": nomina.huella(*periodo),
        }
        self._nominas[nomina.doc, fila["huella"]] = fila
        _anadir_reparto(fila)
        leida = {"importes": nomina.importes(), "ocr": nomina.archivo.lectura.ocr, "ruta": ruta}
        self._leidas.setdefault(_clave(nomina, periodo), []).append(leida)
        self._anotado()

    def documento(self, doc, huella):
        """Dónde se guardó ese mismo archivo, si ya se hizo."""
        return self._documentos.get(f"{doc}:{huella}")

    def anotar_documento(self, doc, huella, ruta):
        self._documentos[f"{doc}:{huella}"] = ruta
        self._anotado()


def _clave(nomina, periodo):
    anio, mes = periodo
    return f"{nomina.doc}|{anio}-{mes:02d}|{nomina.archivo.etiqueta}"


def _leer_repartos():
    if not REPARTOS.exists():
        return []
    with open(REPARTOS, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def _anadir_reparto(fila):
    REPARTOS.parent.mkdir(exist_ok=True)
    nuevo = not REPARTOS.exists()
    with open(REPARTOS, "a", encoding="utf-8-sig", newline="") as f:
        escritor = csv.DictWriter(f, _COLUMNAS, delimiter=";")
        if nuevo:
            escritor.writeheader()
        escritor.writerow(fila)


def cambiar_documento(viejo, nuevo, carpeta_vieja, carpeta_nueva):
    """Lo ya guardado se anota con el documento corregido: así no se vuelve a subir repetido."""

    def ruta_nueva(ruta):
        return carpeta_nueva + ruta.removeprefix(carpeta_vieja) if ruta.startswith(f"{carpeta_vieja}/") else ruta

    def clave_nueva(clave):
        doc = clave[: len(viejo)]
        return nuevo + clave[len(viejo) :] if doc == viejo and clave[len(viejo) :][:1] in ("|", ":") else clave

    filas = _leer_repartos()
    if filas:
        for fila in filas:
            fila["documento"] = nuevo if fila["documento"] == viejo else fila["documento"]
        provisional = REPARTOS.with_suffix(".nuevo")
        with open(provisional, "w", encoding="utf-8-sig", newline="") as f:
            escritor = csv.DictWriter(f, _COLUMNAS, delimiter=";")
            escritor.writeheader()
            escritor.writerows(filas)
        provisional.replace(REPARTOS)

    leidas = {}
    for clave, guardadas in leer_json(LEIDAS).items():
        leidas.setdefault(clave_nueva(clave), []).extend({**a, "ruta": ruta_nueva(a["ruta"])} for a in guardadas)
    guardar_json(LEIDAS, leidas)
    guardar_json(DOCUMENTOS, {clave_nueva(c): ruta_nueva(r) for c, r in leer_json(DOCUMENTOS).items()})
