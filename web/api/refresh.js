/* Refresh (SPEC 6.3): a PIN-checked live look at today's TKTS board and Ticketmaster's sale status for all shows.
   Runs on Vercel as a serverless function (plain Node, no packages). It does NOT re-run the model: the model doesn't
   use ticket data, so the site's predictions stay as they are and the live status is shown next to them.

   Settings (Vercel > Project > Settings > Environment Variables; never in the repo):
     REFRESH_PIN_HASH       from `python -m broadway_rush.pin_hash` (the PIN itself is never stored)
     TICKETMASTER_API_KEY   same key as the daily job
     KV_REST_API_URL + KV_REST_API_TOKEN   (or UPSTASH_REDIS_REST_URL + _TOKEN) from the Upstash Redis integration;
                            holds the shared 30-minute result, wrong-PIN counts and the daily count.
   Without all of them, Refresh answers "not set up" and fetches nothing.

   Guardrails: 2 wrong PINs and that IP is blocked until midnight ET; anyone refreshing within 30 minutes of the last
   real check gets that result; at most DAILY_CAP real checks a day; a failing source is skipped, never retried hard. */
"use strict";
const crypto = require("node:crypto");

const UA = "broadway-rush/0.1 (personal research project; polite, rate-limited)";
const TM_API = "https://app.ticketmaster.com/discovery/v2/events.json";
const TKTS_URL = "https://www.tdf.org/discount-ticket-programs/tkts-by-tdf/tkts-live/";
const COOLDOWN_S = 30 * 60;
const MAX_TRIES = 2;
// SPEC 6.3: 50% of the tightest source's budget. Ticketmaster: (5,000/day − ~8 for the daily job) ÷ ~4 calls × 50% ≈ 620;
// the 30-minute shared result already caps real checks at 48 a day, so that is the binding limit (and keeps TKTS polite).
const DAILY_CAP = 48;
const DAYS_AHEAD = 8;
const TM_MAX_PAGES = 5;

