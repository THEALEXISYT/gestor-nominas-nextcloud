"""Todo lo que se hace queda anotado, con quién lo hizo."""

from navegador import Navegador
from papeles import ANA

from nominas.panel.consulta import Consulta
from nominas.reparto import actividad

DOC = ANA[0]


def _hechos():
    return [(a["que"], a["autor"]) for a in actividad.ultimas()]


def test_contrasena_nombre_baja_y_hoja_quedan_con_autor(gestora):
    gestora.enviar(f"/trabajador/{DOC}/password")
    gestora.enviar(f"/trabajador/{DOC}", nombre="Ana Ruiz Sanz")
    gestora.enviar(f"/trabajador/{DOC}/estado", activo="0")
    gestora.enviar(f"/trabajador/{DOC}/estado", activo="1")
    gestora.ver(f"/trabajador/{DOC}/acceso")

    esperado = [actividad.HOJA, actividad.REACTIVADO, actividad.BAJA, actividad.NOMBRE, actividad.PASSWORD]
    assert _hechos() == [(que, "gestora") for que in esperado]
    assert "antes «Ana Ruiz Soto»" in gestora.ver("/nominas").text


def test_el_borrado_queda_anotado_sin_datos_de_la_persona(gestora):
    gestora.enviar(f"/trabajador/{DOC}/password")
    gestora.enviar(f"/trabajador/{DOC}/borrar", confirmacion=DOC)

    assert _hechos() == [(actividad.BORRADO, "gestora")]
    assert DOC not in str(actividad.ultimas())


def test_sin_nadie_en_el_panel_es_automatico(nube):
    actividad._autor.set(actividad.AUTOMATICO)
    actividad.anotar(actividad.DOCUMENTO)

    assert _hechos() == [(actividad.DOCUMENTO, "Automático")]


def test_el_registro_se_descarga_sin_formulas(gestora):
    actividad.anotar(actividad.SUBIDA, detalle="=1+1")

    respuesta = gestora.ver("/nominas/registro.csv")

    assert respuesta.mimetype == "text/csv" and "'=1+1" in respuesta.text


def test_el_registro_tiene_su_entrada_en_el_menu(gestora):
    actividad.anotar(actividad.SUBIDA, detalle="2 de 2")

    pagina = gestora.ver("/registro").text

    assert 'href="/index.php/apps/app_api/proxy/nominas/registro" class="activo"' in pagina
    assert "Archivos subidos desde el panel" in pagina and "Descargar en Excel" in pagina


def _anotacion(nombre="", documento="", que=actividad.NOMINA, fecha="2026-03-10T09:00:00", autor="gestora"):
    return dict(fecha=fecha, que=que, documento=documento, nombre=nombre, carpeta="", detalle="", autor=autor)


_VARIAS = [  # de la más reciente a la más antigua, como se leen
    _anotacion(que=actividad.SUBIDA, fecha="2026-03-12T10:00:00"),
    _anotacion("Zoe Vidal", "90000102K", autor="Automático", fecha="2026-03-11T10:00:00"),
    _anotacion("Álvaro Núñez", "90000101C", que=actividad.ALTA),
]


def _nombres(**campos):
    return [a["nombre"] for a in Consulta.de(campos).aplicar(_VARIAS)]


def test_busca_sin_tildes_ni_puntos():
    assert _nombres(texto="nunez alvaro") == ["Álvaro Núñez"]
    assert _nombres(texto="90.000.102-k") == ["Zoe Vidal"]
    assert _nombres(texto="usuario creado") == ["Álvaro Núñez"]
    assert _nombres(texto="nadie") == []


def test_filtra_por_accion_autor_y_fechas():
    assert _nombres(que=actividad.ALTA) == ["Álvaro Núñez"]
    assert _nombres(autor="Automático") == ["Zoe Vidal"]
    assert _nombres(desde="2026-03-11", hasta="2026-03-11") == ["Zoe Vidal"]
    assert len(_nombres(desde="ayer", que="inventada", orden="raro")) == 3


def test_ordena_y_deja_al_final_lo_que_no_es_de_nadie():
    assert _nombres(orden="antiguas") == ["Álvaro Núñez", "Zoe Vidal", ""]
    assert _nombres(orden="nombre") == ["Álvaro Núñez", "Zoe Vidal", ""]
    assert _nombres(orden="nombre_z") == ["Zoe Vidal", "Álvaro Núñez", ""]


def test_la_pagina_y_el_excel_respetan_los_filtros(gestora):
    actividad.anotar(actividad.SUBIDA, detalle="de hoy")
    actividad.anotar(actividad.DOCUMENTO, detalle="otra cosa")

    pagina = gestora.enviar("/registro", texto="de hoy", periodo="hoy").text
    excel = gestora.enviar("/nominas/registro.csv", que=actividad.SUBIDA).text

    assert "<strong>1</strong> anotación" in pagina and "otra cosa" not in pagina
    assert "de hoy" in excel and "otra cosa" not in excel


def test_se_reparte_en_paginas(gestora):
    for i in range(101):
        actividad.anotar(actividad.SUBIDA, detalle=f"vez {i:03}")

    segunda = gestora.enviar("/registro", pagina="2").text

    assert "Página 2 de 2" in segunda and "vez 000" in segunda and "vez 001" not in segunda


def test_quien_no_gestiona_no_ve_el_registro_ni_lo_descarga(app):
    cualquiera = Navegador(app, "cualquiera")

    assert cualquiera.ver("/registro").status_code == 403
    assert cualquiera.ver("/nominas/registro.csv").status_code == 403
    assert cualquiera.cliente.post("/registro", headers=cualquiera.cabeceras).status_code == 403
