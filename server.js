require("dotenv").config();
const express = require("express");
const cors = require("cors");
const axios = require("axios");
const { google } = require('googleapis');
const fs = require('fs');

const app = express();
app.use(express.json());
app.use(cors());
app.use(express.static("public"));

const GROQ_API_KEY = process.env.GROQ_API_KEY;
const GROQ_URL = "https://api.groq.com/openai/v1/chat/completions";
const TOKEN_PATH = './tokens.json';

// ─── STABLE TOOLS ───────────────────────────────

async function tool_get_weather({ city }) {
  const cleanCity = (city || "Little Elm").split(',')[0].trim();
  try {
    const res = await axios.get("https://api.openweathermap.org/data/2.5/weather", {
      params: { q: cleanCity, appid: process.env.WEATHER_API_KEY, units: "metric" },
    });
    return { temp: Math.round(res.data.main.temp) + "°C", desc: res.data.weather[0].description, city: res.data.name };
  } catch (err) { return { error: "Weather not found" }; }
}

async function tool_get_news({ topics = "general" }) {
  try {
    const res = await axios.get("https://newsapi.org/v2/everything", {
      params: { q: topics || "general", pageSize: 3, apiKey: process.env.NEWS_API_KEY, language: "en" },
      headers: { 'User-Agent': 'DailyAssistant/1.0' }
    });
    // PROTECTION: Ensure articles exist
    if (res.data && res.data.articles && res.data.articles.length > 0) {
      return res.data.articles.map(a => ({ title: a.title, source: a.source.name }));
    }
    return { error: "No news found for this topic." };
  } catch (err) { return { error: "News service temporarily unavailable." }; }
}

async function tool_get_today_events() {
  if (!fs.existsSync(TOKEN_PATH)) return { error: "Connect Calendar first" };
  const oauth2Client = new google.auth.OAuth2(process.env.GOOGLE_CLIENT_ID, process.env.GOOGLE_CLIENT_SECRET, process.env.GOOGLE_REDIRECT_URI);
  oauth2Client.setCredentials(JSON.parse(fs.readFileSync(TOKEN_PATH)));
  const calendar = google.calendar({ version: 'v3', auth: oauth2Client });
  try {
    const res = await calendar.events.list({ calendarId: 'primary', timeMin: new Date(new Date().setHours(0,0,0,0)).toISOString(), timeMax: new Date(new Date().setHours(23,59,59,999)).toISOString(), singleEvents: true, orderBy: 'startTime' });
    return res.data.items.map(e => ({ title: e.summary || "Untitled", time: e.start.dateTime || "All Day" }));
  } catch (err) { return { error: "Calendar fetch failed" }; }
}

async function executeTool(name, input) {
  console.log(`--- RUNNING: ${name} ---`);
  switch (name) {
    case "get_weather": return await tool_get_weather(input);
    case "get_news": return await tool_get_news(input);
    case "get_today_events": return await tool_get_today_events();
    default: return { error: "Unknown tool" };
  }
}

// ─── TOOL DEFINITIONS ───────────────────────────

const tools = [
  { type: "function", function: { name: "get_weather", description: "Get current weather", parameters: { type: "object", properties: { city: { type: "string" } }, required: ["city"] } } },
  { type: "function", function: { name: "get_news", description: "Get top news headlines", parameters: { type: "object", properties: { topics: { type: "string" } } } } },
  { type: "function", function: { name: "get_today_events", description: "Check today's schedule", parameters: { type: "object", properties: {} } } }
];

// ─── CHAT API ───────────────────────────────────

app.post("/api/chat", async (req, res) => {
  const { message, history = [] } = req.body;
  const systemPrompt = `You are a strict AI Agent for RajiSivani. 
  RULES:
  1. ALWAYS use tools for weather, news, or calendar. 
  2. DO NOT output code tags like <function> or raw JSON text. 
  3. After you get tool results, provide a final friendly summary.`;

  let messages = [{ role: "system", content: systemPrompt }, ...history, { role: "user", content: message }];
  const toolCallLog = [];

  try {
    let response = await axios.post(GROQ_URL, { model: "llama-3.3-70b-versatile", messages, tools, tool_choice: "auto" }, { headers: { "Authorization": `Bearer ${GROQ_API_KEY}` } });
    let responseMessage = response.data.choices[0].message;

    // TOOL HANDLING LOOP
    while (responseMessage.tool_calls) {
      messages.push(responseMessage);
      for (const toolCall of responseMessage.tool_calls) {
        try {
          const args = JSON.parse(toolCall.function.arguments);
          const result = await executeTool(toolCall.function.name, args);
          toolCallLog.push({ tool: toolCall.function.name });
          messages.push({ tool_call_id: toolCall.id, role: "tool", name: toolCall.function.name, content: JSON.stringify(result) });
        } catch (e) {
          messages.push({ tool_call_id: toolCall.id, role: "tool", name: toolCall.function.name, content: JSON.stringify({error: "Invalid arguments"}) });
        }
      }
      response = await axios.post(GROQ_URL, { model: "llama-3.3-70b-versatile", messages }, { headers: { "Authorization": `Bearer ${GROQ_API_KEY}` } });
      responseMessage = response.data.choices[0].message;
    }

    // FINAL CLEANUP: Remove any tool name leaks or tags from the final text
    let reply = responseMessage.content || "I have processed your request.";
    reply = reply.replace(/<function>.*?<\/function>/gs, "").replace(/get_weather|get_news|get_today_events/g, "").trim();

    res.json({ reply: reply, tools_called: toolCallLog.map(t => t.tool) });
  } catch (err) {
    console.error("CRITICAL ERROR:", err.message);
    res.status(500).json({ error: "Processing...Please wait..." });
  }
});

// OAuth Routes
app.get('/auth/google', (req, res) => {
  const oauth2Client = new google.auth.OAuth2(process.env.GOOGLE_CLIENT_ID, process.env.GOOGLE_CLIENT_SECRET, process.env.GOOGLE_REDIRECT_URI);
  res.redirect(oauth2Client.generateAuthUrl({ access_type: 'offline', scope: ['https://www.googleapis.com/auth/calendar.readonly'] }));
});
app.get('/auth/google/callback', async (req, res) => {
  const oauth2Client = new google.auth.OAuth2(process.env.GOOGLE_CLIENT_ID, process.env.GOOGLE_CLIENT_SECRET, process.env.GOOGLE_REDIRECT_URI);
  const { tokens } = await oauth2Client.getToken(req.query.code);
  fs.writeFileSync(TOKEN_PATH, JSON.stringify(tokens));
  res.send('Calendar Connected! You can close this tab.');
});

app.listen(3000, () => console.log("--- SYSTEM READY ON PORT 3000 ---"));