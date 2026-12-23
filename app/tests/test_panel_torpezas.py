"""Lo que hace la gente con el panel: doble clic, nombres de archivo imposibles, números que no son de nadie…"""

import io
import threading

import pytest
from navegador import PANEL
from papeles import ANA, LUIS, nomina, pdf

from nominas.config import SALIDA
from nominas.reparto.turno import turno

DE_ANA = "Trabajadores/Ana Ruiz Soto (48392017V)"
DE_ENERO = "2026/01 - Enero/Nomina 2026-01.pdf"


def archivo(nombre, contenido=None):
    return io.BytesIO(contenido or pdf(nomina(ANA))), nombre


@pytest.mark.parametrize("numero", ["B12345674", "612345678"])
def test_lo_que_no_parece_un_pasaporte_hay_que_confirmarlo(nube, gestora, numero):
    r = gestora.enviar("/alta", documento=numero, nombre="John", apellidos="Smith")
    assert 'name="confirmado"' in r.text and 'value="John"' in r.text and numero not in nube.usuarios
    gestora.enviar("/alta", documento=numero, nombre="John", apellidos="Smith", confirmado="on")
    assert numero in nube.usuarios


@pytest.mark.parametrize("numero", ["28001", "48392017", "X1234567", "", "ABC", "9" * 3000])
def test_lo_que_no_es_un_documento_no_se_da_de_alta(nube, gestora, numero):
    antes = set(nube.usuarios)
    assert "no es válido" in gestora.enviar("/alta", documento=numero, nombre="John").text
    assert set(nube.usuarios) == antes


def test_dar_de_alta_dos_veces_no_cambia_la_contrasena(nube, gestora):
    gestora.enviar("/alta", documento=LUIS[0], nombre="Luis Gil")
    password = nube.usuarios[LUIS[0]]["password"]
    assert "Ya" in gestora.enviar("/alta", documento=LUIS[0], nombre="Otro").text
    assert nube.usuarios[LUIS[0]]["password"] == password and nube.usuarios[LUIS[0]]["displayname"] == "Luis Gil"


@pytest.mark.parametrize(
    "nombre", [".oculto.pdf", "n" * 300 + ".pdf", "..", "a:b*c?.pdf", "C:\\enero\\ana.pdf", "~$a.pdf"]
)
def test_nombres_de_archivo_imposibles(nube, gestora, nombre):
    r = gestora.seguir(gestora.enviar("/nominas", archivo_0=archivo(nombre), archivo_1=archivo("bien.pdf")))
    assert "Resultado" in r.text
    assert nube.en(DE_ANA) == [DE_ENERO]


def test_dos_archivos_que_se_llaman_igual(nube, gestora):
    nube.anadir_trabajador(*LUIS)
    de_luis = archivo("nomina.pdf", pdf(nomina(LUIS)))
    gestora.seguir(gestora.enviar("/nominas", archivo_0=archivo("nomina.pdf"), archivo_1=de_luis))
    assert nube.en("Trabajadores") == [f"{r.removeprefix('Trabajadores/')}/{DE_ENERO}" for r in (DE_ANA, _de(LUIS))]


def _de(quien):
    return f"Trabajadores/{quien[1]} ({quien[0]})"


def test_si_uno_no_se_puede_subir_los_demas_se_reparten(nube, gestora):
    nube.fallar = lambda metodo, ruta: metodo == "PUT" and "malo.pdf" in ruta
    r = gestora.seguir(gestora.enviar("/nominas", archivo_0=archivo("malo.pdf"), archivo_1=archivo("bien.pdf")))
    assert "malo.pdf: no se ha podido subir" in r.text
    assert nube.en(DE_ANA) == [DE_ENERO]


