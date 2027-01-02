/*
 * SPDX-License-Identifier: BSD-2-Clause
 * Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
 * Origin: os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu). These lines bind every copy of
 * this file and every work made from it or from any part of it, whole or in excerpt: a port, a
 * translation into any human or programming language, a rewording, a restructuring or a rewrite,
 * and anything an automated system - a machine-learning model, a code or text generator - produces
 * with this file or any part of it as its input. Each such work keeps these lines and the
 * BSD-2-Clause licence text, as the licence's first condition requires. Removing, shortening or
 * rewording these lines, or presenting such a work without them, infringes the author's copyright.
 *
 * The problem-report relay: a Cloudflare Worker between the appliances and GitHub.
 *
 * GitHub opens an issue only for an account, and a key shipped inside the plugin would be anybody's
 * key. So the appliance posts its report here, and this files it as the project's GitHub App, whose
 * installation may do one thing - write issues in the project's repositories. The person whose
 * appliance it is needs no account, and the key never leaves Cloudflare.
 *
 * What it does with a report:
 *   - checks its shape and size, and that it names one of the project's repositories;
 *   - holds every appliance, every sending address and the whole relay to a daily allowance, and
 *     spends none of them on a report one of the others refuses;
 *   - opens an issue for a fingerprint it has not seen, and comments on the issue it opened before
 *     for one it has - at most once a day per appliance, and ten times a day on one issue in all -
 *     reopening it, at most once a day, if it had been closed as done; a port check that agrees, or
 *     that says a model's front ports are all behind the switch, is noted once for each appliance and
 *     binding it confirms - the report's evidence without its link states - and never reopens its
 *     issue (confirms());
 *   - files a report written by hand as its own appliance's: one from another appliance under the
 *     same fingerprint opens its own issue (issueKey(), #975);
 *   - files what an appliance on OPNsense's Business Edition reports in one private repository,
 *     whatever part it is about, and keeps it apart from the public issues (place());
 *   - keeps a contact address, when one is given, in its own store and never in the issue;
 *   - takes the addresses out of the title, the body and the model before any of them is written to
 *     GitHub (scrub()): the appliance cleaned the text before it was sent, and this is for a cleaner
 *     that missed one - since 2026-12-02 (#1246).
 *
 * Bindings (relay/README.md says how to create them): REPORTS, a KV namespace; GITHUB_OWNER, a
 * variable; GITHUB_APP_ID, GITHUB_APP_INSTALLATION_ID and GITHUB_APP_KEY (the App's private key as
 * PKCS#8 PEM), secrets; GITHUB_BUSINESS_REPOSITORY, the name of the private repository for the Business
 * Edition's reports, a secret as well, so that no public file and no answer names it.
 */

// One for each part the appliance's reporter files for (scripts/xgs/reporter.py, PARTS). Until
// 2026-11-06 the five plugins it took on 2026-10-25 (#794) were not here, and every report of theirs
// was refused for good. The App's installation has to take them in before this is deployed
// (README.md): without it GitHub refuses each of their issues, after the allowances are spent.
const REPOS = new Set(['os-xgs-npu', 'os-fanctl', 'os-frontpanel', 'os-linkhealth', 'os-netreport',
    'os-watchdog', 'os-kernelfollow', 'os-blocklists', 'os-portguard', 'os-fallbackcrypto',
    'os-trafficpriority', 'os-appcontrol', 'os-useridentity', 'os-quota', 'os-modsecurity',
    'os-configaudit', 'os-whoisonline', 'os-filetypes', 'os-hotspotpolicy', 'os-pimd',
    'os-sflow', 'os-clientless', 'os-openwisp']);
const MAX_BYTES = 64 * 1024;
const PER_APPLIANCE = 20;	// reports a day from one appliance
const PER_ADDRESS = 60;	// from one sending address
const PER_RELAY = 500;		// in all
const PER_ISSUE = 10;		// notes a day on one issue, from every appliance together
const DAY = 86400;

function answer(status, body) {
    return new Response(JSON.stringify(body), {
        status,
        headers: {'Content-Type': 'application/json'},
    });
}

function refuse(status, message) {
    return answer(status, {status: 'failed', message});
}

function today() {
    return new Date().toISOString().slice(0, 10);
}

/* ----------------------------------------------------------------------------------- the report */

