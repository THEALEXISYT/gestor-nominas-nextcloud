"""La puerta del panel: solo Nextcloud entra, y el registro no toca nada que no sea suyo."""

import base64
import stat

import pytest
from navegador import NUBE, SECRETO, cabecera

from nominas.panel import appapi


@pytest.mark.parametrize(
    "valor",
    [
        None,
        "",
        "no es base64",
        "ñ",
        base64.b64encode(b"\xff\xfe").decode(),
        base64.b64encode(SECRETO.encode()).decode(),  # sin usuario
        base64.b64encode(f":{SECRETO}".encode()).decode(),
        base64.b64encode(b"gestora:otro").decode(),
        base64.b64encode(f"gestora:{SECRETO}x".encode()).decode(),
    ],
)
def test_sin_el_secreto_no_hay_usuario(valor):
    assert appapi.usuario(valor, SECRETO) is None


def test_con_el_secreto_si():
    assert appapi.usuario(cabecera("gestora")["AUTHORIZATION-APP-API"], SECRETO) == "gestora"


def test_el_secreto_se_crea_una_vez_y_solo_lo_lee_su_dueno(tmp_path, monkeypatch):
    monkeypatch.setattr(appapi, "SALIDA", tmp_path)
    monkeypatch.setattr(appapi, "_SECRETO", tmp_path / "secreto")
    primero, nuevo = appapi.leer_secreto()
    assert nuevo and len(primero) == 64
    assert stat.S_IMODE((tmp_path / "secreto").stat().st_mode) == 0o600
    assert appapi.leer_secreto() == (primero, False)


def test_lo_que_pregunta_nextcloud(app):
    cliente = app.test_client()
    assert cliente.get("/heartbeat", base_url=NUBE).json == {"status": "ok"}
    assert cliente.put("/enabled", base_url=NUBE).status_code == 401
    assert cliente.put("/enabled", base_url=NUBE, headers=cabecera("")).status_code == 401


def _registrar(monkeypatch, daemons, apps, es_nuevo, fallo=""):
    pedidas = []

    def occ(_occ, *orden):
        pedidas.append(orden[0])
        salidas = {"app_api:daemon:list": daemons, "app_api:app:list": apps}
        return int(orden[0] == fallo), salidas.get(orden[0], "hecho\n")

    monkeypatch.setattr(appapi, "ejecutar", occ)
    hecho = appapi._registrar("occ", SECRETO, es_nuevo, "10.0.0.1", 5050, "https://tu-nube")
    return hecho, [o.removeprefix("app_api:") for o in pedidas]


def test_la_primera_vez_se_registra_todo(monkeypatch):
    assert _registrar(monkeypatch, "", "", True) == (
        True,
        ["daemon:list", "daemon:register", "app:list", "app:register"],
    )


def test_si_ya_estaba_solo_se_activa(monkeypatch):
    resultado = _registrar(monkeypatch, "| nominas |", "nominas (Nóminas): 1.0.0", False)
    assert resultado == (True, ["daemon:list", "app:list", "app:enable"])


def test_con_un_secreto_nuevo_se_vuelve_a_registrar(monkeypatch):
    _, pedidas = _registrar(monkeypatch, "| nominas |", "nominas (Nóminas): 1.0.0", True)
    assert pedidas == ["daemon:list", "app:list", "app:unregister", "app:register"]


def test_otra_app_parecida_no_cuenta(monkeypatch):
    _, pedidas = _registrar(monkeypatch, "| nominas |", "nominas_vieja (Otra): 1.0.0", False)
    assert "app:unregister" not in pedidas and pedidas[-1] == "app:register"


def test_si_nextcloud_no_responde_se_reintenta_luego(monkeypatch):
    hecho, pedidas = _registrar(monkeypatch, "error", "", False, fallo="app_api:daemon:list")
    assert not hecho and pedidas == ["daemon:list"]