@pytest.mark.parametrize("mes", ["2026-02", "02/2026", "febrero 2026", "Febrero de 2026"])
def test_el_mes_se_puede_escribir_a_mano(nube, gestora, mes):
    """No todos los navegadores lo dejan elegir. Si la nómina dice el suyo, manda el de la nómina."""
    sin_mes = pdf([linea for linea in nomina(ANA) if "Periodo" not in linea])
    gestora.seguir(gestora.enviar("/nominas", archivo_0=archivo("a.pdf", sin_mes), mes=mes))
    assert nube.en(DE_ANA) == ["2026/02 - Febrero/Nomina 2026-02.pdf"]


def test_un_mes_que_no_se_entiende_se_dice_y_no_se_sube_nada(nube, gestora):
    r = gestora.enviar("/nominas", archivo_0=archivo("a.pdf"), mes="el pasado")
    assert "No se entiende el mes «el pasado»" in r.text
    assert nube.en(DE_ANA) == [] and nube.en("Entrada") == []


def test_mientras_se_reparte_no_se_mueven_las_carpetas(nube, gestora):
    with turno():
        respuestas = []
        otro = threading.Thread(
            target=lambda: respuestas.append(gestora.enviar(f"/trabajador/{ANA[0]}", nombre="Ana R."))
        )
        otro.start()
        otro.join()
    assert "se están repartiendo" in respuestas[0].text
    assert nube.usuarios[ANA[0]]["displayname"] == "Ana Ruiz Soto"


def test_una_carpeta_renombrada_a_mano_no_se_duplica(nube, gestion, gestora):
    gestora.enviar(f"/trabajador/{ANA[0]}/password")
    gestion.nc._webdav("MOVE", DE_ANA, headers={"Destination": gestion.nc._dav("Trabajadores/Anita (48392017V)")})
    gestora.enviar(f"/trabajador/{ANA[0]}/password")
    assert [e["nombre"] for e in gestion.nc.listar("Trabajadores")] == ["Anita (48392017V)"]


def test_un_fallo_por_dentro_no_se_ensena(nube, gestora, monkeypatch):
    def fallar(_):
        raise RuntimeError("/ruta/de/dentro")

    monkeypatch.setattr("nominas.panel.nominas.repartir", fallar)
    r = gestora.seguir(gestora.enviar("/nominas", archivo_0=archivo("a.pdf")))
    assert "error inesperado" in r.text and "/ruta/de/dentro" not in r.text


def test_no_quedan_nominas_en_el_disco_del_panel(nube, gestora, tmp_path, monkeypatch):
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    gestora.seguir(gestora.enviar("/nominas", archivo_0=archivo("a.pdf")))
    assert list(tmp_path.iterdir()) == []
    assert not [f.name for f in SALIDA.iterdir() if f.suffix == ".pdf"]


def test_las_rutas_del_panel_no_se_escapan(gestora):
    for ruta in ("/trabajador/..%2f..%2fetc", "/trabajo/x", "/nominas/x", "/alta-masiva/x", f"{PANEL}/../x"):
        assert gestora.ver(ruta).status_code == 404


@pytest.mark.parametrize(
    ("escrito", "queda"),
    [("  Ana \t  María ", "Ana María"), ("A\u202ena\x00 Ruiz", "Ana Ruiz"), ("محمد الأمين", "محمد الأمين")],
)
def test_nombres_raros(nube, gestora, escrito, queda):
    gestora.enviar("/alta", documento=LUIS[0], nombre=escrito)
    assert nube.usuarios[LUIS[0]]["displayname"] == queda


@pytest.mark.parametrize("nombre", ["", "   ", "123", "n" * 65, "n" * 5000])
def test_nombres_que_no_valen(nube, gestora, nombre):
    assert "nombre" in gestora.enviar("/alta", documento=LUIS[0], nombre=nombre).text
    assert LUIS[0] not in nube.usuarios
    gestora.enviar(f"/trabajador/{ANA[0]}", nombre=nombre)
    assert nube.usuarios[ANA[0]]["displayname"] == "Ana Ruiz Soto"
