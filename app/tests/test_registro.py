"""Todo lo que se hace queda anotado, con quién lo hizo."""

from papeles import ANA

from nominas.panel.registro_csv import a_csv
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
    assert DOC not in a_csv(actividad.ultimas())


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
    assert "Archivos subidos desde el panel" in pagina and "Descargar el registro completo" in pagina
