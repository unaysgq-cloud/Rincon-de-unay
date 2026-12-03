document.addEventListener("DOMContentLoaded", () => {
  // 1. Saludo automático según la hora del día
  const saludoElemento = document.getElementById("saludo-dinamico");
  if (saludoElemento) {
    const hora = new Date().getHours();
    let textoSaludo = "☕ ¡Hola y bienvenido!";
    if (hora >= 6 && hora < 13) textoSaludo = "🌅 ¡Buenos días! Qué alegría verte por aquí";
    else if (hora >= 13 && hora < 20) textoSaludo = "🌤️ ¡Buenas tardes! Ponte cómodo";
    else textoSaludo = "🕯️ ¡Buenas noches! Disfruta de este rincón cálido";
    saludoElemento.textContent = textoSaludo;
  }

  // 2. Modo Noche Acogedor (luz de chimenea) con memoria
  const botonTema = document.getElementById("boton-tema");
  const temaGuardado = localStorage.getItem("tema_web_unay");

  if (temaGuardado === "noche") {
    document.body.classList.add("modo-noche");
    if (botonTema) botonTema.textContent = "☀️ Modo Día";
  }

  if (botonTema) {
    botonTema.addEventListener("click", () => {
      document.body.classList.toggle("modo-noche");
      const esNoche = document.body.classList.contains("modo-noche");
      botonTema.textContent = esNoche ? "☀️ Modo Día" : "🕯️ Modo Noche";
      localStorage.setItem("tema_web_unay", esNoche ? "noche" : "dia");
    });
  }

  // 3. Animación suave al hacer scroll y ver tarjetas
  const tarjetas = document.querySelectorAll(".tarjeta");
  const observador = new IntersectionObserver((entradas) => {
    entradas.forEach((entrada) => {
      if (entrada.isIntersecting) {
        entrada.target.style.opacity = "1";
        entrada.target.style.transform = "translateY(0)";
      }
    });
  }, { threshold: 0.1 });

  tarjetas.forEach((tarjeta) => {
    tarjeta.style.opacity = "0";
    tarjeta.style.transform = "translateY(18px)";
    tarjeta.style.transition = "opacity 0.6s ease, transform 0.6s ease, box-shadow 0.25s ease";
    observador.observe(tarjeta);
  });

  // 4. Respuesta interactiva si añades un formulario de contacto
  const formulario = document.getElementById("form-contacto");
  if (formulario) {
    formulario.addEventListener("submit", (e) => {
      e.preventDefault();
      const aviso = document.getElementById("aviso-envio");
      if (aviso) {
        aviso.style.display = "block";
        aviso.textContent = "✨ ¡Mensaje recibido! Gracias por escribir.";
      }
      formulario.reset();
    });
  }
});
