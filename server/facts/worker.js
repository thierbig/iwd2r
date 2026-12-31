// Takes in the facts players of iwd2r agreed to share (docs/telemetry.md) and
// shows their totals. A Cloudflare Worker with a D1 database; README.md says
// how to set it up.
//
//   POST /facts   the launcher's text (launcher/core/facts.cpp): 204
//   GET /         the totals, behind the password in the secret READ_PASSWORD
//
// It never reads, keeps or logs the address a request comes from.

const MOST_BYTES = 32768;
const DAYS = 30; // the totals are about the players of the last days

const GAMES = ["original", "enhanced", "original-mods", "enhanced-mods"];
const CLASSES = ["barbarian", "bard", "cleric", "druid", "fighter", "monk", "paladin", "ranger", "rogue", "sorcerer", "wizard"];

// What each field may be. A field that isn't here makes the whole text bad.
const whole = (low, high) => (v) => Number.isInteger(v) && v >= low && v <= high;
const words = (pattern) => (v) => typeof v === "string" && pattern.test(v);
const oneOf = (list) => (v) => list.includes(v);
const list = (most, check) => (v) => Array.isArray(v) && v.length <= most && v.every(check);
const object = (fields, optional = {}) => (v) =>
    typeof v === "object" && v !== null && !Array.isArray(v)
    && Object.keys(fields).every((key) => Object.hasOwn(v, key))
    && Object.keys(v).every((key) => (Object.hasOwn(fields, key) ? fields[key](v[key]) : Object.hasOwn(optional, key) && optional[key](v[key])));

const version = words(/^[A-Za-z0-9.+_ -]{1,40}$/);
const parts = list(500, whole(0, 999999));
const hero = object({}, Object.fromEntries(CLASSES.map((name) => [name, whole(1, 100)])));

const isFacts = object({
    format: whole(1, 1),
    number: words(/^[0-9a-f]{32}$/),
    iwd2r: version,
    system: oneOf(["windows", "linux", "mac"]),
    games: list(4, oneOf(GAMES)),
    hd_pack: list(20, object({ part: words(/^[A-Za-z0-9.+_ -]{1,40}$/), version: whole(0, 999999) })),
    mods: list(100, object({ game: oneOf(GAMES), name: words(/^[A-Za-z0-9.+_ -]{1,64}$/), version, parts })),
    other_mods: whole(0, 100000),
    newest_saves: list(4, object({ game: oneOf(GAMES), chapter: whole(0, 20), hours: whole(0, 100000000), heroes: list(6, hero) }, { difficulty: whole(1, 5) })),
}, { enhanced_edition: object({ version, parts }) });

// The body, or null when it is longer than allowed. It stops reading there.
async function readBody(request) {
    if (Number(request.headers.get("content-length") ?? 0) > MOST_BYTES || !request.body)
        return null;
    const pieces = [];
    let size = 0;
    for await (const piece of request.body) {
        size += piece.length;
        if (size > MOST_BYTES)
            return null;
        pieces.push(piece);
    }
    const all = new Uint8Array(size);
    let at = 0;
    for (const piece of pieces) {
        all.set(piece, at);
        at += piece.length;
    }
    return new TextDecoder().decode(all);
}

async function takeIn(request, env) {
    const text = await readBody(request);
    if (text === null)
        return new Response(null, { status: 413 });
    let facts;
    try {
        facts = JSON.parse(text);
    } catch {
        return new Response(null, { status: 400 });
    }
    if (!isFacts(facts))
        return new Response(null, { status: 400 });
    // The server's day: a player's clock may say anything. The second text of
    // a day takes the first one's place.
    const day = new Date().toISOString().slice(0, 10);
    await env.DB.prepare("INSERT OR REPLACE INTO facts (number, day, body) VALUES (?, ?, ?)").bind(facts.number, day, JSON.stringify(facts)).run();
    return new Response(null, { status: 204 });
}

// Compares hashes, so that the time it takes tells nothing about the password.
async function isPassword(given, password) {
    const hash = async (text) => new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text)));
    const [a, b] = [await hash(given), await hash(password)];
    return a.reduce((different, byte, i) => different | (byte ^ b[i]), 0) === 0;
}

// The browser asks for a name and a password; the name doesn't matter.
async function mayRead(request, env) {
    const [kind, code] = (request.headers.get("authorization") ?? "").split(" ");
    if (kind !== "Basic" || !code)
        return false;
    try {
        const text = atob(code);
        return await isPassword(text.slice(text.indexOf(":") + 1), env.READ_PASSWORD);
    } catch {
        return false;
    }
}

