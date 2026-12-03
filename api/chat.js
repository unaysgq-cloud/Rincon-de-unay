module.exports = async (req, res) => {
  if (req.method !== "POST") {
    return res.status(405).json({ error: { message: "Solo POST" } });
  }
  try {
    const body = typeof req.body === "string" ? JSON.parse(req.body) : req.body;
    const response = await fetch("https://groq.com", {
      method: "POST",
      headers: {
        "Authorization": "Bearer " + process.env.GROQ_API_KEY,
        "Content-Type": "application/json"
      },
      body: JSON.stringify(body)
    });
    const text = await response.text();
    res.status(response.status).setHeader("Content-Type", "application/json").send(text || "{}");
  } catch (e) {
    res.status(500).json({ error: { message: e.message } });
  }
};