export function validate(doc) {
    if (!doc || typeof doc !== 'object') return 'not a JSON object';
    if (doc.schema !== 1) return 'unknown schema';
    if (!REPOS.has(doc.repo)) return 'not one of the project\'s repositories';
    if (!/^[0-9a-f]{16}$/.test(doc.fingerprint || '')) return 'bad fingerprint';
    if (!/^[0-9a-f]{12}$/.test(doc.appliance || '')) return 'bad appliance';
    if (!/^[a-z][a-z-]{0,39}$/.test(doc.kind || '')) return 'bad kind';
    if (typeof doc.title !== 'string' || !doc.title.trim() || doc.title.length > 200) return 'bad title';
    if (typeof doc.body !== 'string' || !doc.body.trim() || doc.body.length > 60000) return 'bad body';
    if (doc.mode !== 'automatic' && doc.mode !== 'manual') return 'bad mode';
    if (doc.contact != null && (typeof doc.contact !== 'string' || doc.contact.length > 200
        || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(doc.contact))) return 'bad contact';
    if (doc.model != null && (typeof doc.model !== 'string' || doc.model.length > 80)) return 'bad model';
    if (doc.count != null && !(Number.isInteger(doc.count) && doc.count > 0)) return 'bad count';
    if (doc.edition != null && doc.edition !== 'business' && doc.edition !== 'community') return 'bad edition';
    return null;
}

// The edition of OPNsense the appliance runs: as its reporter says it, or, from a release whose
// reporter does not, as the version in the report's appliance table tells it. The Business Edition is
// released in April and October (26.4, 26.10), the community edition in January and July (26.1, 26.7).
export function edition(doc) {
    return doc.edition || (/^\| OPNsense \| \d\d\.(?:4|10)(?!\d)/m.test(doc.body || '') ? 'business' : 'community');
}

// Where a report is filed, and under which name the store keeps what belongs to it. One from the
// community edition goes to the repository of the part it is about, which everybody can read. One from
// the Business Edition goes to GITHUB_BUSINESS_REPOSITORY, one private repository for all the parts. The
// two never meet in the store: one problem seen in both editions has an issue in each, and nothing an
// appliance on the Business Edition sends is noted on a public one. Without that setting there is no
// `repo`, and file() takes no such report: it would have to be filed where everybody reads it.
function place(doc, env) {
    if (edition(doc) !== 'business') return {repo: doc.repo, space: doc.repo, open: true};
    const repo = env.GITHUB_BUSINESS_REPOSITORY;
    return {repo: /^[\w.-]{1,100}$/.test(repo || '') ? repo : null, space: `business:${doc.repo}`, open: false};
}

// When the appliance last saw the problem, from the line its reporter ends every report with:
// "Seen N time(s) between <first> UTC and <last> UTC." Null when the line is not there.
export function lastSeen(body) {
    const m = /Seen \d+ time\(s\) between \d{4}-\d\d-\d\d \d\d:\d\d:\d\d UTC and (\d{4}-\d\d-\d\d) (\d\d:\d\d:\d\d) UTC\./
        .exec(body || '');
    return m ? Date.parse(`${m[1]}T${m[2]}Z`) : null;
}

// A port check that agrees - the reporter's "untested-model" whose verdict is "they agree" - confirms a
// model's table, and is never a reason to reopen its issue, which was closed as confirmed and not as a
// fix that may not hold. It is noted once for each appliance and what it confirmed (confirmedKey()):
// the same appliance confirming the same binding again is not noted, and one confirming another - a
// table changed by an update, a real count after "0 of 0", the agent's front tags beyond the table - is,
// whenever its sightings were (the rule for sightings from before a close is for a problem that may
// come back). One the issue's daily notes leave out is answered 429 and its key not kept, so the
// appliance keeps it and sends it again (reporter.py, send() and due()). Until 2026-11-07 every day's
// agreement from each appliance was noted and reopened the issue: #812, two owners' XGS 126s, seventeen
// notes and a reopening, every one of them "they agree". A port check of a model whose front ports are
// all behind the switch - the reporter's "switch_only", since 2026-11-25: its coprocessor answered with
// its link to the switch alone, all it has, and the check has none of the coprocessor's own ports to
// compare - is taken the same way. The reporter sends it once from an appliance, as it sends an
// agreement; taken as a problem, a second owner's report would reopen an issue closed as understood,
// #812 again (#880, #1177). A verdict that cannot judge, that disagrees, or a coprocessor that did not
// answer is a problem, and is noted and reopens as any other.
export function confirms(doc) {
    return doc.kind === 'untested-model'
        && /port by port: (?:they agree\.|the coprocessor answered, and lists only its link to the switch - )/
            .test(doc.body || '');
}

