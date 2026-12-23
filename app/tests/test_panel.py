"""El panel: quién entra, qué se comprueba y las páginas principales."""

import io
import re
import threading
import time
from urllib.parse import unquote

from navegador import NUBE, PANEL, Navegador, cabecera
from papeles import ANA, nomina, pdf

from nominas.avance import recorrer
from nominas.identidad import letra_control
from nominas.panel import tareas

ABIERTAS = {"interno.heartbeat": 200, "interno.init": 404}  # no dan ningún dato


def test_sin_pasar_por_la_nube_no_se_ve_nada(app):
    for regla in app.url_map.iter_rules():
        ruta = re.sub(r"<[^>]+>", "x", regla.rule)
        for metodo in regla.methods - {"OPTIONS", "HEAD"}:
            for cabeceras in ({}, cabecera("gestora", "otro"), {"AUTHORIZATION-APP-API": "%%%"}):
                codigo = app.test_client().open(ruta, method=metodo, headers=cabeceras).status_code
                assert codigo == ABIERTAS.get(regla.endpoint, 401), (metodo, ruta)


def test_un_trabajador_no_entra(app):
    for ruta in ("/", "/nominas", f"/trabajador/{ANA[0]}/hoja.pdf", "/hojas/todas.pdf"):
        assert Navegador(app, ANA[0]).ver(ruta).status_code == 403


def test_quien_sale_del_grupo_deja_de_entrar(app, nube, gestora, monkeypatch):
    assert gestora.ver("/").status_code == 200
    nube.usuarios["gestora"]["groups"].clear()
    ahora = time.time()
    monkeypatch.setattr(time, "time", lambda: ahora + 61)
    assert gestora.ver("/").status_code == 403


def test_todo_formulario_necesita_su_codigo(app, nube, gestora):
    gestora.ver("/")
    for regla in app.url_map.iter_rules():
        if "POST" in regla.methods and regla.endpoint not in ABIERTAS:
            ruta = re.sub(r"<[^>]+>", ANA[0], regla.rule)
            for datos in ({}, {"csrf": "inventado"}, {"csrf": "ñ"}):
                r = gestora.cliente.post(ruta, data=datos, headers=gestora.cabeceras, base_url=NUBE)
                assert r.status_code == 400, ruta
    assert ANA[0] in nube.usuarios


def test_cabeceras_de_seguridad(gestora):
    r = gestora.ver("/")
    csp = r.headers["Content-Security-Policy"]
    assert "unsafe" not in csp and "frame-ancestors 'self' https://tu-nube" in csp
    assert r.headers["Cache-Control"] == "no-store"
    for etiqueta in re.findall(r"<script[^>]*>", r.text):
        assert re.search(r'nonce="([^"]+)"', etiqueta)[1] in csp
    assert not re.search(r'\son\w+="| style="', r.text)


def test_un_nombre_con_codigo_no_se_ejecuta(nube, gestora):
    nube.usuarios[ANA[0]]["displayname"] = "\"><script>alert(1)</script>');x('"
    for ruta in ("/", f"/trabajador/{ANA[0]}", f"/trabajador/{ANA[0]}/borrar"):
        assert "<script>alert" not in gestora.ver(ruta).text


def test_alta_y_hoja(nube, gestora):
    r = gestora.seguir(gestora.enviar("/alta", documento="12345678z", nombre="Luis", apellidos="Gil  Mora"))
    assert nube.usuarios["12345678Z"]["displayname"] == "Luis Gil Mora"
    assert nube.usuarios["12345678Z"]["password"] in r.text
    assert gestora.ver("/trabajador/12345678Z/hoja.pdf").data.startswith(b"%PDF")
    assert gestora.ver("/hojas/todas.pdf").data.startswith(b"%PDF")


def test_alta_con_la_letra_mal(nube, gestora):
    assert "la letra sería «V»" in gestora.enviar("/alta", documento="48392017A", nombre="X").text
    assert "48392017A" not in nube.usuarios


