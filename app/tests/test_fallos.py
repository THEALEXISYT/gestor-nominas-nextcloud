"""Que un archivo raro, un corte de luz o una nube que falla no pierdan, repitan ni paren nada."""

import contextlib
from datetime import UTC, datetime, timedelta

import pytest
from papeles import ANA, LUIS, contrato, nomina, pdf, protegido

from nominas.almacen import guardar_json, leer_json
from nominas.config import SALIDA
from nominas.nube import ErrorNextcloud
from nominas.reparto import altas
from nominas.reparto import repartir as repartir_
from nominas.reparto.__main__ import Vigilante
from nominas.reparto.repartir import repartir, repasar

GESTION = "Gestion de nominas"
SUBIR = f"{GESTION}/Subir nominas aqui"
REVISAR = f"{GESTION}/Revisar a mano"
DE_ANA = "Trabajadores/Ana Ruiz Soto (48392017V)"
DE_LUIS = "Trabajadores/Luis Gil Mora (12345678Z)"
DE_ENERO = "2026/01 - Enero/Nomina 2026-01.pdf"


def nada_falla(metodo, ruta):
    return False


@pytest.mark.parametrize("malo", [b"%PDF-1.4 esto no es un pdf", b"", protegido(nomina(LUIS))])
def test_un_pdf_ilegible_no_para_a_los_demas(nube, gestion, malo):
    nube.poner(f"{SUBIR}/roto.pdf", malo)
    nube.poner(f"{SUBIR}/z.pdf", pdf(nomina(ANA)))
    repartir(gestion)
    assert nube.en(DE_ANA) == [DE_ENERO]
    assert "Con error/roto.pdf" in nube.en(REVISAR)


@pytest.mark.parametrize("nombre", ["lista.csv", "lista.xlsx", "fotos.zip"])
def test_lo_que_no_se_puede_leer_no_para_a_los_demas(nube, gestion, nombre):
    nube.poner(f"{SUBIR}/{nombre}", "documento;nombre\n" + "x" * 200_000)
    nube.poner(f"{SUBIR}/z.pdf", pdf(nomina(ANA)))
    informe = repartir(gestion)
    assert nube.en(DE_ANA) == [DE_ENERO]
    assert f"Otros formatos/{nombre}" in nube.en(REVISAR)
    assert nombre in informe.apartados[0]


def test_lo_que_falla_se_aparta_a_la_tercera_y_lo_demas_se_reparte(nube, gestion):
    nube.poner(f"{SUBIR}/a.pdf", pdf(nomina(LUIS)))
    nube.poner(f"{SUBIR}/b.pdf", pdf(nomina(ANA)))
    nube.fallar = lambda metodo, ruta: metodo == "PUT" and DE_LUIS in ruta
    for vuelta in range(3):
        assert "Con error/a.pdf" not in nube.en(REVISAR), vuelta
        repartir(gestion)
    assert nube.en(DE_ANA) == [DE_ENERO]
    assert "Con error/a.pdf" in nube.en(REVISAR)
    assert repartir(gestion) is None


def test_un_fallo_inesperado_no_ensena_el_error_por_dentro(nube, gestion, monkeypatch):
    def fallar(*_):
        raise RuntimeError("algo de dentro")

    monkeypatch.setattr("nominas.reparto.repartir.clasificar", fallar)
    nube.poner(f"{SUBIR}/a.pdf", pdf(nomina(ANA)))
    for _ in range(3):
        repartir(gestion)
    assert "algo de dentro" not in nube.leer(f"{REVISAR}/Con error/Motivo.txt")


def test_con_la_nube_caida_nada_cuenta_como_fallo(nube, gestion):
    nube.poner(f"{SUBIR}/a.pdf", pdf(nomina(ANA)))

    def se_cae_a_medias(metodo, ruta):
        nube.caida = metodo == "PUT" and DE_ANA in ruta
        return nube.caida

    nube.fallar = se_cae_a_medias
    for _ in range(5):
        with pytest.raises(ErrorNextcloud):
            repartir(gestion)
        nube.caida = False
    nube.fallar = nada_falla
    repartir(gestion)
    assert nube.en(DE_ANA) == [DE_ENERO]
    assert not any("Con error" in r for r in nube.en(REVISAR))