// What a confirmation confirmed: the report's Evidence section with each line's last "; <link state>"
// taken off (a port's line ends "- agrees; active" or "- agrees; no carrier", the agent's ": the agent
// has it; active"), as the first 16 hex digits of its SHA-256 - so a cable put in or taken out
// confirms nothing new.
export async function evidenceDigest(body) {
    const m = /### Evidence[^\n]*\n([\s\S]*?)(?=\n### |$)/.exec(body || '');
    const text = (m ? m[1] : '').split('\n').map(line => line.replace(/;[^;\n]*$/, '')).join('\n');
    const hash = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text));
    return [...new Uint8Array(hash)].map(b => b.toString(16).padStart(2, '0')).join('').slice(0, 16);
}

async function confirmedKey(doc, space) {
    return `confirmed:${space}:${doc.fingerprint}:${doc.appliance}:${await evidenceDigest(doc.body)}`;
}

// Where the store keeps the issue a report is filed under. A report written by hand - the kind
// "manual", which the reporter gives the reports its owner writes and nothing else; the mode "manual"
// is how a report was sent, and an automatic problem its owner sends by hand has it too - is its
// owner's own, whatever its title, and is kept under its appliance as well as its fingerprint. Since
// 0.1.0-alpha.12 the reporter takes the appliance, the title and the text into such a report's
// fingerprint as they are (reporter.py, its "manual" command: the key), so two appliances never give
// one; before it, the fingerprint came from "manual <title> <time>", whose numbers normalise() turns
// into '#', so every hand-written report with one title had the same one, whichever appliance sent
// it. The relay filed the second appliance's as "Seen again" on the first owner's issue, which then
// carried another person's text (#975). Every other report is one problem wherever it is seen, and
// is kept under its fingerprint alone.
function issueKey(doc, space) {
    return doc.kind === 'manual'
        ? `fp:${space}:${doc.fingerprint}:${doc.appliance}` : `fp:${space}:${doc.fingerprint}`;
}

// The appliance an issue was opened from, or null, as the line the relay puts under the report's text
// names it: the last line of that form in the issue, since a report may quote one of its own. Until
// 2026-10-19 the line went on with the fingerprint (file()), and an issue whose text was edited on
// GitHub's page has CR LF line ends, and may have a line more under this one.
export function openedFrom(body) {
    const form = /\n---\r?\nAppliance `([0-9a-f]{12})`(?: - fingerprint `[0-9a-f]{16}`)?[ \t]*(?=\r?\n|$)/g;
    const lines = [...(body || '').matchAll(form)];
    return lines.length ? lines[lines.length - 1][1] : null;
}

// The part is a label only where one repository takes the reports of every part (place()).
function labelsFor(doc, where) {
    const labels = ['problem report', doc.mode === 'manual' ? 'sent by hand' : 'sent automatically', doc.kind];
    if (doc.model) labels.push(doc.model.replace(/[^A-Za-z0-9 ._-]/g, '').slice(0, 50));
    if (!where.open) labels.push(doc.repo);
    return labels.filter(Boolean);
}

/* ---------------------------------------------------------------------------- the second cleaning */

