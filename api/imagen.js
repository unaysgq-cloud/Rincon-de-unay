module.exports = async (req, res) => {
  if (req.method !== "POST") return res.status(405).json({ error: { message: "Solo POST" } });
  const id = process.env.CF_ACCOUNT_ID;
  const token = process.env.CF_API_TOKEN;
  if (!id || !token) return res.status(500).json({ error: { message: "Faltan CF_ACCOUNT_ID o CF_API_TOKEN en Vercel" } });

  try {
    let body = req.body;
    if (!body) {
      const chunks = [];
      for await (const c of req) chunks.push(c);
      body = JSON.parse(Buffer.concat(chunks).toString() || "{}");
    } else if (typeof body === "string") body = JSON.parse(body);

    const dominio = ["api", "cloudflare", "com"].join(".");
    const ruta = ["client", "v4", "accounts", id.trim(), "ai", "run", "@cf", "black-forest-labs", "flux-1-schnell"].join("/");
    const url = "https://" + dominio + "/" + ruta;

    const r = await fetch(url, {
      method: "POST",
      headers: {
        "Authorization": "Bearer " + token.trim(),
        "Content-Type": "application/json"
      },
      body: JSON.stringify({ prompt: body.prompt })
    });

    const data = await r.json();
    if (!data.success || !data.result || !data.result.image) {
      const detalle = (data.errors && data.errors[0] && data.errors[0].message) || "Error en Cloudflare AI";
      return res.status(502).json({ error: { message: detalle } });
    }
    res.status(200).json({ image: "data:image/jpeg;base64," + data.result.image });
  } catch (e) {
    res.status(500).json({ error: { message: e.message } });
  }
};
