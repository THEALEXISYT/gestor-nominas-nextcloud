"""Los tipos de letra.

En los PDF se usa la primera ruta que exista (archivos .ttf); si no hay ninguna, Helvetica. Para usar otra, copia el
.ttf en esta carpeta y pon delante: str(Path(__file__).parent / "mi-letra.ttf") (con «from pathlib import Path»)."""

PDF_NORMAL = (
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
)
PDF_NEGRITA = (
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
)
PDF_CLAVES = "Courier-Bold"  # usuario y contraseña en la hoja: que no se confundan letras y cifras

PANEL = 'Roboto, system-ui, -apple-system, "Segoe UI", sans-serif'
