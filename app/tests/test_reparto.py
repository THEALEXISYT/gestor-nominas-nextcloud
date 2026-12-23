"""El reparto de principio a fin: qué se suelta en la carpeta y dónde acaba."""

import pytest
from papeles import ANA, LUIS, contrato, nomina, pdf

from nominas.nube import ErrorNextcloud
from nominas.reparto import cambios
from nominas.reparto.repartir import repartir, repasar

GESTION = "Gestion de nominas"
SUBIR = f"{GESTION}/Subir nominas aqui"
REVISAR = f"{GESTION}/Revisar a mano"
DE_ANA = "Trabajadores/Ana Ruiz Soto (48392017V)"
DE_LUIS = "Trabajadores/Luis Gil Mora (12345678Z)"
PASAPORTE = ("AB1234567", "JOHN SMITH")


def test_un_pdf_con_varias_personas(nube, gestion):
    nube.poner(f"{SUBIR}/enero.pdf", pdf(nomina(ANA), nomina(LUIS)))
    repartir(gestion)
    assert nube.en(DE_ANA) == ["2026/01 - Enero/Nomina 2026-01.pdf"]
    assert nube.en(DE_LUIS) == ["2026/01 - Enero/Nomina 2026-01.pdf"]
    assert [r for r in nube.en(SUBIR) if r.endswith(".pdf")] == []


def test_el_trabajador_solo_puede_leer_su_carpeta(nube, gestion):
    nube.poner(f"{SUBIR}/enero.pdf", pdf(nomina(ANA), nomina(LUIS)))
    repartir(gestion)
    suyos = [c for c in nube.compartidos.values() if c["share_with"] == ANA[0]]
    assert [(c["path"], int(c["permissions"])) for c in suyos] == [(f"/{DE_ANA}", 1)]


def test_lo_repetido_no_se_duplica(nube, gestion):
    for vuelta in range(2):
        nube.poner(f"{SUBIR}/enero {vuelta}.pdf", pdf(nomina(ANA)))
        repartir(gestion)
    assert len(nube.en(DE_ANA)) == 1


def test_se_asigna_por_documento_y_nunca_por_nombre(nube, gestion):
    tocaya = ("12345678Z", ANA[1])
    nube.poner(f"{SUBIR}/a.pdf", pdf(nomina(ANA), nomina(tocaya, neto="999,00")))
    repartir(gestion)
    assert len(nube.en(DE_ANA)) == len(nube.en("Trabajadores/Ana Ruiz Soto (12345678Z)")) == 1


def test_un_contrato_va_a_la_raiz_de_su_carpeta(nube, gestion):
    nube.anadir_trabajador(ANA[0], "Ana Ruiz Soto")
    nube.poner(f"{SUBIR}/contrato.pdf", pdf(contrato(ANA)))
    repartir(gestion)
    assert [r for r in nube.en(DE_ANA) if "/" not in r]


def test_un_pasaporte_espera_a_que_le_den_de_alta(nube, gestion):
    nube.poner(f"{SUBIR}/enero.pdf", pdf(nomina(PASAPORTE)))
    repartir(gestion)
    assert PASAPORTE[0] not in nube.usuarios
    assert any(r.endswith(".pdf") for r in nube.en(REVISAR))
    nube.anadir_trabajador(PASAPORTE[0], "John Smith")
    repartir(gestion)
    assert nube.en("Trabajadores/John Smith (AB1234567)") == ["2026/01 - Enero/Nomina 2026-01.pdf"]
    assert not any(r.endswith(".pdf") for r in nube.en(REVISAR))


def test_el_repaso_solo_reintenta_lo_que_puede_salir_bien(nube, gestion):
    nube.poner(f"{SUBIR}/contrato.pdf", pdf(contrato(ANA)))
    nube.poner(f"{SUBIR}/enero.pdf", pdf(nomina(LUIS)))
    nube.fallar = lambda metodo, ruta: metodo == "POST" and ruta.endswith("cloud/users")
    repartir(gestion)
    nube.fallar = lambda metodo, ruta: False
    repasar(gestion)
    assert repartir(gestion).altas  # la nómina de Luis, que no se pudo dar de alta en su momento
    assert len(nube.en(DE_LUIS)) == 1
    repasar(gestion)
    assert repartir(gestion) is None  # el contrato de Ana espera a que alguien la dé de alta
    assert ANA[0] not in nube.usuarios


def test_una_lista_soltada_en_la_carpeta_da_de_alta(nube, gestion):
    nube.poner(f"{SUBIR}/lista.csv", "documento;nombre;apellidos\n48392017V;Ana;Ruiz Soto\n48392017A;Mal;Letra\n")
    repartir(gestion)
    assert nube.usuarios[ANA[0]]["displayname"] == "Ana Ruiz Soto"
    assert "48392017A" not in nube.usuarios


def test_borrar_a_un_trabajador(nube, gestion):
    nube.poner(f"{SUBIR}/enero.pdf", pdf(nomina(ANA), nomina(LUIS)))
    repartir(gestion)
    gestion.nc.mover(DE_ANA, "Trabajadores/Anita (48392017V)")  # renombrada a mano por quien gestiona
    cambios.borrar_trabajador(gestion, gestion.nc.trabajadores()[ANA[0]])
    assert ANA[0] not in nube.usuarios
    assert not any(ANA[0] in r for r in nube.en("Trabajadores"))
    assert not any(ANA[0] in r for r in nube.en(f"{GESTION}/Accesos de trabajadores"))
    assert len(nube.en(DE_LUIS)) == 1


@pytest.mark.parametrize("grupo", ["admin", "gestion-nominas"])
def test_a_quien_gestiona_no_se_le_borra(nube, gestion, grupo):
    nube.anadir_trabajador(ANA[0], "Ana Ruiz Soto")
    nube.usuarios[ANA[0]]["groups"].append(grupo)
    with pytest.raises(ErrorNextcloud):
        cambios.borrar_trabajador(gestion, gestion.nc.trabajadores()[ANA[0]])
    assert nube.usuarios[ANA[0]]["enabled"]


def test_corregir_el_documento(nube, gestion):
    nube.poner(f"{SUBIR}/enero.pdf", pdf(nomina(ANA)))
    repartir(gestion)
    nuevo = "X1234567L"
    cambios.corregir_documento(gestion, gestion.nc.trabajadores()[ANA[0]], nuevo, "otra", recordar=True)
    assert ANA[0] not in nube.usuarios
    assert len(nube.en(f"Trabajadores/Ana Ruiz Soto ({nuevo})")) == 1
    nube.poner(f"{SUBIR}/febrero.pdf", pdf(nomina(ANA, "01 FEB 2026 a 28 FEB 2026")))  # aún con el número viejo
    repartir(gestion)
    assert len(nube.en(f"Trabajadores/Ana Ruiz Soto ({nuevo})")) == 2