// Every total counts players, not days: each one's newest text only.
const NEWEST = `WITH newest AS (SELECT number, body, MAX(day) AS day FROM facts WHERE day > date('now', '-${DAYS} days') GROUP BY number)`;
const TOTALS = [
    ["Players", `${NEWEST} SELECT 'in the last ${DAYS} days' AS what, COUNT(*) AS players FROM newest`],
    ["iwd2r's version", `${NEWEST} SELECT body ->> '$.iwd2r' AS what, COUNT(*) AS players FROM newest GROUP BY what ORDER BY players DESC`],
    ["System", `${NEWEST} SELECT body ->> '$.system' AS what, COUNT(*) AS players FROM newest GROUP BY what ORDER BY players DESC`],
    ["Installed games", `${NEWEST} SELECT value AS what, COUNT(*) AS players FROM newest, json_each(body, '$.games') GROUP BY what ORDER BY players DESC`],
    ["The Enhanced Edition's version", `${NEWEST} SELECT body ->> '$.enhanced_edition.version' AS what, COUNT(*) AS players FROM newest WHERE what IS NOT NULL GROUP BY what ORDER BY players DESC`],
    ["The Enhanced Edition's parts", `${NEWEST} SELECT value AS what, COUNT(DISTINCT number) AS players FROM newest, json_each(body, '$.enhanced_edition.parts') GROUP BY what ORDER BY players DESC, what LIMIT 100`],
    ["HD pack", `${NEWEST} SELECT (value ->> '$.part') || ' ' || (value ->> '$.version') AS what, COUNT(DISTINCT number) AS players FROM newest, json_each(body, '$.hd_pack') GROUP BY what ORDER BY players DESC, what`],
    ["Mods", `${NEWEST} SELECT lower(value ->> '$.name') AS what, COUNT(DISTINCT number) AS players FROM newest, json_each(body, '$.mods') GROUP BY what ORDER BY players DESC, what LIMIT 100`],
    ["Mods with versions", `${NEWEST} SELECT lower(value ->> '$.name') || ', ' || (value ->> '$.version') || ', ' || (value ->> '$.game') AS what, COUNT(DISTINCT number) AS players FROM newest, json_each(body, '$.mods') GROUP BY what ORDER BY players DESC, what LIMIT 200`],
    ["Mods that are only counted", `${NEWEST} SELECT body ->> '$.other_mods' AS what, COUNT(*) AS players FROM newest GROUP BY what ORDER BY what`],
    ["Chapter of the newest save", `${NEWEST} SELECT (value ->> '$.game') || ', ' || (value ->> '$.chapter') AS what, COUNT(DISTINCT number) AS players FROM newest, json_each(body, '$.newest_saves') GROUP BY what ORDER BY what`],
    ["Difficulty", `${NEWEST} SELECT value ->> '$.difficulty' AS what, COUNT(DISTINCT number) AS players FROM newest, json_each(body, '$.newest_saves') WHERE what IS NOT NULL GROUP BY what ORDER BY what`],
    ["Heroes in the party", `${NEWEST} SELECT json_array_length(value, '$.heroes') AS what, COUNT(DISTINCT number) AS players FROM newest, json_each(body, '$.newest_saves') GROUP BY what ORDER BY what`],
    ["Classes", `${NEWEST} SELECT class.key AS what, COUNT(DISTINCT number) AS players FROM newest, json_each(body, '$.newest_saves') AS save, json_each(save.value, '$.heroes') AS hero, json_each(hero.value) AS class GROUP BY what ORDER BY players DESC, what`],
    ["Players a day", `SELECT day AS what, COUNT(*) AS players FROM facts WHERE day > date('now', '-${DAYS} days') GROUP BY day ORDER BY day DESC`],
];

const plain = (text) => String(text).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

async function totals(env) {
    const answers = await env.DB.batch(TOTALS.map(([, sql]) => env.DB.prepare(sql)));
    const tables = TOTALS.map(([title], i) => {
        const rows = answers[i].results.map((row) => `<tr><td>${plain(row.what)}</td><td>${plain(row.players)}</td></tr>`).join("");
        return `<section><h2>${plain(title)}</h2><table>${rows || "<tr><td>nothing yet</td></tr>"}</table></section>`;
    });
    return `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>iwd2r facts</title>
<style>body{font:16px/1.5 system-ui,sans-serif;margin:2rem;color-scheme:light dark}main{columns:22rem}section{break-inside:avoid;margin-bottom:1.5rem}h2{font-size:1rem;margin:0}table{border-collapse:collapse;width:100%}td{border-bottom:1px solid #8884;overflow-wrap:anywhere}td+td{text-align:right}</style>
<h1>What iwd2r is played with</h1><p>Players of the last ${DAYS} days who agreed to share it, each counted once.</p><main>${tables.join("")}</main></html>`;
}

export default {
    async fetch(request, env) {
        const path = new URL(request.url).pathname;
        if (path === "/facts" && request.method === "POST")
            return takeIn(request, env);
        // Without a password there is nothing to see.
        if (path !== "/" || request.method !== "GET" || !env.READ_PASSWORD)
            return new Response(null, { status: 404 });
        if (!await mayRead(request, env))
            return new Response(null, { status: 401, headers: { "www-authenticate": "Basic realm=\"iwd2r facts\"" } });
        return new Response(await totals(env), {
            headers: {
                "content-type": "text/html; charset=utf-8",
                "cache-control": "no-store",
                "content-security-policy": "default-src 'none'; style-src 'unsafe-inline'",
            },
        });
    },
};