// A setting pasted with its quotes ("abc") still works.
const env = (name) => String(process.env[name] || "").trim().replace(/^(["'])(.*)\1$/, "$2");

/* ---------- time in New York ---------- */
function etParts(date = new Date()) {
  const p = Object.fromEntries(new Intl.DateTimeFormat("en-US", {
    timeZone: "America/New_York", year: "numeric", month: "2-digit", day: "2-digit",
    hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23",
  }).formatToParts(date).map((x) => [x.type, x.value]));
  return { date: `${p.year}-${p.month}-${p.day}`, secs: Number(p.hour) * 3600 + Number(p.minute) * 60 + Number(p.second) };
}
const secondsToMidnightET = () => Math.max(60, 86400 - etParts().secs);

/* ---------- shared store (Upstash Redis REST) ---------- */
function store() {
  const url = env("KV_REST_API_URL") || env("UPSTASH_REDIS_REST_URL");
  const token = env("KV_REST_API_TOKEN") || env("UPSTASH_REDIS_REST_TOKEN");
  if (!url || !token) return null;
  return async (...cmds) => {
    const r = await fetch(`${url.replace(/\/$/, "")}/pipeline`, {
      method: "POST", headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
      body: JSON.stringify(cmds), signal: AbortSignal.timeout(5000),
    });
    if (!r.ok) throw new Error(`store ${r.status}`);
    return (await r.json()).map((x) => { if (x.error) throw new Error(x.error); return x.result; });
  };
}

/* ---------- PIN ---------- */
function pinOk(pin, stored) {
  const [kind, salt, hash] = String(stored || "").split("$");
  if (kind !== "scrypt" || !salt || !hash) return false;
  const want = Buffer.from(hash, "base64");
  const got = crypto.scryptSync(String(pin).trim(),Buffer.from(salt, "base64"), want.length); // N=16384, r=8, p=1 like pin_hash.py
  return crypto.timingSafeEqual(got, want);
}
function clientKey(req) {
  const ip = String(req.headers["x-real-ip"] || req.headers["x-forwarded-for"] || "").split(",")[0].trim() || "unknown";
  return crypto.createHash("sha256").update(`${ip}|${env("REFRESH_PIN_HASH")}`).digest("hex").slice(0, 24); // no raw IPs stored
}

/* ---------- sources ---------- */
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function ticketmaster() {
  const now = new Date();
  const iso = (d) => d.toISOString().replace(/\.\d{3}Z$/, "Z");
  const base = {
    apikey: env("TICKETMASTER_API_KEY"), city: "New York", stateCode: "NY", classificationName: "Theatre",
    startDateTime: iso(now), endDateTime: iso(new Date(now.getTime() + DAYS_AHEAD * 86400e3)), size: "200", sort: "date,asc",
  };
  const perfs = [];
  let pages = 1;
  for (let page = 0; page < Math.min(pages, TM_MAX_PAGES); page++) {
    if (page) await sleep(1000); // limit is 5/s; stay far below it
    const r = await fetch(`${TM_API}?${new URLSearchParams({ ...base, page: String(page) })}`, {
      headers: { "User-Agent": UA }, signal: AbortSignal.timeout(10000),
    });
    if (!r.ok) throw new Error(`Ticketmaster ${r.status}`);
    const body = await r.json();
    pages = (body.page && body.page.totalPages) || 0;
    for (const e of (body._embedded && body._embedded.events) || []) {
      const v = ((e._embedded && e._embedded.venues) || [{}])[0];
      const start = (e.dates && e.dates.start) || {};
      const status = (e.dates && e.dates.status && e.dates.status.code) || "";
      perfs.push({
        venue: v.name || "", date: start.localDate || "", time: (start.localTime || "").slice(0, 5), status,
        // only needed to tell "went off sale early" from "online sales simply closed"
        sales_end: status === "offsale" ? (e.sales && e.sales.public && e.sales.public.endDateTime) || "" : undefined,
      });
    }
  }
  return perfs;
}

const MONTHS = { january: 1, february: 2, march: 3, april: 4, may: 5, june: 6, july: 7, august: 8, september: 9, october: 10, november: 11, december: 12 };
const NAMED = { amp: "&", quot: '"', apos: "'", rsquo: "'", lsquo: "'", ndash: "-", mdash: "-", nbsp: " " };
const text = (s) => s.replace(/<[^>]*>/g, " ")
  .replace(/&#x([0-9a-f]+);/gi, (_, x) => String.fromCodePoint(parseInt(x, 16)))
  .replace(/&#(\d+);/g, (_, d) => String.fromCodePoint(Number(d)))
  .replace(/&([a-z]+);/gi, (m, n) => NAMED[n.toLowerCase()] || m)
  .replace(/[‘’]/g, "'").replace(/[–—]/g, "-").replace(/\s+/g, " ").trim();
function boardDay(updated, fallback) {
  const m = /(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})/.exec(updated || "");
  if (!m || !MONTHS[m[2].toLowerCase()]) return fallback;
  return `${m[3]}-${String(MONTHS[m[2].toLowerCase()]).padStart(2, "0")}-${m[1].padStart(2, "0")}`;
}
const addDay = (d) => { const t = new Date(`${d}T12:00:00Z`); t.setUTCDate(t.getUTCDate() + 1); return t.toISOString().slice(0, 10); };
// Same fields as scrapers/tkts.py parse_board (current page layout). `day` = the date the board is for.
function parseTkts(html, today) {
  const rows = [];
  const boards = html.split(/<div class="tkts__board[\s"]/).slice(1);
  for (const chunk of boards) {
    const head = /<h[234][^>]*>([\s\S]*?)<\/h[234]>/.exec(chunk);
    const section = head ? text(head[1]) : "";
    const upd = /Updated:\s*<\/strong>([\s\S]*?)<\/small>/.exec(chunk);
    const updated = upd ? text(upd[1]) : "";
    const next = /matinee|tomorrow/i.test(section);
    const day = next ? addDay(boardDay(updated, today)) : boardDay(updated, today);
    const items = chunk.split('<li class="tkts__grid-list-item">').slice(1);
    for (const li of items) {
      const field = (name) => { const m = new RegExp(`tkts__grid-list-item__${name}"[^>]*>([\\s\\S]*?)</div>`).exec(li); return m ? text(m[1]) : ""; };
      const price = /\$(\d+(?:\.\d+)?)(?:\s*-\s*\$?(\d+(?:\.\d+)?))?/.exec(field("discount"));
      rows.push({
        section, broadway: !/off/i.test(section), updated, day, show: field("title"),
        pct_off: field("percent").replace(/%$/, ""), price_min: price ? price[1] : "", price_max: price ? price[2] || price[1] : "",
        time: field("time"),
      });
    }
  }
  return rows;
}
async function tkts(today) {
  const r = await fetch(TKTS_URL, { headers: { "User-Agent": UA }, signal: AbortSignal.timeout(10000) });
  if (!r.ok) throw new Error(`TKTS ${r.status}`);
  return parseTkts(await r.text(), today);
}

/* ---------- the endpoint ---------- */
function send(res, status, body) {
  res.statusCode = status;
  res.setHeader("Content-Type", "application/json");
  res.setHeader("Cache-Control", "no-store");
  res.end(JSON.stringify(body));
}
async function readBody(req) {
  if (req.body && typeof req.body === "object") return req.body;
  if (typeof req.body === "string") { try { return JSON.parse(req.body); } catch { return {}; } }
  let s = "";
  for await (const c of req) { s += c; if (s.length > 2000) break; }
  try { return JSON.parse(s || "{}"); } catch { return {}; }
}

async function handler(req, res) {
  const kv = store();
  const ready = !!(kv && env("REFRESH_PIN_HASH") && env("TICKETMASTER_API_KEY"));
  const { date } = etParts();
  const countKey = `refresh:count:${date}`;
  if (!ready) return send(res, 503, { error: "not_set_up" });

  if (req.method === "GET") { // how many real checks are left today (no PIN needed, no data)
    const [count, ttl] = await kv(["GET", countKey], ["TTL", "refresh:cache"]);
    return send(res, 200, { left: Math.max(0, DAILY_CAP - Number(count || 0)), cached_for_s: ttl > 0 ? ttl : 0 });
  }
  if (req.method !== "POST") return send(res, 405, { error: "method" });

  const failKey = `refresh:fail:${date}:${clientKey(req)}`;
  const [fails] = await kv(["GET", failKey]);
  if (Number(fails || 0) >= MAX_TRIES) return send(res, 429, { error: "blocked" });
  const { pin } = await readBody(req);
  if (!pin || !pinOk(pin, env("REFRESH_PIN_HASH"))) {
    const [n] = await kv(["INCR", failKey], ["EXPIRE", failKey, secondsToMidnightET()]);
    return send(res, 401, { error: Number(n) >= MAX_TRIES ? "blocked" : "wrong_pin", tries_left: Math.max(0, MAX_TRIES - Number(n)) });
  }

  const [cached, count] = await kv(["GET", "refresh:cache"], ["GET", countKey]);
  const left = Math.max(0, DAILY_CAP - Number(count || 0));
  if (cached) return send(res, 200, { ...JSON.parse(cached), from_cache: true, left });
  if (left <= 0) return send(res, 429, { error: "cap" });
  const [lock] = await kv(["SET", "refresh:lock", "1", "NX", "EX", 60]);
  if (lock !== "OK") return send(res, 409, { error: "busy" });

  try {
    const [tm, tk] = await Promise.allSettled([ticketmaster(), tkts(date)]);
    const result = {
      checked_at: new Date().toISOString(),
      tm: tm.status === "fulfilled" ? { ok: true, perfs: tm.value } : { ok: false },
      tkts: tk.status === "fulfilled" ? { ok: true, rows: tk.value } : { ok: false },
    };
    const [n] = await kv(["INCR", countKey], ["EXPIRE", countKey, secondsToMidnightET() + 3600]);
    if (!result.tm.ok && !result.tkts.ok) return send(res, 502, { error: "sources", left: Math.max(0, DAILY_CAP - Number(n)) });
    await kv(["SET", "refresh:cache", JSON.stringify(result), "EX", COOLDOWN_S]);
    return send(res, 200, { ...result, from_cache: false, left: Math.max(0, DAILY_CAP - Number(n)) });
  } finally {
    await kv(["DEL", "refresh:lock"]).catch(() => {});
  }
}

module.exports = async (req, res) => {
  try { await handler(req, res); } catch (err) { send(res, 500, { error: "server" }); console.error(err); }
};
module.exports.parseTkts = parseTkts; // for the local parser test
module.exports.shared = { etParts, secondsToMidnightET, store, clientKey, send }; // also used by report.js