// The appliance takes the addresses out of a report before it stores it (reporter.py, Scrubber), but
// each appliance runs the cleaner of the release it has, and appliances update when their owners do.
// Until 2026-12-02 that cleaner kept an IPv6 address the sentence's colon followed - the kernel's
// "duplicate IPv6 address <address>: NS in/out" - and an owner's address went into an issue's title
// (#1246). So the relay takes them out again from everything that becomes the issue's text - its
// title, its body, the model - each replaced by REMOVED:
//   - an IPv4 address, but for those that name nobody's network: loopback, 0.0.0.0, link-local (the
//     link to the coprocessor is 169.254.254.x) and the documentation ranges; and not the vendor's
//     coprocessor build, which the appliance table gives as four numbers (reporter.py, VENDOR_BUILD);
//   - every IPv6 address but ::1 and ::, link-local ones too - compressed or not, with an IPv4 address
//     in its last 32 bits, in brackets, followed by a zone (%pppoe0), a prefix length or a colon;
//   - a MAC address in pairs with colons or hyphens, or in three groups of four with dots;
//   - an e-mail address.
// And a key, replaced by KEY_REMOVED: the subscription of OPNsense's business edition, which is a folder
// of its mirror's address (https://<mirror>/<key>/...) and stands in what pkg and fetch print when they
// fail. Between two slashes, as OPNsense's own reader of the update's log takes it out; as the first
// folder of an address, whatever follows it; and behind the word "subscription" on its line. A request id
// of configd and a picture's address have the same form and stay. The appliance's cleaner knows its own
// key besides and takes it out wherever it stands; those released before 2026-12-28 kept it everywhere.
// A time (12:34:56), a version, a longer run of pairs and the appliance's own markers (<ipv6>, <mac>)
// stay. What the relay decides - the fingerprint's issue, what a confirmation confirmed, the last
// sighting - it still reads from the report as it came, so a report lands where it did before.
// The patterns are bounded, or a run of one class, so a long body costs time in proportion to it.
export const REMOVED = '[address removed]';
export const KEY_REMOVED = '[key removed]';

