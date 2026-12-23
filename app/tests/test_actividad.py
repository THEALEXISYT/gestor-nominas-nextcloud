"""El contador de lo que se está haciendo y el historial."""

import threading

from navegador import Navegador
from papeles import ANA, LUIS, contrato, nomina, pdf

from nominas import avance
from nominas.config import SALIDA
from nominas.reparto import actividad, altas, cambios
from nominas.reparto.repartir import repartir

SUBIR = "Gestion de nominas/Subir nominas aqui"
DE_LUIS = "Trabajadores/Luis Gil Mora (12345678Z)"


def apuntado():
    return [(a["que"], a["documento"], a["carpeta"]) for a in reversed(actividad.ultimas())]


def test_queda_apuntado_quien_se_crea_y_donde_va_cada_archivo(nube, gestion):
    nube.poner(f"{SUBIR}/enero.pdf", pdf(nomina(LUIS)))
    repartir(gestion)
    nube.poner(f"{SUBIR}/contrato.pdf", pdf(contrato(LUIS)))
    repartir(gestion)
    assert sorted(apuntado()) == [
        ("alta", LUIS[0], DE_LUIS),
        ("documento", LUIS[0], DE_LUIS),
        ("nomina", LUIS[0], f"{DE_LUIS}/2026/01 - Enero"),
    ]
    assert avance.en_marcha() == []


def test_sin_contrasenas_ni_repetidos(nube, gestion):
    for vuelta in range(2):
        nube.poner(f"{SUBIR}/enero {vuelta}.pdf", pdf(nomina(LUIS)))
        repartir(gestion)
    assert [que for que, *_ in apuntado()] == ["alta", "nomina"]
    assert nube.usuarios[LUIS[0]]["password"] not in actividad.HISTORIAL.read_text(encoding="utf-8")


def test_corregir_y_borrar_cambian_el_historial(nube, gestion):
    ficha, _ = altas.dar_de_alta(gestion, LUIS[0], "Luis Gil Mora")
    nuevo = "87654321X"
    cambios.corregir_documento(gestion, ficha, nuevo, "Clave-de-prueba-2026", lambda *a: None)
    carpeta = f"Trabajadores/Luis Gil Mora ({nuevo})"
    assert apuntado() == [("alta", nuevo, carpeta), ("corregido", nuevo, carpeta)]
    cambios.borrar_trabajador(gestion, gestion.nc.trabajadores()[nuevo])
    assert apuntado() == [("borrado", "", "")]


def test_el_contador_se_ve_desde_fuera_y_lo_que_dejo_un_apagon_no(nube):
    (SALIDA / ".en_marcha-1-apagon").write_text('["Creando usuarios", 1, 2]', encoding="utf-8")
    vistos = []
    with avance.marcha("Guardando nóminas") as marcar:
        marcar(3, 8)
        otro = threading.Thread(target=lambda: vistos.append(avance.en_marcha()))
        otro.start()
        otro.join()
    assert vistos == [[["Guardando nóminas", 3, 8]]]
    assert avance.en_marcha() == [] and not list(SALIDA.glob(".en_marcha-*"))


def test_el_panel_ensena_contador_e_historial_solo_a_quien_gestiona(app, nube, gestora):
    with avance.marcha("Creando usuarios") as marcar:
        marcar(4, 9)
        assert "Creando usuarios: 4 de 9" in gestora.ver("/nominas/actividad").text
    assert "Historial" in gestora.ver("/nominas").text
    assert Navegador(app, ANA[0]).ver("/nominas/actividad").status_code == 403


def test_el_historial_lleva_a_la_carpeta_y_no_ejecuta_nombres(gestion, gestora):
    altas.dar_de_alta(gestion, LUIS[0], "<b>Luis</b>")
    pagina = gestora.ver("/nominas/actividad").text
    assert "<b>Luis" not in pagina and "&lt;b&gt;Luis" in pagina
    assert "apps/files/?dir=/Trabajadores/" in pagina and "<strong>Hoy:</strong> 1 usuarios creados" in pagina
