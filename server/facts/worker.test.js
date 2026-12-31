// Runs the worker on a database in memory: "bun test" in this folder. Nothing
// leaves the computer.
import { Database } from "bun:sqlite";
import { expect, test } from "bun:test";
import { readFileSync } from "node:fs";

import worker from "./worker.js";

// As much of D1 as the worker uses.
function world(password = "a long password") {
    const db = new Database(":memory:");
    db.exec(readFileSync(new URL("schema.sql", import.meta.url), "utf8"));
    const prepare = (sql, values = []) => ({
        bind: (...more) => prepare(sql, more),
        run: async () => db.query(sql).run(...values),
        all: async () => ({ results: db.query(sql).all(...values) }),
    });
    const env = { DB: { prepare, batch: (all) => Promise.all(all.map((one) => one.all())) }, READ_PASSWORD: password };
    return {
        db,
        post: async (body, path = "/facts") => (await worker.fetch(new Request(`https://example.org${path}`, { method: "POST", body: typeof body === "string" ? body : JSON.stringify(body), headers: { "cf-connecting-ip": "203.0.113.7" } }), env)).status,
        get: (given, path = "/") => worker.fetch(new Request(`https://example.org${path}`, { headers: given === undefined ? {} : { authorization: `Basic ${btoa(`me:${given}`)}` } }), env),
    };
}

const facts = (more = {}) => ({
    format: 1,
    number: "5e0c1f7a93b24d68a1c7e2f0946bd385",
    iwd2r: "0.1.0",
    system: "linux",
    games: ["original", "enhanced", "enhanced-mods"],
    enhanced_edition: { version: "3.4.2", parts: [1000, 30] },
    hd_pack: [{ part: "maps", version: 3 }],
    mods: [{ game: "enhanced-mods", name: "cdtweaks", version: "v18", parts: [3083] }],
    other_mods: 1,
    newest_saves: [{ game: "enhanced-mods", chapter: 2, hours: 412, difficulty: 3, heroes: [{ fighter: 6 }, { cleric: 5, rogue: 1 }] }],
    ...more,
});

test("a good text is kept, once per number and day", async () => {
    const { db, post } = world();
    expect(await post(facts())).toBe(204);
    expect(await post(facts({ iwd2r: "0.1.1" }))).toBe(204);
    const rows = db.query("SELECT * FROM facts").all();
    expect(rows.length).toBe(1);
    expect(Object.keys(rows[0])).toEqual(["number", "day", "body"]);
    expect(JSON.parse(rows[0].body)).toEqual(facts({ iwd2r: "0.1.1" }));
    expect(JSON.stringify(rows)).not.toContain("203.0.113.7");
    expect(await post(facts({ number: "a".repeat(32) }))).toBe(204);
    expect(db.query("SELECT * FROM facts").all().length).toBe(2);
});

test("what the launcher leaves out may be missing", async () => {
    const { post } = world();
    const small = facts({ games: ["original"], hd_pack: [], mods: [], other_mods: 0, newest_saves: [{ game: "original", chapter: 0, hours: 0, heroes: [{}] }] });
    delete small.enhanced_edition;
    expect(await post(small)).toBe(204);
});

test("anything else is refused", async () => {
    const { db, post } = world();
    const save = facts().newest_saves[0];
    const mod = facts().mods[0];
    const bad = [
        "", "{", "[]", "null", "1",
        facts({ name: "Marta" }),
        facts({ format: 2 }),
        facts({ number: "Marta" }),
        facts({ number: "5E0C1F7A93B24D68A1C7E2F0946BD385" }),
        facts({ iwd2r: "<script>" }),
        facts({ system: "amiga" }),
        facts({ games: ["original", "doom"] }),
        facts({ other_mods: -1 }),
        facts({ other_mods: "1" }),
        facts({ enhanced_edition: { version: "3", parts: [1.5] } }),
        facts({ mods: [{ ...mod, name: "C:\\Users\\Marta" }] }),
        facts({ mods: [{ ...mod, path: "x" }] }),
        facts({ mods: Array(101).fill(mod) }),
        facts({ newest_saves: [{ ...save, hero: "Elwing" }] }),
        facts({ newest_saves: [{ ...save, heroes: [{ Elwing: 1 }] }] }),
        facts({ newest_saves: [{ ...save, heroes: Array(7).fill({ bard: 1 }) }] }),
        facts({ newest_saves: [{ ...save, chapter: 21 }] }),
        JSON.stringify(facts()).replace("\"format\"", "\"__proto__\":{},\"format\""),
    ];
    for (const one of bad)
        expect([one, await post(one)]).toEqual([one, 400]);
    const without = facts();
    delete without.system;
    expect(await post(without)).toBe(400);
    expect(await post(JSON.stringify(facts()) + " ".repeat(32768))).toBe(413);
    expect(await post(facts(), "/other")).toBe(404);
    expect(db.query("SELECT * FROM facts").all().length).toBe(0);
});

test("the totals are behind the password and count players once", async () => {
    const { db, post, get } = world();
    await post(facts());
    await post(facts({ number: "b".repeat(32), system: "windows", mods: [{ ...facts().mods[0], name: "CDTweaks" }] }));
    db.exec(`INSERT INTO facts SELECT number, date('now', '-3 days'), replace(body, '0.1.0', '0.0.9') FROM facts WHERE number LIKE 'b%'`);
    db.exec(`INSERT INTO facts SELECT '${"c".repeat(32)}', date('now', '-40 days'), body FROM facts WHERE number LIKE 'b%' LIMIT 1`);
    expect((await get()).status).toBe(401);
    expect((await get("wrong")).status).toBe(401);
    expect((await get("a long password", "/facts")).status).toBe(404);
    const answer = await get("a long password");
    expect(answer.status).toBe(200);
    const page = await answer.text();
    for (const row of [["in the last 30 days", 2], ["0.1.0", 2], ["linux", 1], ["windows", 1], ["enhanced-mods", 2], ["3.4.2", 2], [1000, 2], ["maps 3", 2], ["cdtweaks", 2], ["enhanced-mods, 2", 2], ["fighter", 2], ["rogue", 2]])
        expect(page).toContain(`<tr><td>${row[0]}</td><td>${row[1]}</td></tr>`);
    expect(page).not.toContain("0.0.9");
    expect(page).not.toContain("bbbb");
});

test("without a password set there is no page", async () => {
    expect((await world("").get("")).status).toBe(404);
});