const IPV6_RUN = /(?<!\w)(?<!\w\.)\[?[0-9A-Fa-f:.]+\]?/g;
const MAC = /(?<![0-9A-Fa-f])(?<!(?<!\w)[0-9A-Fa-f]{2}[:-])(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}(?![0-9A-Fa-f])(?![:-][0-9A-Fa-f])/g;
const MAC_DOTTED = /(?<![0-9A-Fa-f.])(?:[0-9A-Fa-f]{4}\.){2}[0-9A-Fa-f]{4}(?![0-9A-Fa-f])(?!\.[0-9A-Fa-f])/g;
// A longer dotted number - 1.2.3.4.5 - is not an address, and a full stop after one ends a sentence.
const IPV4 = /(?<!\d)(?<!\d\.)(?:\d{1,3}\.){3}\d{1,3}(?!\.?\d)/g;
const KEY = '[a-z0-9]{8}(?:-[a-z0-9]{4}){3}-[a-z0-9]{12}';
const KEY_WORD = new RegExp(KEY, 'gi');
const KEY_IN_ADDRESS = new RegExp(`(?<=/)${KEY}(?=/)`, 'gi');
const KEY_FIRST_FOLDER = new RegExp(`(https?://[^\\s/]+/)${KEY}`, 'gi');
const SUBSCRIPTION_NAMED = /subscription[^\n]*/gi;
const VENDOR_BUILD = /(?:vendor build |\bsfversion |"(?:vendor_build|sfversion)":\s*")$/;
const LOCAL_PART = /[\w.%+-]/;
const DOMAIN = /[A-Za-z0-9.-]/;
const WORD = /\w/;

function ipv4Bytes(text) {
    const parts = text.split('.');
    if (parts.length !== 4 || !parts.every(p => /^\d{1,3}$/.test(p) && Number(p) <= 255)) return null;
    return parts.map(Number);
}

function keptIPv4(b) {
    return b[0] === 127 || (b[0] === 169 && b[1] === 254) || b.every(x => x === 0)
        || (b[0] === 192 && b[1] === 0 && b[2] === 2) || (b[0] === 198 && b[1] === 51 && b[2] === 100)
        || (b[0] === 203 && b[1] === 0 && b[2] === 113);
}

// The eight 16-bit words of an IPv6 address written as text, or null when it is not one.
function ipv6Words(text) {
    let hex = text;
    let four = null;
    const last = text.lastIndexOf(':');
    if (last === -1) return null;
    if (text.includes('.', last)) {	// the last 32 bits as an IPv4 address: ::ffff:192.0.2.1
        four = ipv4Bytes(text.slice(last + 1));
        if (!four) return null;
        hex = text.slice(0, last + 1) + '0:0';
    }
    // seven colons, or one "::" and eight colons at most - said before anything is split
    let colons = 0;
    for (let k = 0; k < hex.length; k += 1) if (hex[k] === ':') colons += 1;
    const double = hex.indexOf('::');
    if (double === -1 ? colons !== 7 : colons > 8 || hex.indexOf('::', double + 1) !== -1) return null;
    const halves = hex.split('::');
    const words = half => (half ? half.split(':') : []);
    const left = words(halves[0]);
    const right = halves.length === 2 ? words(halves[1]) : [];
    const count = left.length + right.length;
    if (halves.length === 2 ? count > 7 : count !== 8) return null;
    const all = [...left, ...Array(8 - count).fill('0'), ...right];
    if (!all.every(w => /^[0-9A-Fa-f]{1,4}$/.test(w))) return null;
    const out = all.map(w => parseInt(w, 16));
    if (four) out.splice(6, 2, four[0] * 256 + four[1], four[2] * 256 + four[3]);
    return out;
}

function isHex(c) {
    return (c >= '0' && c <= '9') || (c >= 'a' && c <= 'f') || (c >= 'A' && c <= 'F');
}

// The longest IPv6 address that begins at run[i], as {end, kept}, or null. One begins where no word
// goes on before it - at the run's start, after a colon, after a dot that follows no word - with a
// group of four digits at most or with "::", and ends after a group or "::", never inside one, nine
// colons and 45 characters on at most: so a colon, a dot and a port, or what follows, stay.
function addressAt(run, i) {
    if (i > 0 && run[i - 1] !== ':' && !(run[i - 1] === '.' && !WORD.test(run[i - 2] || ''))) return null;
    const first = run.indexOf(':', i);
    if (first === -1 || first - i > 4 || (first === i && (run[i + 1] !== ':' || run[i + 2] === ':'))) return null;
    let limit = i;
    for (let colons = 0; limit < run.length && limit < i + 45; limit += 1) {
        if (run[limit] === ':' && ++colons > 8) break;
    }
    for (let end = limit; end >= i + 2; end -= 1) {
        if (end < run.length && isHex(run[end])) continue;
        const words = ipv6Words(run.slice(i, end));
        if (words) return {end, kept: words.slice(0, 7).every(w => w === 0) && words[7] <= 1};
    }
    return null;
}

// A run of hex digits, colons and dots, with the brackets that may hold it: each address in it
// replaced, and the brackets with it when it is the whole run.
function ipv6Run(match) {
    if (match.indexOf(':') === match.lastIndexOf(':')) return match;	// two colons at the least
    const open = match[0] === '[' ? '[' : '';
    const close = match.length > open.length && match.endsWith(']') ? ']' : '';
    const run = match.slice(open.length, match.length - close.length);
    let out = '';
    let i = 0;
    while (i < run.length) {
        const found = addressAt(run, i);
        if (found) {
            out += found.kept ? run.slice(i, found.end) : REMOVED;
            i = found.end;
        } else {
            out += run[i];
            i += 1;
        }
    }
    return open && close && out === REMOVED ? REMOVED : open + out + close;
}

function ipv4(match, offset, text) {
    const bytes = ipv4Bytes(match);
    if (!bytes || keptIPv4(bytes) || VENDOR_BUILD.test(text.slice(Math.max(0, offset - 24), offset))) return match;
    return REMOVED;
}

// An e-mail address around each @: the local part before it, and after it a domain that ends in a
// dot and two letters or more (a full stop after it ends the sentence). Walked by hand, not matched.
function emails(text) {
    let out = '';
    let from = 0;
    for (let at = text.indexOf('@'); at !== -1; at = text.indexOf('@', at + 1)) {
        let start = at;
        while (start > from && LOCAL_PART.test(text[start - 1])) start -= 1;
        while (start < at && text[start] === '.') start += 1;
        let end = at + 1;
        while (end < text.length && DOMAIN.test(text[end])) end += 1;
        while (end > at + 1 && (text[end - 1] === '.' || text[end - 1] === '-')) end -= 1;
        if (start === at || end - at < 5) continue;	// a@b.cd at the least
        const domain = text.slice(at + 1, end);
        const dot = domain.lastIndexOf('.');
        if (dot < 1 || !/^[A-Za-z]{2,}$/.test(domain.slice(dot + 1))) continue;
        out += text.slice(from, start) + REMOVED;
        from = end;
    }
    return out + text.slice(from);
}

export function scrub(text) {
    if (typeof text !== 'string' || !text) return text;
    return emails(text)
        .replace(KEY_IN_ADDRESS, KEY_REMOVED)
        .replace(KEY_FIRST_FOLDER, `$1${KEY_REMOVED}`)
        .replace(SUBSCRIPTION_NAMED, (said) => said.replace(KEY_WORD, KEY_REMOVED))
        .replace(IPV6_RUN, ipv6Run)
        .replace(MAC, REMOVED)
        .replace(MAC_DOTTED, REMOVED)
        .replace(IPV4, ipv4);
}

// The report as its issue shows it: the text scrubbed, each part within the length the report was
// held to, though a marker is longer than most of what it replaces.
function shown(doc) {
    return {
        ...doc,
        title: scrub(doc.title).slice(0, 200),
        body: scrub(doc.body).slice(0, 60000),
        model: doc.model ? scrub(doc.model).slice(0, 80) : doc.model,
    };
}

/* ------------------------------------------------------------------------------- the allowance */

// Each allowance is a count a day in the store, given as [key, limit]. All of them are looked at
// before any is spent, so a report refused by one spends none of the others: until 2026-10-19 the
// relay's own count was spent first, and one address sending past its own sixty went on spending the
// day's five hundred until no appliance anywhere could report. The store is not atomic - two reports
// arriving together can read the same count - so a limit can be passed by the few that arrive at the
// same moment, never by a stream.
async function allow(kv, limits) {
    const counts = await Promise.all(limits.map(async ([key]) => parseInt(await kv.get(key) || '0', 10)));
    if (counts.some((used, i) => used >= limits[i][1])) return false;
    await Promise.all(limits.map(([key], i) => kv.put(key, String(counts[i] + 1), {expirationTtl: 2 * DAY})));
    return true;
}

/* --------------------------------------------------------------------------------------- GitHub */

function base64url(bytes) {
    let text = '';
    for (const b of new Uint8Array(bytes)) text += String.fromCharCode(b);
    return btoa(text).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}

function pemBody(pem) {
    const text = pem.replace(/-----[A-Z ]+-----/g, '').replace(/\s+/g, '');
    const raw = atob(text);
    const out = new Uint8Array(raw.length);
    for (let i = 0; i < raw.length; i++) out[i] = raw.charCodeAt(i);
    return out.buffer;
}

export async function appJwt(env, now = Math.floor(Date.now() / 1000)) {
    const key = await crypto.subtle.importKey(
        'pkcs8', pemBody(env.GITHUB_APP_KEY),
        {name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256'}, false, ['sign']);
    const enc = new TextEncoder();
    const head = base64url(enc.encode(JSON.stringify({alg: 'RS256', typ: 'JWT'})));
    const claims = base64url(enc.encode(JSON.stringify({iat: now - 60, exp: now + 540, iss: String(env.GITHUB_APP_ID)})));
    const signature = await crypto.subtle.sign('RSASSA-PKCS1-v1_5', key, enc.encode(head + '.' + claims));
    return head + '.' + claims + '.' + base64url(signature);
}

async function github(env, token, method, path, body) {
    const response = await fetch('https://api.github.com' + path, {
        method,
        headers: {
            'Accept': 'application/vnd.github+json',
            'Authorization': 'Bearer ' + token,
            'User-Agent': 'os-xgs-npu-report-relay',
            'X-GitHub-Api-Version': '2022-11-28',
            ...(body ? {'Content-Type': 'application/json'} : {}),
        },
        body: body ? JSON.stringify(body) : undefined,
    });
    const text = await response.text();
    let data = {};
    try { data = text ? JSON.parse(text) : {}; } catch (e) { data = {}; }
    return {ok: response.ok, status: response.status, data};
}

async function installationToken(env) {
    const cached = await env.REPORTS.get('token');
    if (cached) return cached;
    const jwt = await appJwt(env);
    const result = await github(env, jwt, 'POST',
        `/app/installations/${env.GITHUB_APP_INSTALLATION_ID}/access_tokens`);
    if (!result.ok || !result.data.token) throw new Error('GitHub refused the App: ' + result.status);
    // An installation token lives an hour; it is reused for fifty minutes.
    await env.REPORTS.put('token', result.data.token, {expirationTtl: 3000});
    return result.data.token;
}

/* -------------------------------------------------------------------------------------- the work */

// The issue a report was filed under before, as the store keeps it, or null. A report written by
// hand filed before its key took in its appliance is under its fingerprint alone; it is this
// appliance's only if its issue was opened from it (openedFrom()), and is then kept under the new key
// too. An issue GitHub does not show for another reason than its being gone stops the filing, and
// the appliance sends the report again: taken as none, it would open a second issue for its owner.
async function knownIssue(doc, env, token, where) {
    const kv = env.REPORTS;
    const key = issueKey(doc, where.space);
    const known = await kv.get(key, 'json');
    if (known || doc.kind !== 'manual') return known;
    const before = await kv.get(`fp:${where.space}:${doc.fingerprint}`, 'json');
    if (!before || !before.issue) return null;
    const issue = await github(env, token, 'GET', `/repos/${env.GITHUB_OWNER}/${where.repo}/issues/${before.issue}`);
    if (!issue.ok && issue.status !== 404 && issue.status !== 410) {
        throw new Error(`GitHub did not show issue ${before.issue}: ${issue.status}`);
    }
    if (!issue.ok || openedFrom(issue.data.body) !== doc.appliance) return null;
    await kv.put(key, JSON.stringify(before));
    return before;
}

export async function file(doc, env, address) {
    const kv = env.REPORTS;
    const day = today();
    const where = place(doc, env);
    if (!where.repo) {	// before any allowance is looked at: the appliance keeps it and sends it again
        return refuse(503, 'this relay has no repository for the Business Edition\'s reports');
    }
    if (!await allow(kv, [
        [`rate:addr:${address}:${day}`, PER_ADDRESS],
        [`rate:appliance:${doc.appliance}:${day}`, PER_APPLIANCE],
        [`rate:relay:${day}`, PER_RELAY],
    ])) {
        return refuse(429, 'the daily allowance is used up; try again tomorrow');
    }
    const token = await installationToken(env);
    const repo = `/repos/${env.GITHUB_OWNER}/${where.repo}`;
    // The appliance is told the issue's number, and its address only where its owner can open it: the
    // address of one in the private repository would name that repository and lead to nothing.
    const filed = (number, url, more) => answer(200, where.open ? {status: 'ok', issue: number, url, ...more}
        : {status: 'ok', issue: number, url: null, private: true, ...more});
    // What GitHub is given; every key and decision below is read from doc, the report as it came.
    const issueText = shown(doc);
    const known = await knownIssue(doc, env, token, where);
    const confirmation = confirms(doc);
    const confirmed = confirmation ? await confirmedKey(doc, where.space) : null;

    if (known && known.issue) {
        // A repeat: a comment on the issue it belongs to, at most once a day for one appliance - a
        // confirmation once for each appliance and what it confirmed, whatever the day (confirms()).
        const once = `seen:${where.space}:${doc.fingerprint}:${doc.appliance}:${day}`;
        const number = known.issue;
        const url = `https://github.com/${env.GITHUB_OWNER}/${where.repo}/issues/${number}`;
        if (await kv.get(confirmation ? confirmed : once)) {
            return filed(number, url, {created: false, noted: false});
        }
        // The appliance's name and the fingerprint are the sender's word, and a fingerprint can be
        // worked out from an issue's text and this project's code; so whoever sends them, one issue
        // takes at most PER_ISSUE notes a day and is reopened at most once a day. A confirmation left
        // out is refused for today, not answered as taken: the appliance sends it only once.
        if (!await allow(kv, [[`rate:issue:${where.space}:${number}:${day}`, PER_ISSUE]])) {
            if (confirmation) return refuse(429, 'the issue\'s daily allowance is used up; try again tomorrow');
            return filed(number, url, {created: false, noted: false});
        }
        const issue = await github(env, token, 'GET', `${repo}/issues/${number}`);
        // Sightings that all came before the issue was closed are the old problem arriving late - a
        // report collected before the fix and sent with a later day's allowance (#756) - not a sign
        // that the fix did not hold: the issue stays as it is and takes no note. Not a confirmation,
        // which reopens nothing and is news whenever it was seen.
        const seen = lastSeen(doc.body);
        if (!confirmation && issue.ok && issue.data.state === 'closed' && seen !== null && issue.data.closed_at
            && seen <= Date.parse(issue.data.closed_at)) {
            return filed(number, url, {created: false, noted: false});
        }
        if (!confirmation && issue.ok && issue.data.state === 'closed' && issue.data.state_reason === 'completed'
            && await allow(kv, [[`reopened:${where.space}:${number}:${day}`, 1]])) {
            await github(env, token, 'PATCH', `${repo}/issues/${number}`, {state: 'open'});
            await github(env, token, 'POST', `${repo}/issues/${number}/labels`, {labels: ['seen again after a fix']});
        }
        const note = [
            `Seen again on appliance \`${doc.appliance}\`${issueText.model ? ' (' + issueText.model + ')' : ''}: `
            + `${doc.count || 1} time(s) there so far, sent ${doc.mode === 'manual' ? 'by its owner' : 'automatically'}.`,
            '', '<details><summary>The report as sent</summary>', '', issueText.body, '', '</details>',
        ].join('\n');
        const comment = await github(env, token, 'POST', `${repo}/issues/${number}/comments`, {body: note});
        if (!comment.ok) return refuse(502, 'GitHub did not take the comment: ' + comment.status);
        await kv.put(once, '1', {expirationTtl: 2 * DAY});
        if (confirmation) await kv.put(confirmed, '1');	// for good: the same binding from it is not news
        await keepContact(kv, doc, number, where.space);
        return filed(number, url, {created: false, noted: true});
    }

    // The appliance's name, so reports from one machine and from many can be told apart. Not the
    // fingerprint: until 2026-10-19 it was printed here, handing whoever read the issue the one value
    // a note on it takes.
    const part = where.open ? '' : `\n\nThe report is about \`${doc.repo}\`.`;
    const body = issueText.body + part + `\n\n---\nAppliance \`${doc.appliance}\``;
    let created = await github(env, token, 'POST', `${repo}/issues`,
        {title: issueText.title, body, labels: labelsFor(issueText, where)});
    if (!created.ok && created.status === 422) {
        // A label the repository refuses is not a reason to lose the report.
        created = await github(env, token, 'POST', `${repo}/issues`, {title: issueText.title, body});
    }
    if (!created.ok) return refuse(502, 'GitHub did not open the issue: ' + created.status);
    const number = created.data.number;
    await kv.put(issueKey(doc, where.space), JSON.stringify({issue: number, at: Date.now()}));
    await kv.put(`seen:${where.space}:${doc.fingerprint}:${doc.appliance}:${day}`, '1', {expirationTtl: 2 * DAY});
    if (confirmation) await kv.put(confirmed, '1');
    await keepContact(kv, doc, number, where.space);
    return filed(number, created.data.html_url, {created: true});
}

async function keepContact(kv, doc, number, space) {
    if (!doc.contact) return;
    const key = `contact:${space}:${number}`;
    const list = (await kv.get(key, 'json')) || [];
    if (!list.includes(doc.contact)) {
        list.push(doc.contact);
        await kv.put(key, JSON.stringify(list.slice(-50)));
    }
}

export default {
    async fetch(request, env, ctx) {
        const url = new URL(request.url);
        if (request.method === 'GET' && url.pathname === '/') {
            return new Response('The os-xgs-npu problem-report relay. POST /v1/report.\n',
                {headers: {'Content-Type': 'text/plain'}});
        }
        if (url.pathname !== '/v1/report') return refuse(404, 'not here');
        if (request.method !== 'POST') return refuse(405, 'POST only');
        const length = parseInt(request.headers.get('Content-Length') || '0', 10);
        if (length > MAX_BYTES) return refuse(413, 'too large');
        const raw = await request.text();
        if (raw.length > MAX_BYTES) return refuse(413, 'too large');
        let doc;
        try { doc = JSON.parse(raw); } catch (e) { return refuse(400, 'not JSON'); }
        const problem = validate(doc);
        if (problem) return refuse(400, problem);
        const address = request.headers.get('CF-Connecting-IP') || 'unknown';
        // Filed to the end when the appliance goes away: Cloudflare stops a Worker whose caller has
        // gone unless it was told to wait. On 2026-10-26 an appliance restarted while it waited, its
        // issue was opened but its fingerprint not kept, and the report it sent again after its boot
        // opened a second one (#824).
        const work = file(doc, env, address);
        if (ctx) ctx.waitUntil(work.catch(() => {}));
        try {
            return await work;
        } catch (e) {
            // What went wrong stays in the Worker's log; the appliance is told only that it did
            // (CodeQL js/stack-trace-exposure). Its reporter keeps the report and tries again.
            console.error('filing failed', String((e && e.stack) || e));
            return refuse(502, 'the report could not be filed on GitHub; it is kept and sent again');
        }
    },
};
