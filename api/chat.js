module.exports = async (req, res) => {
  if (req.method !== "POST") return res.status(405).json({ error: { message: "Solo POST" } });
  if (!process.env.GROQ_API_KEY) return res.status(500).json({ error: { message: "Falta GROQ_API_KEY en Vercel" } });
  try {
    let body = req.body;
    if (!body) {
      const chunks = [];
      for await (const c of req) chunks.push(c);
      body = JSON.parse(Buffer.concat(chunks).toString() || "{}");
    } else if (typeof body === "string") body = JSON.parse(body);

    const url = "https://" + ["api", "groq", "com"].join(".") + "/" + ["openai", "v1", "chat", "completions"].join("/");
    const r = await fetch(url, {
      method: "POST",
      headers: { "Authorization": "Bearer " + process.env.GROQ_API_KEY.trim(), "Content-Type": "application/json" },
      body: JSON.stringify(body)
    });
    const text = await r.text();
    res.status(r.status).setHeader("Content-Type", "application/json").send(text || "{}");
  } catch (e) {
    res.status(500).json({ error: { message: e.message } });
  }
};
