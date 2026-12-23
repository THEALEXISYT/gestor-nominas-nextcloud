"""Guardar cada nómina en Trabajadores/Nombre (DOC)/año/mes, una sola vez."""

from collections import defaultdict

from ..lectura.nominas import REPETIDA, SIN_MES
from ..periodo import MESES, carpeta_de_mes
from ..personalizar.informe import APARTADOS
from . import actividad
from .carpetas import SUBIR
from .informe import HECHO, YA_ESTABA, linea


class Guardador:
    def __init__(self, g, trabajadores, registro, informe):
        self.nc = g.nc
        self.trabajadores = trabajadores
        self.registro = registro
        self.informe = informe
        self.meses = defaultdict(set)  # (año, mes) → quién tiene nómina

    def guardar(self, nomina):
        """Devuelve None o, si hace falta que alguien la mire, la Dudosa."""
        ficha, periodo = self.trabajadores[nomina.doc], nomina.periodo or nomina.archivo.pista
        if not periodo:
            motivo = f"no encuentro el mes; mete el PDF en una carpeta llamada 2025-03 dentro de «{SUBIR}»"
            return nomina.dudosa(motivo, SIN_MES)
        nomina.archivo.periodo = nomina.archivo.periodo or periodo
        self.meses[periodo].add(nomina.doc)

        guardada, seguro = self._ya_guardada(nomina, periodo, ficha)
        if seguro:
            self.informe.nominas.append(linea(YA_ESTABA, ficha, "ya estaba subida"))
            return None
        if guardada:
            return nomina.dudosa(
                f"parece la misma que «{guardada.rsplit('/', 1)[-1]}» de {periodo[1]:02d}/{periodo[0]}, ya guardada, "
                "pero no se lee igual. Compáralas: si es una corrección, muévela a la carpeta del trabajador; "
                "si no, bórrala",
                REPETIDA,
            )
        nombre = f"Nomina {periodo[0]}-{periodo[1]:02d} {nomina.archivo.etiqueta}".rstrip() + ".pdf"
        ruta = self.nc.guardar_a_trabajador(ficha["uid"], nombre, nomina.pdf(), carpeta_de_mes(*periodo))
        self.registro.anotar_nomina(nomina, periodo, ficha, ruta)
        mes = f"{MESES[periodo[1] - 1].lower()} {periodo[0]}"
        actividad.anotar(actividad.NOMINA, ruta.rsplit("/", 1)[0], ficha, mes)
        self.informe.nominas.append(linea(HECHO, ficha, f"→ {'/'.join(ruta.split('/')[-3:])}"))
        return None

    def _ya_guardada(self, nomina, periodo, ficha):
        """Devuelve (ruta de la guardada o None, si es seguro que es la misma)."""
        previa = self.registro.nomina(nomina.doc, nomina.huella(*periodo))
        if previa:
            anio, mes, archivo = previa
            ruta = f"{self.nc.carpeta_trabajador(ficha['uid'])}/{carpeta_de_mes(anio, mes)}/{archivo}"
            if self.nc.existe(ruta):  # si alguien la borró de la nube, se vuelve a subir
                return ruta, True
        guardada, seguro = self.registro.otra_lectura(nomina, periodo, self.nc.existe)
        return guardada and guardada["ruta"], seguro

    def sin_nomina(self):
        """Quién se ha quedado sin ella en los meses que vienen «de todos» (no en el año antiguo de una sola
        persona): [(título, líneas)]"""
        secciones = []
        for (anio, mes), con_nomina in sorted(self.meses.items()):
            faltan = [f for doc, f in self.trabajadores.items() if f["activo"] and doc not in con_nomina]
            if len(con_nomina) >= 3 and faltan:
                titulo = APARTADOS.get("sin_nomina", "").format(mes=MESES[mes - 1].lower(), anio=anio)
                secciones.append((titulo, sorted(f"   - {f['documento']} {f['nombre']}" for f in faltan)))
        return secciones
