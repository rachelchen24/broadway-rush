/* Report rush availability (SPEC 3.10): saves a visitor's report as pending. Nothing here reaches the model;
   Rachel approves or rejects each one with `python -m broadway_rush.user_reports`.
   Vercel serverless function, plain Node. Uses the same Upstash Redis settings as Refresh (see refresh.js).

   Stored: hash reports:pending {id: report JSON}, and reports:photo:<id> (shrunk JPEG, gone after 30 days or at review).
   Guardrails: hidden honeypot field, PER_IP reports a day per device/network, DAILY_CAP a day in total. No raw IPs kept. */
"use strict";
const { etParts, secondsToMidnightET, store, clientKey, send } = require("./refresh.js").shared;

const PER_IP = 20; // friends on the same Wi-Fi share this
const DAILY_CAP = 100;
const MAX_BODY = 1_500_000;
const MAX_PHOTO = 900_000; // characters of base64; the page shrinks photos to fit
const PHOTO_DAYS = 30;

class Invalid extends Error {}

async function readBody(req) {
  if (req.body && typeof req.body === "object") return req.body; // Vercel already parsed it
  const chunks = [];
  let size = 0;
  for await (const c of req) { size += c.length; if (size > MAX_BODY) throw new Invalid("too much data"); chunks.push(c); }
  let body;
  try { body = JSON.parse(Buffer.concat(chunks).toString("utf8")); } catch { /* handled below */ }
  if (!body || typeof body !== "object") throw new Invalid("unreadable report");
  return body;
}

/* ---------- checks: every field is re-checked here, whatever the page sent ---------- */
const clean = (v, max) => String(v ?? "").replace(/[\u0000-\u001f\u007f-\u009f]+/g, " ").trim().slice(0, max);
function number(v, name, max, whole = true) {
  if (v === "" || v === null || v === undefined) return null;
  const n = Number(v);
  if (!Number.isFinite(n) || n < 0 || n > max || (whole && !Number.isInteger(n))) throw new Invalid(name);
  return n;
}
function time(v, name, required) {
  if (!v && !required) return null;
  if (!/^([01]\d|2[0-3]):[0-5]\d$/.test(String(v))) throw new Invalid(name);
  return v;
}
function choice(v, name, options, required) {
  if (!v && !required) return null;
  if (!options.includes(v)) throw new Invalid(name);
  return v;
}
function realDate(v, today) {
  const ok = /^\d{4}-\d{2}-\d{2}$/.test(String(v)) && !Number.isNaN(Date.parse(v)) && new Date(v).toISOString().slice(0, 10) === v;
  if (!ok || v > today || v < "2024-01-01") throw new Invalid("date (today or earlier)");
  return v;
}
function check(b, today) {
  const show = clean(b.show, 120);
  if (!show) throw new Invalid("show");
  return {
    date: realDate(b.date, today),
    show, show_id: clean(b.show_id, 80),
    performance: choice(b.perf, "performance", ["Matinee", "Evening", "Not sure"], true),
    arrived: time(b.arrived, "time you arrived", true),
    ahead: number(b.ahead, "people ahead of you", 2000),
    available: number(b.available, "rush tickets available", 2000),
    got: choice(b.got, "did you get tickets", ["Yes", "No", "Only full price"], true),
    bought: number(b.bought, "tickets bought", 50),
    paid: number(b.paid, "price paid", 5000, false),
    sro: choice(b.sro, "standing room", ["Yes", "No", "Don't know"], false),
    sold_out: time(b.soldout, "time rush sold out", false),
    notes: clean(b.notes, 1000),
  };
}

async function handler(req, res) {
  if (req.method !== "POST") return send(res, 405, { error: "method" });
  const kv = store();
  if (!kv) return send(res, 503, { error: "not_set_up" });

  let report, id, photo;
  try {
    const b = await readBody(req);
    if (b.website) return send(res, 200, { ok: true }); // honeypot: people never see this field, so only bots fill it
    id = String(b.id || "");
    if (!/^[0-9a-f]{32}$/.test(id)) throw new Invalid("report id");
    report = check(b, etParts().date);
    photo = b.photo || "";
    if (photo && (typeof photo !== "string" || photo.length > MAX_PHOTO || !/^\/9j\/[A-Za-z0-9+/]+={0,2}$/.test(photo))) throw new Invalid("photo");
  } catch (err) {
    if (err instanceof Invalid) return send(res, 400, { error: "invalid", field: err.message });
    throw err;
  }

  const { date } = etParts();
  const ttl = secondsToMidnightET();
  const ipKey = `reports:ip:${date}:${clientKey(req)}`, dayKey = `reports:count:${date}`;
  const [mine, , all] = await kv(["INCR", ipKey], ["EXPIRE", ipKey, ttl], ["INCR", dayKey], ["EXPIRE", dayKey, ttl]);
  if (Number(mine) > PER_IP || Number(all) > DAILY_CAP) return send(res, 429, { error: "limit" });

  // Photo first, so a saved report never points at a photo that failed. NX: pressing Send again after a lost
  // connection (same id) doesn't save the report twice.
  if (photo) await kv(["SET", `reports:photo:${id}`, photo, "NX", "EX", PHOTO_DAYS * 86400]);
  const row = { id, submitted_at: new Date().toISOString(), ...report, photo: !!photo };
  await kv(["HSETNX", "reports:pending", id, JSON.stringify(row)]);
  return send(res, 200, { ok: true });
}

module.exports = async (req, res) => {
  try { await handler(req, res); } catch (err) { send(res, 500, { error: "server" }); console.error(err); }
};