def test_un_archivo_que_tumba_el_programa_se_aparta(nube, gestion, monkeypatch):
    """Como si lo matara el sistema por falta de memoria: no da tiempo a apuntar nada al salir."""
    nube.poner(f"{SUBIR}/a.pdf", pdf(nomina(ANA)))
    nube.poner(f"{SUBIR}/b.pdf", pdf(nomina(LUIS)))
    fallos, clasificar = SALIDA / ".fallos.json", repartir_.clasificar

    def tumbar(archivo, trabajadores):
        if archivo.nombre == "a.pdf":
            muerto.append(fallos.read_bytes())
            raise KeyboardInterrupt
        return clasificar(archivo, trabajadores)

    monkeypatch.setattr(repartir_, "clasificar", tumbar)
    muerto = []
    for _ in range(3):
        with pytest.raises(KeyboardInterrupt):
            repartir(gestion)
        fallos.write_bytes(muerto[-1])
    repartir(gestion)
    assert "Con error/a.pdf" in nube.en(REVISAR)
    assert nube.en(DE_LUIS) == [DE_ENERO]


@pytest.mark.parametrize("corte", range(1, 40, 3))
def test_un_corte_de_luz_en_cualquier_momento(nube, gestion, corte):
    """Se corta en la petición número «corte»; al volver, ni falta ni se repite nada."""
    gestion.nc.crear_usuario(ANA[0], "x", "Ana Ruiz Soto")
    nube.poner(f"{SUBIR}/a.pdf", pdf(nomina(ANA), nomina(("AB1234567", "JOHN SMITH"))))
    nube.poner(f"{SUBIR}/contrato.pdf", pdf(contrato(ANA)))
    ultima = nube.peticiones + corte

    def cortar(*_):
        if nube.peticiones >= ultima:
            raise KeyboardInterrupt
        return False

    nube.fallar = cortar
    with contextlib.suppress(KeyboardInterrupt):
        repartir(gestion)
    nube.fallar = nada_falla
    while repartir(gestion):
        pass
    assert nube.en(DE_ANA) == [DE_ENERO, "contrato.pdf"]
    assert [r for r in nube.en(REVISAR) if r.endswith(".pdf")] == ["John Smith (AB1234567)/Nomina 2026-01.pdf"]


def test_lo_que_se_aparta_no_da_vueltas(nube, gestion):
    """Lo de «Revisar a mano» solo vuelve al reparto si esta vez va a salir bien."""
    pasaporte = {"documento": "AB1234567", "nombre": "John Smith"}
    for doc, nombre in ((ANA[0], ANA[1]), (LUIS[0], LUIS[1]), pasaporte.values()):
        nube.anadir_trabajador(doc, nombre)
    jefe = ["CARTA", f"D. Luis Gil, con DNI {LUIS[0]}, gerente, comunica que el lunes se cierra."]
    dos = [*nomina(ANA), "Otro perceptor: JOHN SMITH AB1234567"]
    sin_mes = [linea for linea in nomina(ANA) if "Periodo" not in linea]
    firma = [*nomina(("sin documento", "OMAR DIALLO")), "Firma y sello:", f"Luis Gil {LUIS[0]}"]
    for nombre, paginas in {"jefe": [jefe], "dos": [dos], "sin mes": [sin_mes, []], "firma": [firma]}.items():
        nube.poner(f"{SUBIR}/{nombre}.pdf", pdf(*paginas))
    repartir(gestion)
    apartado = nube.en(REVISAR)
    assert sum(r.endswith(".pdf") for r in apartado) == 5
    assert repartir(gestion) is None
    repasar(gestion)
    assert repartir(gestion) is None
    assert nube.en(REVISAR) == apartado
    assert nube.en("Trabajadores") == []


def test_el_mismo_archivo_no_se_repite_aunque_se_pierda_el_registro(nube, gestion):
    de_enero, su_contrato = pdf(nomina(ANA)), pdf(contrato(ANA))
    for vuelta in range(2):
        nube.poner(f"{SUBIR}/{vuelta}.pdf", de_enero)
        nube.poner(f"{SUBIR}/contrato.pdf", su_contrato)
        repartir(gestion)
        for archivo in SALIDA.iterdir():
            archivo.unlink()
    assert nube.en(DE_ANA) == [DE_ENERO, "contrato.pdf"]


