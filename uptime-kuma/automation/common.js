const { io } = require("socket.io-client");
const { createInterface } = require("node:readline/promises");
const { Writable } = require("node:stream");
const { isDeepStrictEqual } = require("node:util");
const base = "http://127.0.0.1:3001";
const socket = io(base, { autoConnect: false, reconnection: false });
let monitors, pages, saving = false;
socket.on("monitorList", list => monitors = list);
socket.on("statusPageList", list => pages = Object.values(list));

async function ask(prompt, secret = false) {
    const output = secret ? new Writable({ write(chunk, enc, done) { done(); } }) : process.stdout;
    const input = createInterface({ input: process.stdin, output, terminal: true });
    input.on("SIGINT", () => process.exit(130));
    if (secret) process.stdout.write(prompt);
    try {
        return await input.question(secret ? "" : prompt);
    } finally {
        input.close();
        if (secret) console.log();
    }
}

async function call(event, ...args) {
    if (!socket.connected) throw Error("Disconnected");
    const result = await socket.timeout(15000).emitWithAck(event, ...args);
    if (!result.ok && !result.tokenRequired) throw Error(result.msg || event + " failed");
    return result;
}

async function readPage(slug) {
    const { config } = await call("getStatusPage", slug);
    // A unique query avoids the five-minute public page cache.
    const response = await fetch(base + "/api/status-page/" + encodeURIComponent(slug)
        + "?review=" + crypto.randomUUID(), { signal: AbortSignal.timeout(10000) });
    const { publicGroupList: groups } = await response.json();
    if (!response.ok || !Array.isArray(groups) || !config?.icon) throw Error("Cannot read page");
    return { config, groups };
}

function matches(m, target) {
    if (m.type !== target.type) return false;
    if (m.type === "port") return m.hostname === target.hostname && Number(m.port) === target.port;
    return new URL(m.url).href === target.url;
}

function find(target) {
    const list = Object.values(monitors);
    const candidates = list.filter(m => matches(m, target));
    if (candidates.length > 1 || list.some(m => m.name === target.name && !matches(m, target))) {
        throw Error("Conflicting monitors for " + target.name + ". Review them in Kuma.");
    }
    return candidates[0];
}

async function probe(target) {
    if (target.type === "http") {
        const response = await fetch(target.url, { signal: AbortSignal.timeout(6000) });
        await response.body?.cancel();
        if (!response.ok) throw Error("HTTP " + response.status);
    } else {
        await new Promise((resolve, reject) => {
            const client = require("node:net").connect(target.port, target.hostname);
            client.setTimeout(6000, () => client.destroy(Error("TCP timeout")));
            client.on("error", reject);
            client.once("connect", () => {
                client.destroy();
                resolve();
            });
        });
    }
}

async function prepare(args, batch) {
    const ids = new Map();
    while (args.length) {
        const [name, type, hostname, rawPort] = args.splice(0, 4);
        const port = Number(rawPort);
        const path = args[0]?.startsWith("/") ? args.shift() : "/";
        if (!/^[a-z0-9][a-z0-9._-]*$/i.test(hostname) || !["http", "port"].includes(type)
            || !Number.isInteger(port) || port < 1 || port > 65535) throw Error("Invalid module " + name);
        const address = hostname + ":" + port;
        const target = type === "http"
            ? { name, type, url: new URL("http://" + address + path).href }
            : { name, type, hostname, port };
        console.log(name, type === "http" ? target.url : "TCP " + address);
        try {
            await probe(target);
        } catch (e) {
            console.log("Skipping unreachable target", e.cause?.message || e.message);
            continue;
        }
        await call("getMonitorList");
        let monitor = find(target);
        if (!monitor) {
            if (!batch) {
                const answer = await ask("Create active monitor every 60s? Type CREATE or Enter to skip: ");
                if (answer.trim().toUpperCase() !== "CREATE") continue;
            }
            await call("getMonitorList");
            if (find(target)) throw Error("Monitor list changed. Review again.");
            const { monitorID } = await call("add", {
                ...target, interval: 60, active: true, accepted_statuscodes: ["200-299"],
                notificationIDList: {}, conditions: [],
            });
            await call("getMonitorList");
            monitor = find(target);
            if (!monitor || monitor.id !== monitorID) throw Error("Check monitor creation in Kuma.");
            console.log("Created", monitorID);
        } else {
            console.log("Reusing", monitor.id, JSON.stringify(monitor.name));
        }
        ids.set(name, monitor.id);
    }
    return ids;
}

function credential(key) {
    const raw = process.env[key];
    if (!raw) return "";
    return require("node:util").parseEnv(key + "=" + raw)[key];
}

