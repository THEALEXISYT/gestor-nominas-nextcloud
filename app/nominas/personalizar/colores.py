"""La paleta, para los PDF y para el panel (modo claro y oscuro)."""

# Los de la marca
ACENTO = "#2563eb"
ACENTO_OSCURO = "#1d4ed8"  # para texto sobre blanco: se lee mejor
ACENTO_SUAVE = "#93b4fd"  # sobre fondo oscuro
ACENTO_CLARO = "#eef4ff"  # fondo de las cajas
OSCURO = "#1d1e20"  # cabeceras y texto

# Los que dicen cómo ha ido algo
BIEN = "#1a7f37"
MAL = "#b42318"

# Solo en los PDF
GRIS_PDF = "#555555"  # texto secundario
FILA_PDF = "#f2f2f2"  # una línea sí y otra no del informe

# El panel. Cada nombre es la variable «--nombre» de su CSS
PANEL_CLARO = {
    "acento": ACENTO,
    "oscuro": OSCURO,
    "suave": ACENTO_SUAVE,
    "peligro": MAL,
    "realce": ACENTO_OSCURO,
    "claro": ACENTO_CLARO,
    "encima": "#d6e4ff",
    "texto": OSCURO,
    "gris": "#666",
    "fondo": "#f6f5f3",
    "caja": "#fff",
    "borde": "#c9d1db",
    "linea": "#eef0f3",
    "codigo": "#f6f8fa",
    "ok": BIEN,
    "mal": MAL,
    "aviso": "#9a6700",
    "fondo-ok": "#dafbe1",
    "fondo-mal": "#ffebe9",
    "fondo-aviso": "#fff8c5",
}

# Lo que cambia en modo oscuro; lo demás es igual que en el claro
PANEL_OSCURO = {
    "realce": "#8ab4ff",
    "claro": "#1b2231",
    "encima": "#26334d",
    "texto": "#e4e4e6",
    "gris": "#a6a6ab",
    "fondo": "#121315",
    "caja": "#1c1d20",
    "borde": "#44464d",
    "linea": "#2e3035",
    "codigo": "#16171a",
    "ok": "#72d98c",
    "mal": "#ff8f85",
    "aviso": "#eac54f",
    "fondo-ok": "#13281a",
    "fondo-mal": "#341a19",
    "fondo-aviso": "#2f280f",
}