def test_dos_documentos_distintos_que_se_llaman_igual(nube, gestion):
    gestion.nc.crear_usuario(ANA[0], "x", "Ana Ruiz Soto")
    for clausula in ("uno", "dos"):
        nube.poner(f"{SUBIR}/contrato.pdf", pdf([*contrato(ANA), clausula]))
        repartir(gestion)
    assert nube.en(DE_ANA) == ["contrato (2).pdf", "contrato.pdf"]


def test_nadie_se_queda_sin_saber_su_contrasena(nube, gestion):
    """Se da de alta y falla lo de después: la hoja ya está."""
    nube.fallar = lambda metodo, ruta: metodo == "POST" and ruta.endswith("/shares")
    altas.dar_de_alta(gestion, ANA[0], "Ana Ruiz Soto")
    assert len([r for r in nube.en(f"{GESTION}/Accesos de trabajadores") if ANA[0] in r]) == 2
    nube.fallar = lambda metodo, ruta: metodo == "POST" and ruta.endswith("cloud/users")
    with pytest.raises(ErrorNextcloud):
        altas.dar_de_alta(gestion, LUIS[0], "Luis Gil Mora")
    assert not any(LUIS[0] in r for r in nube.en(f"{GESTION}/Accesos de trabajadores"))
    nube.fallar = nada_falla
    repasar(gestion)
    assert [c["path"] for c in nube.compartidos.values() if c["share_with"] == ANA[0]] == [f"/{DE_ANA}"]


def test_los_restos_del_ordenador_se_borran_y_lo_oculto_se_reparte(nube, gestion):
    for resto in (".DS_Store", "._enero.pdf", "~$contrato.docx", "Thumbs.db", "enero/desktop.ini"):
        nube.poner(f"{SUBIR}/{resto}", b"resto")
    nube.poner(f"{SUBIR}/enero/.enero.pdf", pdf(nomina(ANA)))
    repartir(gestion)
    assert nube.en(DE_ANA) == [DE_ENERO]
    assert nube.en(SUBIR) == ["Readme.md"]
    assert not any(r.endswith(("pdf", "docx")) for r in nube.en(REVISAR))


def test_lo_recien_subido_espera_y_una_fecha_del_futuro_no_lo_bloquea(nube, gestion):
    nube.poner(f"{SUBIR}/a.pdf", pdf(nomina(ANA)))
    nube.fechas[f"{SUBIR}/a.pdf"] = datetime.now(UTC)
    assert repartir(gestion) is None
    nube.fechas[f"{SUBIR}/a.pdf"] = datetime.now(UTC) + timedelta(days=900)
    assert repartir(gestion)


def test_sin_novedades_solo_se_hace_una_peticion(nube, gestion):
    vigilante = Vigilante(gestion)
    for _ in range(3):
        vigilante.vuelta()
    antes = nube.peticiones
    vigilante.vuelta()
    assert nube.peticiones - antes == 1
    nube.poner(f"{SUBIR}/una carpeta/a.pdf", pdf(nomina(ANA)))
    vigilante.vuelta()
    assert nube.en(DE_ANA) == [DE_ENERO]


def test_si_borran_las_carpetas_vuelven_a_ponerse(nube, gestion):
    vigilante = Vigilante(gestion)
    vigilante.vuelta()
    gestion.nc.borrar(GESTION)
    vigilante.vuelta()
    vigilante.vuelta()
    assert "Subir nominas aqui/Readme.md" in nube.en(GESTION)


@pytest.mark.parametrize("contenido", ["{a medio escri", "[1, 2]", ""])
def test_un_registro_danado_se_aparta(contenido):
    ruta = SALIDA / ".prueba.json"
    ruta.write_text(contenido)
    assert leer_json(ruta) == {}
    assert (SALIDA / ".prueba.json.danado").read_text() == contenido
    guardar_json(ruta, {"a": 1})
    assert leer_json(ruta) == {"a": 1}