async function main() {
    const username = credential("ADMIN_USERNAME") || await ask("Kuma username: ");
    const password = credential("ADMIN_PASSWORD") || await ask("Password: ", true);
    await new Promise((resolve, reject) => {
        socket.once("connect", resolve).once("connect_error", reject).connect();
    });
    let login = await call("login", { username, password });
    if (login.tokenRequired) {
        login = await call("login", { username, password, token: await ask("2FA code: ", true) });
    }
    if (!login.ok || !pages || !monitors) throw Error("Login or list retrieval failed");
    const [mode, ...args] = process.argv.slice(1);
    const prepared = args.length ? await prepare(args, mode !== "interactive") : null;
    if (mode === "page") return createPage(prepared);
    const allowed = prepared && new Set(prepared.values());
    if (allowed?.size === 0) return console.log("Nothing selected.");
    if (!pages.length) return console.log("Create a status page in Kuma first.");
    for (const page of pages) console.log(page.slug, JSON.stringify(page.title));
    const slug = (await ask("Page slug (Enter to skip publication): ")).trim();
    if (!slug) return;
    if (!pages.some(p => p.slug === slug)) throw Error("Unknown page");
    const original = await readPage(slug);
    const { config, groups } = structuredClone(original);
    const present = new Set();
    for (const group of groups) {
        console.log("Group", JSON.stringify(group.name));
        for (const m of group.monitorList) present.add(m.id);
    }
    const available = Object.values(monitors).filter(m => !present.has(m.id) && (!allowed || allowed.has(m.id)));
    if (!available.length) return console.log("No monitors available to add.");
    for (const m of available) console.log(m.id, JSON.stringify(m.name), m.type);
    const ids = new Set((await ask("Monitor IDs (comma separated): ")).split(",").map(s => s.trim()));
    const selected = available.filter(m => ids.has(String(m.id)));
    if (selected.length !== ids.size) throw Error("Invalid or already listed monitor ID");
    const name = (await ask("Existing or new group name: ")).trim();
    if (!name) throw Error("Group name required");
    const matches = groups.filter(g => g.name === name);
    if (matches.length > 1) throw Error("Ambiguous group name");
    const group = matches[0] || { name, monitorList: [] };
    if (!matches.length) groups.push(group);
    console.log("Public page /status/" + slug, matches.length ? "existing group" : "NEW group", JSON.stringify(name));
    if (config.showTags) console.log("Warning: this page displays monitor tags.");
    for (const m of selected) {
        if (config.showTags) console.log("Tags", JSON.stringify(m.tags));
        console.log("+", m.id, JSON.stringify(m.name), "(URL hidden)");
        group.monitorList.push({ id: m.id, sendUrl: false });
    }
    if (await ask("Type " + slug + " to publish, Enter to cancel: ") !== slug) {
        return console.log("Cancelled.");
    }
    if (!isDeepStrictEqual(original, await readPage(slug))) throw Error("Page changed. Review again.");
    await verifySelection(selected, config);
    await savePage(slug, config, groups);
}

async function verifySelection(selected, config) {
    await call("getMonitorList");
    for (const m of selected) {
        const current = monitors[m.id];
        if (!current || current.name !== m.name || current.type !== m.type ||
            current.url !== m.url || current.hostname !== m.hostname || current.port !== m.port ||
            (config.showTags && !isDeepStrictEqual(current.tags, m.tags))) {
            throw Error("Monitor changed. Review again.");
        }
    }
}

async function savePage(slug, config, groups) {
    saving = true;
    await call("saveStatusPage", slug, config, config.icon, groups);
    const saved = (await readPage(slug)).groups;
    const layout = list => list.map(g => [g.name, g.monitorList.map(m => [m.id, !!m.sendUrl, m.url])]);
    if (!isDeepStrictEqual(layout(saved), layout(groups))) throw Error("Page verification failed");
    console.log("Verified /status/" + slug);
}

async function createPage(prepared) {
    const title = "Office Services";
    const slug = "office";
    const services = [
        ["Nginx", ["Nginx"]],
        ["Cassandra", ["Cassandra DB", "Cassandra Web", "Kassandra"]],
        ["RabbitMQ", ["RabbitMQ", "RabbitMQ Management"]],
    ];
    const selected = [];
    const groups = services.map(([name, names]) => ({
        name,
        monitorList: names.map(label => {
            const id = prepared.get(label);
            if (!monitors[id]) throw Error("Missing " + label + ". No page changes made.");
            selected.push(monitors[id]);
            return { id, sendUrl: false };
        }),
    }));
    if (new Set(selected.map(m => m.id)).size !== selected.length) throw Error("Duplicate targets");
    const existing = pages.some(p => p.slug === slug);
    const previous = existing ? await readPage(slug) : null;
    if (previous && (previous.groups.length || previous.config.title !== title || previous.config.showTags)) {
        return console.log("Existing /status/" + slug + " left unchanged.");
    }
    console.log(title, "/status/" + slug, "(public, monitor URLs and tags hidden)");
    for (const group of groups) {
        console.log(group.name, group.monitorList.map(m => JSON.stringify(monitors[m.id].name)).join(", "));
    }
    if (await ask("Type PUBLISH to publish or Enter to cancel: ") !== "PUBLISH") {
        return console.log("No page changes made.");
    }
    await verifySelection(selected, { showTags: false });
    saving = true;
    if (!existing) await call("addStatusPage", title, slug);
    const page = await readPage(slug);
    if (page.groups.length || page.config.title !== title || (previous && !isDeepStrictEqual(previous, page))) {
        throw Error("Page changed. Review in Kuma.");
    }
    page.config.showTags = false;
    await savePage(slug, page.config, groups);
}

main().catch(error => {
    console.error(error.message);
    if (error.message === "authIncorrectCreds") console.error("Check ADMIN_USERNAME and ADMIN_PASSWORD in uptime-kuma/.env against your Kuma login.");
    if (saving) console.error("Check the page in Kuma before retrying.");
    process.exitCode = 1;
}).finally(() => socket.close());