def test_los_accesos_recientes_solo_los_ve_quien_los_pidio(app, nube, gestora):
    nube.usuarios["otra"] = {"displayname": "Otra", "enabled": True, "groups": ["gestion-nominas"]}
    destino = gestora.enviar(f"/trabajador/{ANA[0]}/password").location.removeprefix(PANEL)
    assert gestora.ver(destino).status_code == 200
    assert Navegador(app, "otra").ver(destino).status_code == 404


def test_baja_y_vuelta(nube, gestora):
    gestora.enviar(f"/trabajador/{ANA[0]}/estado", activo="0")
    assert not nube.usuarios[ANA[0]]["enabled"]
    gestora.enviar(f"/trabajador/{ANA[0]}/estado", activo="1")
    assert nube.usuarios[ANA[0]]["enabled"]


def test_borrar_pide_teclear_el_documento(nube, gestora):
    gestora.enviar(f"/trabajador/{ANA[0]}/borrar", confirmacion="otro")
    assert ANA[0] in nube.usuarios
    gestora.enviar(f"/trabajador/{ANA[0]}/borrar", confirmacion="48392017-v")
    assert ANA[0] not in nube.usuarios


def test_repartir_desde_el_panel(nube, gestora):
    archivo = (io.BytesIO(pdf(nomina(ANA))), "../../enero.pdf")
    r = gestora.seguir(gestora.enviar("/nominas", archivo_0=archivo, mes="2026-01"))
    assert "Resultado" in r.text and "Ana Ruiz Soto" in r.text
    assert nube.en("Trabajadores/Ana Ruiz Soto (48392017V)") == ["2026/01 - Enero/Nomina 2026-01.pdf"]


def test_lista_desde_el_panel(nube, gestora):
    lista = (io.BytesIO(b"documento;nombre\n12345678Z;Luis Gil\n1;Mal\n"), "lista.csv")
    r = gestora.seguir(gestora.enviar("/alta-masiva", lista=lista))
    assert "1 dado(s) de alta" in r.text and "12345678Z" in nube.usuarios
    hojas = re.search(r'href="([^"]+/hojas\.pdf)"', r.text)[1].removeprefix(PANEL)
    assert gestora.ver(hojas).data.startswith(b"%PDF")


def test_lista_con_toda_la_plantilla(nube, gestora):
    """Nextcloud admite 50 cambios de cuentas cada diez minutos: el alta de cada uno no puede gastar ninguno."""
    documentos = [f"{n}{letra_control(str(n))}" for n in range(50000000, 50000060)]
    filas = "".join(f"{doc};Persona {i}\n" for i, doc in enumerate(documentos))
    lista = (io.BytesIO(f"documento;nombre\n{filas}".encode()), "plantilla.csv")
    r = gestora.seguir(gestora.enviar("/alta-masiva", lista=lista))
    assert "60 dado(s) de alta" in r.text and "no se pudo crear" not in r.text
    assert all(nube.usuarios[doc]["quota"] == "0 B" for doc in documentos)
    assert len(nube.compartidos) >= len(documentos)


def test_las_carpetas_no_se_releen_por_cada_persona(nube, gestion, monkeypatch):
    """Con la plantilla entera, mirar todas las carpetas por cada alta crece con el cuadrado."""
    listados, pedir = [], nube.pedir

    def contar(sesion, metodo, url, *args, **kwargs):
        if metodo == "PROPFIND" and unquote(url).rstrip("/").endswith("/Trabajadores"):
            listados.append(url)
            otro = threading.Thread(target=gestion.nc.olvidar_carpetas)  # lo que hace cada visita al panel
            otro.start()
            otro.join()
        return pedir(sesion, metodo, url, *args, **kwargs)

    monkeypatch.setattr(nube, "pedir", contar)
    for n in range(50000000, 50000020):
        gestion.nc.carpeta_trabajador(f"{n}{letra_control(str(n))}")
    assert len(listados) == 1


def test_la_espera_dice_por_donde_va():
    vistos, tarea = [], tareas.Tarea("Dando de alta")

    def trabajo():
        for _ in recorrer("abc", "Creando usuarios"):
            vistos.append(tarea.avance)

    tarea.hacer(trabajo)
    assert vistos == [("Creando usuarios", n, 3) for n in range(3)] and tarea.error is None
