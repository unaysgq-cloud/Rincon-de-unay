module.exports = async (req, res) => {
  if (req.method !== "POST") {
    return res.status(405).json({ error: { message: "Solo POST" } });
  }
  if (!process.env.GROQ_API_KEY) {
    return res.status(500).json({ error: { message: "Falta GROQ_API_KEY en Vercel (haz Redeploy)" } });
  }
  try {
    let body = req.body;
    if (!body) {
      const chunks = [];
      for await (const chunk of req) chunks.push(chunk);
      body = JSON.parse(Buffer.concat(chunks).toString() || "{}");
    } else if (typeof body === "string") {
      body = JSON.parse(body);
    }
    const dominio = ["api", "groq", "com"].join(".");
    const ruta = ["openai", "v1", "chat", "completions"].join("/");
    const url = "https://" + dominio + "/" + ruta;

    const response = await fetch(url, {
      method: "POST",
      headers: {
        "Authorization": "Bearer " + process.env.GROQ_API_KEY.trim(),
        "Content-Type": "application/json"
      },
      body: JSON.stringify(body)
    });
    const text = await response.text();
    if (!text) {
      return res.status(502).json({ error: { message: "Groq devolvió respuesta vacía (" + response.status + ")" } });
    }
    res.status(response.status).setHeader("Content-Type", "application/json").send(text);
  } catch (e) {
    res.status(500).json({ error: { message: "Error servidor: " + e.message } });
  }
};
