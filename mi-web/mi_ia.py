import datetime
import json
import math
import os
import socket
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
import requests
from groq import Groq

# 1. PEGA AQUI TU CLAVE DE GROQ (empieza por gsk_...)
API_KEY_GROQ = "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"
NOMBRE_CREADOR = "Unay"
MODELO_IA = "openai/gpt-oss-120b"
PUERTO_PEPITA = 8770

cliente = Groq(api_key=API_KEY_GROQ.strip())
CARPETA_BASE = os.path.expanduser("~")
ARCHIVO_MEMORIA = os.path.join(CARPETA_BASE, "memoria_pepita.json")

# --- MEMORIA PERMANENTE ---
def cargar_memoria():
    if os.path.exists(ARCHIVO_MEMORIA):
        try:
            with open(ARCHIVO_MEMORIA, "r", encoding="utf-8") as f:
                datos = json.load(f)
                datos.setdefault("recuerdos", [])
                datos.setdefault("ultimos_mensajes", [])
                return datos
        except Exception:
            pass
    return {"recuerdos": [], "ultimos_mensajes": []}

def guardar_memoria(datos):
    try:
        with open(ARCHIVO_MEMORIA, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

memoria = cargar_memoria()

def guardar_recuerdo(dato):
    dato_limpio = str(dato).strip()
    if dato_limpio and dato_limpio not in memoria["recuerdos"]:
        memoria["recuerdos"].append(dato_limpio)
        guardar_memoria(memoria)
    return f"Guardado en memoria permanente: {dato_limpio}"

# --- HERRAMIENTAS BASICAS EN VIVO ---
def obtener_hora_y_fecha():
    ahora = datetime.datetime.now()
    dias = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
    return f"Hoy es {dias[ahora.weekday()]}, {ahora.strftime('%d/%m/%Y')} y son las {ahora.strftime('%H:%M:%S')}."

def obtener_tiempo(ciudad="Lleida"):
    ciudad_buscar = str(ciudad).strip() or "Lleida"
    try:
        geo = requests.get(
            f"https://open-meteo.com{requests.utils.quote(ciudad_buscar)}&count=1&language=es&format=json",
            timeout=6
        ).json()
        if not geo.get("results"):
            lat, lon, nombre = 41.6176, 0.6200, "Lleida"
        else:
            lat = geo["results"][0]["latitude"]
            lon = geo["results"][0]["longitude"]
            nombre = geo["results"][0]["name"]

        clima = requests.get(
            f"https://open-meteo.com{lat}&longitude={lon}"
            "&current=temperature_2m,wind_speed_10m"
            "&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max"
            "&timezone=auto&forecast_days=2",
            timeout=6
        ).json()
        a, d = clima["current"], clima["daily"]
        return (
            f"Datos meteorológicos reales en {nombre}: Ahora mismo hace {a['temperature_2m']} grados "
            f"con viento de {a['wind_speed_10m']} km/h. "
            f"Hoy: máxima de {d['temperature_2m_max'][0]} grados, mínima de {d['temperature_2m_min'][0]} grados y "
            f"probabilidad de lluvia del {d['precipitation_probability_max'][0]}%. "
            f"Mañana: máxima de {d['temperature_2m_max'][1]} grados, mínima de {d['temperature_2m_min'][1]} grados y "
            f"probabilidad de lluvia del {d['precipitation_probability_max'][1]}%."
        )
    except Exception as e:
        return f"No pude conectar con el servicio del tiempo: {e}"

def buscar_wikipedia(tema, idioma="es"):
    try:
        res = requests.get(
            f"https://{idioma}.wikipedia.org/api/rest_v1/page/summary/{requests.utils.quote(tema)}",
            headers={"User-Agent": "PepitaIA/1.0"},
            timeout=6
        )
        return res.json().get("extract", "Sin resumen.") if res.status_code == 200 else f"No encontré {tema}."
    except Exception:
        return "Error al consultar Wikipedia."

def calcular(operacion):
    try:
        res = eval(operacion.replace("^", "**").replace("x", "*"), {"__builtins__": None}, {"sqrt": math.sqrt, "pi": math.pi, "round": round})
        return f"Resultado exacto: {res}"
    except Exception:
        return "Operación no válida."

herramientas = [
    {"type": "function", "function": {"name": "guardar_recuerdo", "description": "Guarda datos importantes sobre el usuario, gustos, nombres, edad, mascotas o planes.", "parameters": {"type": "object", "properties": {"dato": {"type": "string"}}, "required": ["dato"]}}},
    {"type": "function", "function": {"name": "obtener_hora_y_fecha", "description": "Obtiene fecha y hora actual."}},
    {"type": "function", "function": {"name": "obtener_tiempo", "description": "Consulta obligatoria para saber el clima, temperatura o lluvia de hoy y mañana en cualquier ciudad.", "parameters": {"type": "object", "properties": {"ciudad": {"type": "string"}}, "required": ["ciudad"]}}},
    {"type": "function", "function": {"name": "buscar_wikipedia", "description": "Busca información básica o cultura general en Wikipedia.", "parameters": {"type": "object", "properties": {"tema": {"type": "string"}, "idioma": {"type": "string"}}, "required": ["tema"]}}},
    {"type": "function", "function": {"name": "calcular", "description": "Resuelve operaciones matemáticas.", "parameters": {"type": "object", "properties": {"operacion": {"type": "string"}}, "required": ["operacion"]}}}
]

def responder_pepita(usuario, mensaje):
    es_creador = usuario.strip().lower() == NOMBRE_CREADOR.lower()
    trato = f"Hablas con {NOMBRE_CREADOR}, tu creador. Trátalo con mucha calidez y lealtad." if es_creador else f"Hablas con un invitado llamado {usuario}. Tu único creador es {NOMBRE_CREADOR}."
    recuerdos = "\n".join(f"- {r}" for r in memoria["recuerdos"]) or "Aún no tienes recuerdos guardados."
    sys_msg = (
        f"Te llamas Pepita. Tienes acceso en tiempo real al clima, la hora y Wikipedia gracias a tus herramientas. "
        "NUNCA digas que no puedes ver el tiempo o internet: cuando te pregunten por el tiempo, temperatura o lluvia, llama a obtener_tiempo (si no dicen ciudad, usa Lleida). "
        "Eres una IA amable, acogedora, multilingüe y cercana: explicas las cosas de forma clara, sencilla y directa, sin tecnicismos largos. "
        f"Tu único creador es {NOMBRE_CREADOR}. {trato} "
        "REGLA ESTRICTA: Escribe siempre en texto plano. NUNCA uses asteriscos (**), almohadillas (#) ni Markdown. "
        "Responde siempre en el idioma en que te hablen. "
        "MEMORIA: Siempre que te cuenten algo personal, un gusto, un nombre o pidan recordar algo, usa guardar_recuerdo. "
        f"Tus recuerdos permanentes:\n{recuerdos}"
    )
    historial_corto = memoria["ultimos_mensajes"][-10:]
    msgs = [{"role": "system", "content": sys_msg}] + historial_corto + [{"role": "user", "content": f"[{usuario}]: {mensaje}"}]

    res = cliente.chat.completions.create(model=MODELO_IA, messages=msgs, tools=herramientas, tool_choice="auto")
    msg_ia = res.choices[0].message

    if msg_ia.tool_calls:
        resultados_datos = []
        for ll in msg_ia.tool_calls:
            fn = ll.function.name
            try:
                args = json.loads(ll.function.arguments or "{}")
            except Exception:
                args = {}

            if fn == "guardar_recuerdo":
                r = guardar_recuerdo(args.get("dato", ""))
            elif fn == "obtener_hora_y_fecha":
                r = obtener_hora_y_fecha()
            elif fn == "obtener_tiempo":
                r = obtener_tiempo(args.get("ciudad", "Lleida"))
            elif fn == "buscar_wikipedia":
                r = buscar_wikipedia(args.get("tema", ""), args.get("idioma", "es"))
            elif fn == "calcular":
                r = calcular(args.get("operacion", ""))
            else:
                r = "No disponible"
            resultados_datos.append(str(r))

        datos_unidos = "\n".join(resultados_datos)
        msgs_final = [
            {"role": "system", "content": sys_msg},
            {"role": "user", "content": f"[{usuario}] preguntó: {mensaje}\n\nDatos reales obtenidos ahora mismo:\n{datos_unidos}\n\nResponde de forma natural, acogedora y sin asteriscos usando estos datos."}
        ]
        texto = cliente.chat.completions.create(model=MODELO_IA, messages=msgs_final).choices[0].message.content
    else:
        texto = msg_ia.content

    limpio = (texto or "").replace("**", "").replace("*", "").replace("#", "").strip()
    memoria["ultimos_mensajes"].extend([
        {"role": "user", "content": f"[{usuario}]: {mensaje}"},
        {"role": "assistant", "content": limpio}
    ])
    memoria["ultimos_mensajes"] = memoria["ultimos_mensajes"][-20:]
    guardar_memoria(memoria)
    return limpio
    es_creador = usuario.strip().lower() == NOMBRE_CREADOR.lower()
    trato = f"Hablas con {NOMBRE_CREADOR}, tu creador. Trátalo con mucha calidez y lealtad." if es_creador else f"Hablas con un invitado llamado {usuario}. Tu único creador es {NOMBRE_CREADOR}."
    recuerdos = "\n".join(f"- {r}" for r in memoria["recuerdos"]) or "Aún no tienes recuerdos guardados."
    sys_msg = (
        f"Te llamas Pepita. Tienes acceso en tiempo real al clima, la hora y Wikipedia gracias a tus herramientas. "
        "NUNCA digas que no puedes ver el tiempo o que no tienes acceso a internet: cuando te pregunten por el tiempo, temperatura o lluvia, llama SIEMPRE a obtener_tiempo (si no dicen ciudad, usa Lleida). "
        "Eres una IA amable, acogedora, multilingüe y cercana: explicas las cosas de forma clara, sencilla y directa, sin tecnicismos largos. "
        f"Tu único creador es {NOMBRE_CREADOR}. {trato} "
        "REGLA ESTRICTA: Escribe siempre en texto plano. NUNCA uses asteriscos (**), almohadillas (#) ni Markdown. "
        "Responde siempre en el idioma en que te hablen. "
        "MEMORIA: Siempre que te cuenten algo personal, un gusto, un nombre o pidan recordar algo, usa guardar_recuerdo. "
        f"Tus recuerdos permanentes:\n{recuerdos}"
    )
    msgs = [{"role": "system", "content": sys_msg}] + memoria["ultimos_mensajes"][-12:] + [{"role": "user", "content": f"[{usuario}]: {mensaje}"}]
    res = cliente.chat.completions.create(model=MODELO_IA, messages=msgs, tools=herramientas, tool_choice="auto")
    msg_ia = res.choices[0].message
    if msg_ia.tool_calls:
        msgs.append(msg_ia)
        for ll in msg_ia.tool_calls:
            fn, args = ll.function.name, json.loads(ll.function.arguments or "{}")
            if fn == "guardar_recuerdo": r = guardar_recuerdo(args.get("dato", ""))
            elif fn == "obtener_hora_y_fecha": r = obtener_hora_y_fecha()
            elif fn == "obtener_tiempo": r = obtener_tiempo(args.get("ciudad", "Lleida"))
            elif fn == "buscar_wikipedia": r = buscar_wikipedia(args.get("tema", ""), args.get("idioma", "es"))
            elif fn == "calcular": r = calcular(args.get("operacion", ""))
            else: r = "No disponible"
            msgs.append({"role": "tool", "tool_call_id": ll.id, "name": fn, "content": str(r)})
        texto = cliente.chat.completions.create(model=MODELO_IA, messages=msgs, tools=herramientas, tool_choice="none").choices[0].message.content
    else:
        texto = msg_ia.content
    limpio = (texto or "").replace("**", "").replace("*", "").replace("#", "").strip()
    memoria["ultimos_mensajes"].extend([{"role": "user", "content": f"[{usuario}]: {mensaje}"}, {"role": "assistant", "content": limpio}])
    memoria["ultimos_mensajes"] = memoria["ultimos_mensajes"][-24:]
    guardar_memoria(memoria)
    return limpio

HTML_APP = """<!DOCTYPE html><html lang="es"><head><meta charset="UTF-8"><title>Pepita - Tu IA Acogedora</title>
<style>
body{margin:0;font-family:'Segoe UI',sans-serif;background:#F3ECE4;color:#3D322C;display:flex;justify-content:center;align-items:center;height:100vh}
.contenedor{width:95%;max-width:920px;height:90vh;background:#FFFDF9;border-radius:20px;display:flex;overflow:hidden;box-shadow:0 12px 35px rgba(61,50,44,.12)}
.principal{flex:2;display:flex;flex-direction:column;border-right:1px solid #EAE0D5}
.lateral{flex:1;background:#FAF5EF;padding:20px;display:flex;flex-direction:column;max-width:280px}
.top{background:#D98A6C;color:#fff;padding:16px 22px;display:flex;justify-content:space-between;align-items:center;font-weight:bold;font-size:19px}
.chat{flex:1;padding:20px;overflow-y:auto;display:flex;flex-direction:column;gap:12px}
.msg{max-width:80%;padding:12px 16px;border-radius:16px;line-height:1.45;white-space:pre-wrap;font-size:15px}
.pepita{background:#EFE9E1;align-self:flex-start;border-bottom-left-radius:4px}
.user{background:#D98A6C;color:#fff;align-self:flex-end;border-bottom-right-radius:4px}
.autor{font-size:11px;font-weight:bold;margin-bottom:4px;opacity:.75}
.bar{padding:14px;background:#F7F3EE;display:flex;gap:10px}
input{flex:1;padding:12px 16px;border:1px solid #E2D8CE;border-radius:24px;font-size:15px;outline:none;background:#FFFDF9;color:#3D322C}
button{background:#D98A6C;color:#fff;border:none;padding:0 22px;border-radius:24px;font-weight:bold;cursor:pointer;font-size:15px}
button:hover{background:#C67759}
button:disabled{opacity:.6;cursor:default}
.rec-titulo{font-weight:bold;color:#7A4938;margin-bottom:10px;font-size:15px;display:flex;justify-content:space-between;align-items:center}
.rec-lista{flex:1;overflow-y:auto;font-size:13px;display:flex;flex-direction:column;gap:8px}
.rec-item{background:#FFFDF9;padding:10px;border-radius:10px;border:1px solid #E8DFD5}
.btn-borrar{background:#E5D9CE;color:#5C4B42;font-size:11px;padding:4px 10px;border-radius:12px}
</style></head><body><div class="contenedor">
<div class="principal">
  <div class="top"><span>☕ Pepita</span><span id="etiqueta" style="font-size:13px;font-weight:normal"></span></div>
  <div class="chat" id="chat"></div>
  <div class="bar"><input id="inp" placeholder="Preguntame la hora, el tiempo, idiomas o cuentame algo..." autofocus><button id="btn" type="button">Enviar</button></div>
</div>
<div class="lateral">
  <div class="rec-titulo"><span>🧠 Memoria de Pepita</span><button id="btnBorrar" type="button" class="btn-borrar">Limpiar</button></div>
  <div class="rec-lista" id="recuerdos"></div>
</div></div><script>
const nombre = prompt("¡Hola! Soy Pepita. ¿Cómo te llamas?") || "Invitado";
document.getElementById("etiqueta").textContent = "Sesión de: " + nombre;
agregar("Pepita", nombre.trim().toLowerCase()==="unay" ? "¡Bienvenido a casa, creador Unay! Ya tengo mi memoria lista. ¿De qué hablamos hoy?" : "¡Hola " + nombre + "! Soy Pepita, la IA creada por Unay. ¿En qué te ayudo?", "pepita");
cargarRecuerdos();

document.getElementById("btn").addEventListener("click", enviar);
document.getElementById("btnBorrar").addEventListener("click", borrarMemoria);
document.getElementById("inp").addEventListener("keydown", function(e){ if(e.key === "Enter") enviar(); });

function agregar(autor, txt, cls){
  const d = document.createElement("div"); d.className = "msg " + cls;
  d.innerHTML = "<div class='autor'>" + autor + "</div>" + txt;
  const c = document.getElementById("chat"); c.appendChild(d); c.scrollTop = c.scrollHeight;
}
async function cargarRecuerdos(){
  try{
    const r = await fetch("/memoria"); const j = await r.json();
    const box = document.getElementById("recuerdos");
    box.innerHTML = j.recuerdos.length ? j.recuerdos.map(x => "<div class='rec-item'>• " + x + "</div>").join("") : "<div style='opacity:.6'>Aún no me has contado nada para recordar.</div>";
  }catch(e){}
}
async function borrarMemoria(){
  if(confirm("¿Seguro que quieres borrar todos los recuerdos de Pepita?")){
    await fetch("/borrar", {method:"POST"}); cargarRecuerdos();
  }
}
async function enviar(){
  const inp = document.getElementById("inp"), btn = document.getElementById("btn"), txt = inp.value.trim();
  if(!txt) return;
  inp.value = ""; btn.disabled = true; btn.textContent = "Pensando...";
  agregar(nombre, txt, "user");
  try{
    const r = await fetch("/chat", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({usuario:nombre, mensaje:txt})});
    const j = await r.json();
    agregar("Pepita", j.respuesta, "pepita");
    cargarRecuerdos();
  }catch(e){ agregar("Pepita", "Error de conexión con Pepita.", "pepita"); }
  btn.disabled = false; btn.textContent = "Enviar"; inp.focus();
}
</script></body></html>"""

class ServidorReusable(HTTPServer):
    allow_reuse_address = True

class ServidorPepita(BaseHTTPRequestHandler):
    def log_message(self, *args): pass
    def do_GET(self):
        if self.path == "/memoria":
            self.send_response(200); self.send_header("Content-type", "application/json"); self.end_headers()
            self.wfile.write(json.dumps({"recuerdos": memoria["recuerdos"]}).encode("utf-8"))
        else:
            self.send_response(200); self.send_header("Content-type", "text/html; charset=utf-8"); self.end_headers()
            self.wfile.write(HTML_APP.encode("utf-8"))
    def do_POST(self):
        if self.path == "/borrar":
            memoria["recuerdos"] = []; memoria["ultimos_mensajes"] = []; guardar_memoria(memoria)
            self.send_response(200); self.end_headers()
            return
        datos = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        try: resp = responder_pepita(datos["usuario"], datos["mensaje"])
        except Exception as e: resp = f"Error: {e}"
        self.send_response(200); self.send_header("Content-type", "application/json"); self.end_headers()
        self.wfile.write(json.dumps({"respuesta": resp}).encode("utf-8"))

def pepita_ya_encendida(puerto):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(("127.0.0.1", puerto)) == 0

if __name__ == "__main__":
    url = f"http://127.0.0.1:{PUERTO_PEPITA}"
    if pepita_ya_encendida(PUERTO_PEPITA):
        webbrowser.open(url)
    else:
        httpd = ServidorReusable(("127.0.0.1", PUERTO_PEPITA), ServidorPepita)
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
        print(f"Pepita lista en: {url}")
        httpd.serve_forever()
