// Claro u oscuro: lo que haya elegido o, si no ha tocado nada, lo que use su equipo. Va antes de pintar la página.
(() => {
  const CLAVE = "nominas-tema";
  const raiz = document.documentElement;

  const guardado = () => {
    try { return localStorage.getItem(CLAVE); } catch { return null; }
  };
  const guardar = (tema) => {
    try { localStorage.setItem(CLAVE, tema); } catch { /* sin permiso para guardar: vale hasta cerrar */ }
  };

  raiz.dataset.tema = guardado() ?? (matchMedia("(prefers-color-scheme: dark)").matches ? "oscuro" : "claro");

  document.addEventListener("DOMContentLoaded", () => {
    const boton = document.getElementById("tema");
    const rotular = () => { boton.textContent = raiz.dataset.tema === "oscuro" ? "☀ Modo claro" : "☾ Modo oscuro"; };
    boton.addEventListener("click", () => {
      raiz.dataset.tema = raiz.dataset.tema === "oscuro" ? "claro" : "oscuro";
      guardar(raiz.dataset.tema);
      rotular();
    });
    rotular();
  });
})();
