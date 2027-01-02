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
 * The relay against a GitHub that is a function and a KV that is a Map: node relay/test.mjs
 *
 * Regression tests for: #520
 */

import assert from 'node:assert/strict';
import {generateKeyPairSync, createVerify} from 'node:crypto';
import {readFileSync} from 'node:fs';
import worker, {validate, appJwt, scrub, REMOVED, KEY_REMOVED, evidenceDigest, edition} from './worker.js';

const {privateKey, publicKey} = generateKeyPairSync('rsa', {
    modulusLength: 2048,
    privateKeyEncoding: {type: 'pkcs8', format: 'pem'},
    publicKeyEncoding: {type: 'spki', format: 'pem'},
});

class KV {
    constructor() { this.map = new Map(); }
    async get(key, type) {
        const value = this.map.has(key) ? this.map.get(key) : null;
        return type === 'json' && value != null ? JSON.parse(value) : value;
    }
    async put(key, value) { this.map.set(key, value); }
}

function environment() {
    return {
        REPORTS: new KV(), GITHUB_OWNER: 'AbdelmonemAwad', GITHUB_APP_ID: '12345',
        GITHUB_APP_INSTALLATION_ID: '678', GITHUB_APP_KEY: privateKey,
    };
}

// `gone`: what it answers for an issue it does not have - 404, or 410 for one that was deleted
const github = {issues: new Map(), comments: [], calls: [], refuseLabels: false, failGet: false, gone: 404};
globalThis.fetch = async (url, init) => {
    const path = new URL(url).pathname;
    const body = init.body ? JSON.parse(init.body) : null;
    github.calls.push(`${init.method} ${path}`);
    const reply = (status, data) => new Response(JSON.stringify(data), {status});
    if (path === '/app/installations/678/access_tokens') {
        const jwt = init.headers.Authorization.replace('Bearer ', '');
        const [head, claims, signature] = jwt.split('.');
        const verify = createVerify('RSA-SHA256');
        verify.update(head + '.' + claims);
        assert.ok(verify.verify(publicKey, Buffer.from(signature, 'base64url')), 'the JWT is signed by the App key');
        assert.equal(JSON.parse(Buffer.from(claims, 'base64url')).iss, '12345');
        return reply(201, {token: 'ghs_installation'});
    }
    assert.equal(init.headers.Authorization, 'Bearer ghs_installation');
    let match = path.match(/^\/repos\/AbdelmonemAwad\/([\w-]+)\/issues$/);
    if (match && init.method === 'POST') {
        if (body.labels && github.refuseLabels) return reply(422, {message: 'Validation Failed'});
        const number = github.issues.size + 1;
        github.issues.set(number, {repo: match[1], ...body, state: 'open', state_reason: null});
        return reply(201, {number, html_url: `https://github.com/AbdelmonemAwad/${match[1]}/issues/${number}`});
    }
    match = path.match(/\/issues\/(\d+)$/);
    if (match && init.method === 'GET' && github.failGet) return reply(502, {message: 'Server Error'});
    if (match && init.method === 'GET') {
        const issue = github.issues.get(Number(match[1]));
        return issue ? reply(200, issue) : reply(github.gone, {message: 'gone'});
    }
    if (match && init.method === 'PATCH') {
        Object.assign(github.issues.get(Number(match[1])), body);
        return reply(200, {});
    }
    match = path.match(/\/issues\/(\d+)\/comments$/);
    if (match) { github.comments.push({issue: Number(match[1]), ...body}); return reply(201, {}); }
    if (/\/labels$/.test(path)) return reply(200, []);
    return reply(404, {});
};

function report(extra = {}) {
    return {
        schema: 1, owner: 'AbdelmonemAwad', repo: 'os-xgs-npu', fingerprint: '0123456789abcdef',
        kind: 'driver', title: '[driver] octep0: giu: timed out', body: '### What happened\n\ntext',
        appliance: 'a1b2c3d4e5f6', model: 'Sophos XGS 3300r1', count: 1, mode: 'automatic',
        contact: 'owner@example.org', ...extra,
    };
}

async function post(env, doc, address = '198.51.100.7') {
    const request = new Request('https://reports.example/v1/report', {
        method: 'POST', body: JSON.stringify(doc),
        headers: {'Content-Type': 'application/json', 'CF-Connecting-IP': address},
    });
    const response = await worker.fetch(request, env);
    return {status: response.status, data: await response.json()};
}

let passed = 0;
async function test(name, fn) {
    await fn();
    passed += 1;
    console.log('ok -', name);
}

await test('a report is validated', async () => {
    assert.equal(validate(report()), null);
    assert.match(validate(report({repo: 'someone-else'})), /repositories/);
    assert.match(validate(report({fingerprint: 'XYZ'})), /fingerprint/);
    assert.match(validate(report({contact: 'not an address'})), /contact/);
    assert.match(validate(report({body: 'x'.repeat(60001)})), /body/);
});

await test('the App signs its JWT with its own key', async () => {
    const jwt = await appJwt(environment(), 1000000);
    assert.equal(jwt.split('.').length, 3);
});

await test('a new fingerprint opens an issue, labelled, contact kept out of it', async () => {
    const env = environment();
    const {status, data} = await post(env, report());
    assert.equal(status, 200);
    assert.equal(data.created, true);
    const issue = github.issues.get(data.issue);
    assert.equal(issue.repo, 'os-xgs-npu');
    assert.ok(issue.labels.includes('problem report'));
    assert.ok(issue.labels.includes('sent automatically'));
    assert.ok(!issue.body.includes('owner@example.org'));
    assert.ok(issue.body.includes('a1b2c3d4e5f6'));
    assert.ok(!issue.body.includes('0123456789abcdef'), 'the fingerprint stays out of the issue');
    assert.deepEqual(await env.REPORTS.get(`contact:os-xgs-npu:${data.issue}`, 'json'), ['owner@example.org']);

    // the same problem again: a comment, once a day for one appliance
    const again = await post(env, report({count: 3}));
    assert.equal(again.data.created, false);
    assert.equal(again.data.noted, false);	// the same appliance, the same day: already noted
    const other = await post(env, report({appliance: '0f0f0f0f0f0f', count: 1}));
    assert.equal(other.data.noted, true);
    assert.equal(other.data.issue, data.issue);
    assert.equal(github.comments.length, 1);
    assert.match(github.comments[0].body, /0f0f0f0f0f0f/);

    // closed as done, seen again: reopened
    github.issues.get(data.issue).state = 'closed';
    github.issues.get(data.issue).state_reason = 'completed';
    const third = await post(env, report({appliance: '111111111111'}));
    assert.equal(third.data.noted, true);
    assert.equal(github.issues.get(data.issue).state, 'open');
});

await test('sightings from before an issue was closed leave it closed', async () => {
    const env = environment();
    const seen = (first, last) => `### What happened\n\ntext\n\nSeen 13 time(s) between ${first} UTC and ${last} UTC.`
        + ' Sent automatically by the problem reporter of os-xgs-npu.';
    const doc = report({fingerprint: '0000000000000756'});
    const {data} = await post(env, doc);
    const issue = github.issues.get(data.issue);
    Object.assign(issue, {state: 'closed', state_reason: 'completed', closed_at: '2026-10-25T08:48:12Z'});
    const comments = github.comments.length;

    // all thirteen before the close, sent at the next midnight: no reopening, no note (#756)
    const late = await post(env, {...doc, appliance: '222222222222', body: seen('2026-10-25 00:12:31', '2026-10-25 01:18:05')});
    assert.equal(late.data.noted, false);
    assert.equal(issue.state, 'closed');
    assert.equal(github.comments.length, comments);

    // one after the close: reopened, as before
    const after = await post(env, {...doc, appliance: '333333333333', body: seen('2026-10-25 00:12:31', '2026-10-26 15:08:42')});
    assert.equal(after.data.noted, true);
    assert.equal(issue.state, 'open');
    assert.equal(github.comments.length, comments + 1);
});

// A port check's report as the reporter builds it: its verdict, its evidence, and the line it ends with.
const portCheck = (appliance, verdict, {bound = 'oxp1', link = 'active', extra = '', seen = '2026-11-07 09:00:00'} = {}) => report({
    fingerprint: verdict === 'they agree' ? '0000000000000812' : '0000000000000657', kind: 'untested-model',
    appliance, model: 'Sophos XGS 126r1',
    title: '[untested-model] XGS 126 (AMDA0201-0001): added untested - its ports as its coprocessor reports them',
    body: '### What happened\n\nThis model was added from the vendor\'s board files without being tested: '
        + 'there is no such appliance here. This holds its driver\'s port table against what its '
        + `coprocessor reports, port by port: ${verdict}.\n\n`
        + '### Evidence\n\n```text\nXGS 126 (AMDA0201-0001), ARMADA\n'
        + `coprocessor port 1 (eth1, mac = 00:00:00:00:00:01): the board says Port1; the driver bound ${bound} (Port1) there - agrees; ${link}\n`
        + extra
        + '1 of 1 of the coprocessor\'s own front ports as the board says\n```\n\n'
        + '### The appliance\n\n| Model | XGS 126 |\n\n'
        + `Seen 1 time(s) between ${seen} UTC and ${seen} UTC. Sent automatically by the problem reporter of os-xgs-npu.`,
});
const nextDay = env => {	// the once-a-day keys gone, as the next day finds them
    for (const key of [...env.REPORTS.map.keys()]) {
        if (key.startsWith('seen:') || key.startsWith('reopened:') || key.startsWith('rate:')) env.REPORTS.map.delete(key);
    }
};
const confirmedKeys = env => [...env.REPORTS.map.keys()].filter(k => k.startsWith('confirmed:'));

await test('a port check that agrees is noted once for each appliance and binding, and never reopens (#812)', async () => {
    const env = environment();
    const {data} = await post(env, portCheck('f9de0af37e10', 'they agree'));
    const issue = github.issues.get(data.issue);
    const notes = () => github.comments.filter(c => c.issue === data.issue).length;
    Object.assign(issue, {state: 'closed', state_reason: 'completed'});

    // another owner's appliance agrees: noted, and the issue stays closed
    const other = await post(env, portCheck('2d1696cff16e', 'they agree'));
    assert.equal(other.data.noted, true);
    assert.equal(issue.state, 'closed');
    assert.equal(notes(), 1);

    // both again, the next day and the one after, a cable taken out on one: nothing more, still closed
    for (let i = 0; i < 2; i++) {
        nextDay(env);
        assert.equal((await post(env, portCheck('f9de0af37e10', 'they agree', {link: 'no carrier'}))).data.noted, false);
        assert.equal((await post(env, portCheck('2d1696cff16e', 'they agree'))).data.noted, false);
    }
    assert.equal(issue.state, 'closed');
    assert.equal(notes(), 1);

    // a third appliance's agreement is news once
    assert.equal((await post(env, portCheck('333333333333', 'they agree'))).data.noted, true);
    assert.equal(issue.state, 'closed');
    assert.equal(notes(), 2);

    // a port check that could not read the coprocessor is a problem: noted, and it reopens, as before
    const unread = await post(env, portCheck('f9de0af37e10', 'the coprocessor did not answer.'));
    const problem = github.issues.get(unread.data.issue);
    Object.assign(problem, {state: 'closed', state_reason: 'completed'});
    nextDay(env);
    const again = await post(env, portCheck('2d1696cff16e', 'the coprocessor did not answer.'));
    assert.equal(again.data.noted, true);
    assert.equal(problem.state, 'open');
});

// A port check of a model whose front ports are all behind the switch, as the reporter builds it since
// 2026-11-25 ("switch_only"): its coprocessor answered with its link to the switch alone, all it has.
const switchOnly = (appliance, seen = '2026-11-25 09:00:00') => report({
    fingerprint: '0000000000001177', kind: 'untested-model', appliance, model: 'Sophos XGS 107r1',
    title: '[untested-model] XGS 107 (AMDA0200-0003): added untested - its coprocessor answers, and its front '
        + 'ports are all behind the switch',
    body: '### What happened\n\nThis model was added from the vendor\'s board files without being tested: '
        + 'there is no such appliance here. This holds its driver\'s port table against what its '
        + 'coprocessor reports, port by port: the coprocessor answered, and lists only its link to the switch '
        + '- every front port of this model is behind the switch, which this check does not compare.\n\n'
        + '### Evidence\n\n```text\nXGS 107 (AMDA0200-0003), ARMADA: added from the vendor\'s files, untested\n'
        + 'coprocessor port 0 (eth0, CP0 eth0 = 0:0): the link to the switch\n'
        + 'the coprocessor answered, and its network agent lists only its link to the switch (num_of_ports 1): '
        + 'every front port of this model is behind the switch, and this check compares only the coprocessor\'s own\n'
        + '```\n\n### The appliance\n\n| Model | XGS 107 |\n\n'
        + `Seen 1 time(s) between ${seen} UTC and ${seen} UTC. Sent automatically by the problem reporter of os-xgs-npu.`,
});

await test('a port check behind the switch is noted once for each appliance, and never reopens (#880, #1177)', async () => {
    const {confirms} = await import('./worker.js');
    const env = environment();
    const {data} = await post(env, switchOnly('444444444444'));
    const issue = github.issues.get(data.issue);
    const notes = () => github.comments.filter(c => c.issue === data.issue).length;
    // closed as understood, the way GitHub closes by default: as completed
    Object.assign(issue, {state: 'closed', state_reason: 'completed', closed_at: '2026-11-25T12:00:00Z'});

    // a second owner's appliance says it after the close: noted, and the issue stays closed
    nextDay(env);
    const other = await post(env, switchOnly('555555555555', '2026-11-26 09:00:00'));
    assert.equal(other.data.noted, true);
    assert.equal(issue.state, 'closed');
    assert.equal(notes(), 1);

    // both again on the days after: nothing more, still closed, and never labelled as seen after a fix
    for (const day of ['2026-11-27 09:00:00', '2026-11-28 09:00:00']) {
        nextDay(env);
        assert.equal((await post(env, switchOnly('444444444444', day))).data.noted, false);
        assert.equal((await post(env, switchOnly('555555555555', day))).data.noted, false);
    }
    assert.equal(issue.state, 'closed');
    assert.equal(notes(), 1);
    assert.ok(!github.calls.includes(`POST /repos/AbdelmonemAwad/os-xgs-npu/issues/${data.issue}/labels`));

    // the same model's coprocessor not answering, or an answer without a front port on a model that has
    // some on the coprocessor's own MACs, is a problem as before
    const said = verdict => ({kind: 'untested-model', body: `coprocessor reports, port by port: ${verdict}.`});
    assert.equal(confirms(said('the coprocessor did not answer')), false);
    assert.equal(confirms(said('the coprocessor answered, and its list of ports has no front port')), false);
    assert.equal(confirms(said('the coprocessor answered, but its answer was cut short')), false);
    assert.equal(confirms(said('they agree')), true);
});

await test('an appliance confirming another binding is noted again, and the issue stays closed', async () => {
    const env = environment();
    const {data} = await post(env, portCheck('f9de0af37e10', 'they agree'));
    const issue = github.issues.get(data.issue);
    Object.assign(issue, {state: 'closed', state_reason: 'completed'});
    const notes = () => github.comments.filter(c => c.issue === data.issue).length;
    nextDay(env);
    // an update bound the port elsewhere: another table confirmed, from the same appliance
    assert.equal((await post(env, portCheck('f9de0af37e10', 'they agree', {bound: 'oxp2'}))).data.noted, true);
    assert.equal(notes(), 1);
    // the same day, the agent's front tags beyond the table: news too, the day's note notwithstanding
    const extra = 'front tags the agent has and the table does not (an expansion module\'s, or the table is short): 0x0105\n';
    assert.equal((await post(env, portCheck('f9de0af37e10', 'they agree', {bound: 'oxp2', extra}))).data.noted, true);
    // and the binding seen before, its link changed: not
    assert.equal((await post(env, portCheck('f9de0af37e10', 'they agree', {bound: 'oxp2', link: 'no carrier'}))).data.noted, false);
    assert.equal(notes(), 2);
    assert.equal(issue.state, 'closed');
    assert.equal(confirmedKeys(env).length, 3);
});

await test('a confirmation the issue\'s daily notes leave out is refused for today and noted later', async () => {
    const env = environment();
    const {data} = await post(env, portCheck('f9de0af37e10', 'they agree'));
    const notes = () => github.comments.filter(c => c.issue === data.issue).length;
    const keys = confirmedKeys(env).length;
    await env.REPORTS.put(`rate:issue:os-xgs-npu:${data.issue}:${new Date().toISOString().slice(0, 10)}`, '10');
    const late = await post(env, portCheck('2d1696cff16e', 'they agree'));
    assert.equal(late.status, 429);
    assert.equal(late.data.status, 'failed');
    assert.equal(confirmedKeys(env).length, keys, 'no key kept for a confirmation not noted');
    assert.equal(notes(), 0);
    nextDay(env);
    assert.equal((await post(env, portCheck('2d1696cff16e', 'they agree'))).data.noted, true);
    assert.equal(notes(), 1);
});

await test('a confirmation seen before the issue was closed is noted from a new appliance, and reopens nothing', async () => {
    const env = environment();
    const {data} = await post(env, portCheck('f9de0af37e10', 'they agree'));
    const issue = github.issues.get(data.issue);
    Object.assign(issue, {state: 'closed', state_reason: 'completed', closed_at: '2026-11-07T12:00:00Z'});
    const early = await post(env, portCheck('2d1696cff16e', 'they agree', {seen: '2026-11-07 08:00:00'}));
    assert.equal(early.data.noted, true);
    assert.equal(issue.state, 'closed');
    assert.equal(github.comments.filter(c => c.issue === data.issue).length, 1);
});

await test('the last sighting is read from the line every report ends with', async () => {
    const {lastSeen} = await import('./worker.js');
    assert.equal(lastSeen('Seen 1 time(s) between 2026-10-27 08:30:02 UTC and 2026-10-27 08:30:02 UTC. Sent'),
        Date.parse('2026-10-27T08:30:02Z'));
    assert.equal(lastSeen('### What happened\n\nno such line'), null);
});

await test('a label the repository refuses does not lose the report', async () => {
    const env = environment();
    github.refuseLabels = true;
    const {data} = await post(env, report({fingerprint: 'fedcba9876543210', repo: 'os-fanctl'}));
    github.refuseLabels = false;
    assert.equal(data.created, true);
    assert.equal(github.issues.get(data.issue).labels, undefined);
});

await test('the filing is handed to waitUntil, so a caller that goes does not stop it (#824)', async () => {
    const env = environment();
    const waited = [];
    const request = new Request('https://reports.example/v1/report', {
        method: 'POST', body: JSON.stringify(report({fingerprint: '00000000000c0824'})),
        headers: {'Content-Type': 'application/json', 'CF-Connecting-IP': '198.51.100.8'},
    });
    const response = await worker.fetch(request, env, {waitUntil: (p) => waited.push(p)});
    assert.equal(waited.length, 1);
    await Promise.all(waited);
    const {issue} = await response.json();
    assert.deepEqual(await env.REPORTS.get('fp:os-xgs-npu:00000000000c0824', 'json').then((k) => k.issue), issue);
});

await test('the allowance holds per appliance', async () => {
    const env = environment();
    let last;
    for (let i = 0; i < 21; i++) {
        last = await post(env, report({fingerprint: (i + 4096).toString(16).padStart(16, '0')}));
    }
    assert.equal(last.status, 429);
});

await test('one address past its own allowance spends nothing of the relay\'s', async () => {
    const env = environment();
    const day = new Date().toISOString().slice(0, 10);
    let last;
    for (let i = 0; i < 70; i++) {
        last = await post(env, report({
            fingerprint: (i + 8192).toString(16).padStart(16, '0'),
            appliance: (i + 4096).toString(16).padStart(12, '0'),
        }), '203.0.113.9');
    }
    assert.equal(last.status, 429);
    assert.equal(await env.REPORTS.get(`rate:relay:${day}`), '60');
    // and another address still reports
    const other = await post(env, report({fingerprint: 'aaaaaaaaaaaaaaaa', appliance: 'bbbbbbbbbbbb'}), '203.0.113.10');
    assert.equal(other.status, 200);
});

await test('an issue takes ten notes a day in all, and is reopened once a day', async () => {
    const env = environment();
    const fp = 'cccccccccccccccc';
    const {data} = await post(env, report({fingerprint: fp}));
    const notes = () => github.comments.filter(c => c.issue === data.issue).length;
    const close = () => Object.assign(github.issues.get(data.issue), {state: 'closed', state_reason: 'completed'});
    close();
    await post(env, report({fingerprint: fp, appliance: '000000000001'}));
    assert.equal(github.issues.get(data.issue).state, 'open');
    close();
    await post(env, report({fingerprint: fp, appliance: '000000000002'}));
    assert.equal(github.issues.get(data.issue).state, 'closed', 'not reopened twice in a day');
    for (let i = 3; i < 20; i++) {
        await post(env, report({fingerprint: fp, appliance: i.toString(16).padStart(12, '0')}),
            `198.51.100.${i}`);
    }
    assert.equal(notes(), 10);
});

/* ------------------------------------------------------- a report written by hand is its own (#975) */

// A report written by hand as the reporter sends it; its fingerprint as one before 0.1.0-alpha.12 gave
// every such report with this title, from any appliance.
const byHand = (extra) => report({kind: 'manual', mode: 'manual', title: '[manual] question',
    fingerprint: '9999999999999975', body: '### What happened\n\nthe first owner', ...extra});

await test('a report written by hand from another appliance opens its own issue, whatever its fingerprint (#975)', async () => {
    const {openedFrom} = await import('./worker.js');
    const env = environment();
    const notesOn = (issue) => github.comments.filter(c => c.issue === issue);
    const first = await post(env, byHand());
    assert.equal(first.data.created, true);
    assert.equal(openedFrom(github.issues.get(first.data.issue).body), 'a1b2c3d4e5f6');

    // another owner, the same title and so the same fingerprint: an issue of its own, and nothing of
    // theirs on the first owner's
    const other = await post(env, byHand({appliance: '0e0e0e0e0e0e', body: '### What happened\n\nanother owner',
        contact: 'other@example.org'}), '203.0.113.30');
    assert.equal(other.data.created, true);
    assert.notEqual(other.data.issue, first.data.issue);
    assert.equal(notesOn(first.data.issue).length, 0);
    assert.match(github.issues.get(other.data.issue).body, /another owner/);
    assert.deepEqual(await env.REPORTS.get(`contact:os-xgs-npu:${first.data.issue}`, 'json'), ['owner@example.org']);

    // each appliance's report sent again, the next day: noted on its own issue, as before
    nextDay(env);
    const again = await post(env, byHand({count: 2}));
    assert.deepEqual([again.data.issue, again.data.created, again.data.noted], [first.data.issue, false, true]);
    const theirs = await post(env, byHand({appliance: '0e0e0e0e0e0e', count: 2}), '203.0.113.30');
    assert.deepEqual([theirs.data.issue, theirs.data.noted], [other.data.issue, true]);
    assert.equal(notesOn(first.data.issue).length, 1);
    assert.match(notesOn(first.data.issue)[0].body, /^Seen again on appliance `a1b2c3d4e5f6`/);
    assert.equal(notesOn(other.data.issue).length, 1);

    // an automatic problem is one wherever it is seen, its owner's Send too (mode "manual", not kind)
    const auto = await post(env, report({fingerprint: '0000000000097501'}));
    const sent = await post(env, report({fingerprint: '0000000000097501', appliance: '0e0e0e0e0e0e', mode: 'manual'}),
        '203.0.113.30');
    assert.deepEqual([sent.data.issue, sent.data.created, sent.data.noted], [auto.data.issue, false, true]);
});

await test('a report written by hand filed before stays its own appliance\'s, and no other\'s (#975)', async () => {
    const env = environment();
    // as the relay before this kept it: an issue opened from a1b2c3d4e5f6, under the fingerprint alone
    const number = github.issues.size + 1;
    github.issues.set(number, {repo: 'os-xgs-npu', title: '[manual] question', state: 'open', state_reason: null,
        body: '### What happened\n\nthe first owner\n\n---\nAppliance `a1b2c3d4e5f6`'});
    await env.REPORTS.put('fp:os-xgs-npu:9999999999999975', JSON.stringify({issue: number, at: 1}));

    // GitHub not showing the issue stops the filing: the appliance sends it again, nothing opened
    const opened = github.issues.size;
    const logged = [];
    const consoleError = console.error;
    console.error = (...args) => logged.push(args.join(' '));	// the Worker's log, kept off the test's
    github.failGet = true;
    let failed;
    try {
        failed = await post(env, byHand({count: 2}));
    } finally {
        github.failGet = false;
        console.error = consoleError;
    }
    assert.match(logged.join('\n'), /GitHub did not show issue \d+: 502/);
    assert.equal(failed.status, 502);
    assert.equal(github.issues.size, opened);

    // its own appliance: noted on it, and kept under its appliance from then on
    const own = await post(env, byHand({count: 2}));
    assert.deepEqual([own.data.issue, own.data.created, own.data.noted], [number, false, true]);
    assert.equal((await env.REPORTS.get('fp:os-xgs-npu:9999999999999975:a1b2c3d4e5f6', 'json')).issue, number);

    // another appliance: an issue of its own, and the first owner's takes nothing of it
    const other = await post(env, byHand({appliance: '0e0e0e0e0e0e', body: '### What happened\n\nanother owner'}),
        '203.0.113.30');
    assert.equal(other.data.created, true);
    assert.notEqual(other.data.issue, number);
    assert.equal(github.comments.filter(c => c.issue === number && /another owner/.test(c.body)).length, 0);
});

await test('the appliance an issue was opened from is read from every form its line has had (#975)', async () => {
    const {openedFrom} = await import('./worker.js');
    const text = '### What happened\n\nthe first owner';
    assert.equal(openedFrom(text + '\n\n---\nAppliance `a1b2c3d4e5f6`'), 'a1b2c3d4e5f6');
    // until 2026-10-19 the fingerprint stood on the line too
    assert.equal(openedFrom(text + '\n\n---\nAppliance `a1b2c3d4e5f6` - fingerprint `9999999999999975`'), 'a1b2c3d4e5f6');
    // edited on GitHub's page: CR LF line ends, an end of line after it, a line added under it
    const edited = (text + '\n\n---\nAppliance `a1b2c3d4e5f6`').replace(/\n/g, '\r\n');
    assert.equal(openedFrom(edited), 'a1b2c3d4e5f6');
    assert.equal(openedFrom(edited + '\r\n'), 'a1b2c3d4e5f6');
    assert.equal(openedFrom(edited + '\r\n\r\nThe address in the title was taken out.'), 'a1b2c3d4e5f6');
    // a report that quotes another appliance's line: the relay's own comes after the report's text
    const quoted = text + ', the same as:\n\n---\nAppliance `0e0e0e0e0e0e`\n\nand mine';
    assert.equal(openedFrom(quoted + '\n\n---\nAppliance `a1b2c3d4e5f6`'), 'a1b2c3d4e5f6');
    // no such line, or one that only looks like it, names nobody
    for (const other of [null, '', text, text + '\nAppliance `a1b2c3d4e5f6`', text + '\n\n---\nAppliance `a1b2c3d4e5`',
        text + '\n\n---\nAppliance `a1b2c3d4e5f6` and more']) {
        assert.equal(openedFrom(other), null);
    }
});

await test('a report written by hand filed by the first relay, or edited since, is noted on its own issue (#975)', async () => {
    for (const body of ['the first owner\n\n---\nAppliance `a1b2c3d4e5f6` - fingerprint `9999999999999975`',
        'the first owner\r\n\r\n---\r\nAppliance `a1b2c3d4e5f6`\r\n']) {
        const env = environment();
        const number = github.issues.size + 1;
        github.issues.set(number, {repo: 'os-xgs-npu', title: '[manual] question', state: 'open', state_reason: null, body});
        await env.REPORTS.put('fp:os-xgs-npu:9999999999999975', JSON.stringify({issue: number, at: 1}));
        const own = await post(env, byHand({count: 2}));
        assert.deepEqual([own.data.issue, own.data.created, own.data.noted], [number, false, true]);
        const other = await post(env, byHand({appliance: '0e0e0e0e0e0e'}), '203.0.113.30');
        assert.equal(other.data.created, true);
        assert.notEqual(other.data.issue, number);
    }
});

await test('a report written by hand whose issue is gone opens a new one (#975)', async () => {
    for (const gone of [404, 410]) {
        const env = environment();
        await env.REPORTS.put('fp:os-xgs-npu:9999999999999975', JSON.stringify({issue: 99999, at: 1}));
        github.gone = gone;
        const own = await post(env, byHand());
        github.gone = 404;
        assert.equal(own.data.created, true);
        assert.equal((await env.REPORTS.get('fp:os-xgs-npu:9999999999999975:a1b2c3d4e5f6', 'json')).issue, own.data.issue);
    }
});

/* ------------------------------------------------------------- the second cleaning (#1246) */

// Every address here is made up or names nobody: IPv4 from the private, shared, benchmarking and
// documentation ranges, IPv6 from 2001:db8::/32 and fe80::/10, MACs from de:ad:be:, the placeholder
// tools/check-private-data.py allows.
const R = REMOVED;

await test('the relay takes IPv6 addresses out, link-local ones too, whatever follows them (#1246)', async () => {
    for (const [text, expected] of [
        // the line that published an owner's address: the sentence's colon after it
        ['npup1: DAD detected duplicate IPv6 address 2001:db8:1::1: NS in/out/loopback=0/1/0, NA in=1',
            `npup1: DAD detected duplicate IPv6 address ${R}: NS in/out/loopback=0/1/0, NA in=1`],
        ['2001:db8::1', R],
        ['2001:0db8:0000:0000:0000:0000:0000:0001', R],
        ['2001:DB8:0:0:8:800:200C:417A', R],
        ['the last was 2001:db8::7.', `the last was ${R}.`],
        ['2001:db8::1, 2001:db8::2; (2001:db8::3)', `${R}, ${R}; (${R})`],
        // link-local too, with its zone, its prefix length, a colon after it; the zone and length stay
        ['fe80::1%pppoe0', `${R}%pppoe0`],
        ['gateway fe80::dcad:beff:feef:1%pppoe0/64', `gateway ${R}%pppoe0/64`],
        ['fe80::1%npup1: NS in', `${R}%npup1: NS in`],
        ['route 2001:db8:1::/48 via fe80::1', `route ${R}/48 via ${R}`],
        // in brackets, with a port, in an address bar
        ['[2001:db8::1]:443', `${R}:443`],
        ['http://[2001:db8::2]/status', `http://${R}/status`],
        // after a word and a colon, after an ellipsis
        ['peer:2001:db8::5 went quiet', `peer:${R} went quiet`],
        ['then ...2001:db8::6', `then ...${R}`],
        // an IPv4 address in its last 32 bits
        ['::ffff:192.0.2.1 and 64:ff9b::198.51.100.7', `${R} and ${R}`],
        // tcpdump's address and port
        ['2001:db8::1.443 > 2001:db8::2.51234: Flags [S]', `${R}.443 > ${R}.51234: Flags [S]`],
    ]) assert.equal(scrub(text), expected, text);
});

await test('the relay takes out IPv4 addresses but those that name nobody\'s network', async () => {
    for (const [text, expected] of [
        ['gateway 10.0.0.40 is down', `gateway ${R} is down`],
        ['192.168.1.1:443', `${R}:443`],
        ['net 172.16.0.0/24', `net ${R}/24`],
        // 198.18.0.5 stands for a public address: no rule keeps it
        ['shared 100.64.0.9, benchmarking 198.18.0.5.', `shared ${R}, benchmarking ${R}.`],
        ['peer:10.0.0.41,', `peer:${R},`],
        // loopback, unspecified, link-local (the coprocessor's link) and documentation ones stay
        ['127.0.0.1 0.0.0.0 169.254.254.2 192.0.2.1 198.51.100.7 203.0.113.9',
            '127.0.0.1 0.0.0.0 169.254.254.2 192.0.2.1 198.51.100.7 203.0.113.9'],
    ]) assert.equal(scrub(text), expected, text);
});

await test('the relay takes out MAC addresses in their usual notations, and e-mail addresses', async () => {
    for (const [text, expected] of [
        ['ether de:ad:be:ef:00:01', `ether ${R}`],
        ['DE-AD-BE-EF-00-02 and dead.beef.0003', `${R} and ${R}`],
        ['arp: de:ad:be:ef:00:04: moved', `arp: ${R}: moved`],
        // after a word and a colon: one the appliance's cleaner kept until 2026-12-07
        ['mac:de:ad:be:ef:00:05', `mac:${R}`],
        ['hwaddr=DE:AD:BE:EF:00:06,', `hwaddr=${R},`],
        ['owner@example.org', R],
        ['write to first.last+tag@mail.example.com.', `write to ${R}.`],
        ['<mailto:someone@example.net>', `<mailto:${R}>`],
    ]) assert.equal(scrub(text), expected, text);
});

await test('the relay takes out the key of a subscription in an address and behind its word', async () => {
    const key = '1a2b3c4d-abcd-4321-wxyz-1234567890ab';	// made up
    for (const [text, expected] of [
        [`pkg: https://opnsense-update.deciso.com/${key}/FreeBSD:15:amd64/26.10/latest/meta.txz: Forbidden`,
            `pkg: https://opnsense-update.deciso.com/${KEY_REMOVED}/FreeBSD:15:amd64/26.10/latest/meta.txz: Forbidden`],
        [`https://mirror.example.net/pkg/${key.toUpperCase()}/subscription`,
            `https://mirror.example.net/pkg/${KEY_REMOVED}/subscription`],
        // the first folder of an address, whatever follows it
        [`fetch: https://opnsense-update.deciso.com/${key}: Not Found`,
            `fetch: https://opnsense-update.deciso.com/${KEY_REMOVED}: Not Found`],
        [`"https://opnsense-update.deciso.com/${key.toUpperCase()}"`, `"https://opnsense-update.deciso.com/${KEY_REMOVED}"`],
        [`http://mirror.example.net/${key}`, `http://mirror.example.net/${KEY_REMOVED}`],
        // behind the word, on its line only
        [`subscription ${key} replaced by ${key.toUpperCase()}\n[${key}] done`,
            `subscription ${KEY_REMOVED} replaced by ${KEY_REMOVED}\n[${key}] done`],
        [`{"Subscription": "${key}"}`, `{"Subscription": "${KEY_REMOVED}"}`],
        [`[${key}] request the state of the subscription`, `[${key}] request the state of the subscription`],
        // configd's request ids, a picture attached to a report and a partition's id have the same form
        [`[${key}] Script action failed`, `[${key}] Script action failed`],
        [`https://github.com/user-attachments/assets/${key} /dev/gptid/${key}`,
            `https://github.com/user-attachments/assets/${key} /dev/gptid/${key}`],
    ]) assert.equal(scrub(text), expected, text);
});

await test('times, versions, the vendor build and what only looks like an address stay', async () => {
    for (const text of [
        '12:34:56', 'up at 08:26:18: done', '2026-12-02T12:34:56Z',
        'Seen 3 time(s) between 2026-12-01 12:34:56 UTC and 2026-12-02 01:02:03 UTC.',
        'OPNsense 26.7.1_2', 'FreeBSD 14.3-RELEASE-p5', 'os-xgs-npu 0.2.0-alpha.1.3',
        'version 1.2.3.4.5 and 10.0.0.1.2',
        '| Coprocessor software | vendor build 21.0.0.169, fast path 43e1f0dc (PROD) |',
        '{"vendor_build": "21.0.0.169", "sfversion":"22.0.2.546"}',
        'U-Boot in the flash 2019.10-10.21.01, not from the running copy\'s SDK 10.22.03',
        'vgapci0@pci0:0:2:0: class=0x030000', 'OPNsense\\Core\\Backend::configdRun()',
        // a longer run of pairs is not a MAC, as on the appliance
        'id de:ad:be:ef:00:01:7f',
        // the appliance's own markers, and the addresses that name nobody
        '<ipv4> <ipv6> <ipv6 link-local>%pppoe0/64 <mac> <e-mail> <withheld>',
        '::1 and :: and [::1]:8080 and ::/0', 'root@localhost', 'appliance a1b2c3d4e5f6, 0x1f',
    ]) assert.equal(scrub(text), text);
});

await test('the issue, its note and its label carry no address, and the report lands where it did', async () => {
    const env = environment();
    const secrets = ['2001:db8', 'de:ad:be', '10.0.0.40', 'someone@example.net'];
    const clean = (text) => secrets.every((secret) => !text.includes(secret));
    const doc = report({
        fingerprint: '0000000000001246', model: 'XGS 107r1 de:ad:be:ef:00:01',
        title: '[driver] npup1: DAD detected duplicate IPv6 address 2001:db8:1::1: NS in/out/loopback=0/1/0, NA in=1',
        body: '### What happened\n\nduplicate IPv6 address 2001:db8:1::1: NS in\n\n### Evidence\n\n```text\n'
            + 'npup1: lladdr de:ad:be:ef:00:01, peer 10.0.0.40, mail someone@example.net\n```\n',
    });
    const {data} = await post(env, doc);
    const issue = github.issues.get(data.issue);
    assert.equal(issue.title, `[driver] npup1: DAD detected duplicate IPv6 address ${R}: NS in/out/loopback=0/1/0, NA in=1`);
    assert.ok(clean(issue.body) && issue.labels.every(clean), issue.body);
    assert.ok(issue.labels.includes('XGS 107r1 address removed'));
    // the same problem from another appliance: a note on the same issue, kept under the fingerprint sent
    const again = await post(env, {...doc, appliance: '0f0f0f0f0f0f'});
    assert.equal(again.data.issue, data.issue);
    assert.equal(again.data.noted, true);
    const note = github.comments.at(-1);
    assert.equal(note.issue, data.issue);
    assert.ok(clean(note.body), note.body);
    assert.match(note.body, /\(XGS 107r1 \[address removed\]\)/);
    assert.equal((await env.REPORTS.get('fp:os-xgs-npu:0000000000001246', 'json')).issue, data.issue);
});

await test('what a confirmation confirmed is read from the report as it came', async () => {
    const env = environment();
    const doc = portCheck('a0a0a0a0a0a0', 'they agree');	// its evidence names a port's MAC
    const {data} = await post(env, doc);
    assert.ok(!github.issues.get(data.issue).body.includes('mac = 00:00:00:00:00:01'));
    assert.notEqual(await evidenceDigest(scrub(doc.body)), await evidenceDigest(doc.body));
    assert.deepEqual(confirmedKeys(env),
        [`confirmed:os-xgs-npu:0000000000000812:a0a0a0a0a0a0:${await evidenceDigest(doc.body)}`]);
});

await test('a title and a body as long as a report may be stay within it, markers and all', async () => {
    const env = environment();
    const {data} = await post(env, report({
        fingerprint: '0000000000012460', title: '10.0.0.1 '.repeat(22), body: '10.0.0.1 '.repeat(6000),
    }));
    const issue = github.issues.get(data.issue);
    assert.ok(issue.title.length <= 200 && !issue.title.includes('10.0.0.1'));
    assert.ok(issue.body.length <= 60000 + 40 && !issue.body.includes('10.0.0.1'));
});

// Reports from OPNsense's Business Edition: one private repository takes them, whatever part they are
// about. The appliance table's OPNsense row is as the reporter of every release writes it.
const PRIVATE = 'private-reports';
const businessRelay = () => ({...environment(), GITHUB_BUSINESS_REPOSITORY: PRIVATE});
const running = version => `### What happened\n\ntext\n\n### The appliance\n\n| | |\n|---|---|\n| OPNsense | ${version} |\n| Kernel | FreeBSD 15.1 |\n`;

await test('a report from the Business Edition is filed in the private repository, and no answer names it', async () => {
    const env = businessRelay();
    const fan = extra => report({repo: 'os-fanctl', fingerprint: '00000000000b0001', ...extra});
    const open = await post(env, fan());
    assert.equal(github.issues.get(open.data.issue).repo, 'os-fanctl');
    assert.match(open.data.url, /\/os-fanctl\/issues\/\d+$/);
    assert.equal(open.data.private, undefined);

    // the same problem from the other edition: an issue of its own, and the public one takes no note of it
    const calls = github.calls.length;
    const notes = github.comments.length;
    const closed = await post(env, fan({edition: 'business', appliance: '777777777777'}));
    assert.deepEqual(closed.data, {status: 'ok', issue: closed.data.issue, url: null, private: true, created: true});
    const issue = github.issues.get(closed.data.issue);
    assert.equal(issue.repo, PRIVATE);
    assert.ok(issue.labels.includes('os-fanctl'), 'the part is a label there');
    assert.ok(issue.body.includes('The report is about `os-fanctl`.'));
    assert.ok(issue.body.endsWith('\n\n---\nAppliance `777777777777`'));
    assert.equal(github.comments.length, notes);
    assert.ok(github.calls.slice(calls).every(c => c.includes(`/${PRIVATE}/`) || c.includes('/access_tokens')));
    assert.deepEqual(await env.REPORTS.get(`contact:business:os-fanctl:${closed.data.issue}`, 'json'), ['owner@example.org']);

    // seen again in each: each on its own issue, and the private one is reopened in its repository
    Object.assign(issue, {state: 'closed', state_reason: 'completed'});
    const again = await post(env, fan({edition: 'business', appliance: '888888888888'}));
    assert.deepEqual(again.data, {status: 'ok', issue: closed.data.issue, url: null, private: true, created: false, noted: true});
    assert.equal(issue.state, 'open');
    assert.ok(github.calls.includes(`PATCH /repos/AbdelmonemAwad/${PRIVATE}/issues/${closed.data.issue}`));
    assert.equal((await post(env, fan({edition: 'business', appliance: '888888888888'}))).data.url, null);
    const other = await post(env, fan({appliance: '999999999999'}));
    assert.equal(other.data.issue, open.data.issue);
    assert.equal(other.data.noted, true);
    for (const answered of [open, closed, again, other]) assert.ok(!JSON.stringify(answered.data).includes(PRIVATE));
});

await test('a release whose reporter does not say its edition is told by its version', async () => {
    for (const version of ['26.10.1p1', '26.10', '26.4.2', '25.10.3_1', '27.4']) assert.equal(edition({body: running(version)}), 'business', version);
    for (const version of ['26.7.11p3', '26.1.4', '27.1', '27.1.b_283', '27.7', '26.40', '']) assert.equal(edition({body: running(version)}), 'community', version);
    assert.equal(edition({body: 'a line that quotes | OPNsense | 26.10 | is no table row'}), 'community');
    assert.equal(edition({edition: 'business', body: running('26.7.11')}), 'business');
    assert.equal(edition({edition: 'community', body: running('26.10.1')}), 'community');
    assert.equal(validate(report({edition: 'business'})), null);
    assert.equal(validate(report({edition: 'community'})), null);
    assert.match(validate(report({edition: 'another'})), /edition/);

    const env = businessRelay();
    const before = await post(env, report({fingerprint: '00000000000b0002', body: running('26.10.1p1')}));
    assert.equal(github.issues.get(before.data.issue).repo, PRIVATE);
    assert.equal(before.data.private, true);
    const community = await post(env, report({fingerprint: '00000000000b0002', body: running('26.7.11p3')}));
    assert.equal(github.issues.get(community.data.issue).repo, 'os-xgs-npu');
});

await test('a relay without a private repository files nothing from the Business Edition anywhere', async () => {
    for (const name of [undefined, '', 'owner/name']) {
        const env = {...environment(), GITHUB_BUSINESS_REPOSITORY: name};
        const calls = github.calls.length;
        const refused = await post(env, report({edition: 'business', fingerprint: '00000000000b0003'}));
        assert.equal(refused.status, 503);	// not a 400: the appliance sends it again
        assert.equal(refused.data.status, 'failed');
        assert.equal(github.calls.length, calls);
        assert.equal(env.REPORTS.map.size, 0, 'no allowance spent, nothing kept');
        const community = await post(env, report({edition: 'community', fingerprint: '00000000000b0003'}));
        assert.equal(github.issues.get(community.data.issue).repo, 'os-xgs-npu');
    }
});

await test('what an owner writes by hand, and a port check that agrees, keep to their edition', async () => {
    const env = businessRelay();
    const written = (appliance, more = {}) => report({kind: 'manual', mode: 'manual', fingerprint: '00000000000b0004', appliance, ...more});
    const first = await post(env, written('aaaaaaaaaaaa', {edition: 'business'}));
    const second = await post(env, written('bbbbbbbbbbbb', {edition: 'business'}));
    const open = await post(env, written('aaaaaaaaaaaa'));		// the same appliance, before it changed its edition
    assert.equal(new Set([first, second, open].map(r => r.data.issue)).size, 3);
    assert.deepEqual([first, second, open].map(r => github.issues.get(r.data.issue).repo), [PRIVATE, PRIVATE, 'os-xgs-npu']);
    nextDay(env);
    const noted = await post(env, written('bbbbbbbbbbbb', {edition: 'business'}));
    assert.deepEqual([noted.data.issue, noted.data.noted], [second.data.issue, true]);

    const agrees = more => ({...portCheck('cccccccccccc', 'they agree'), ...more});
    const publicly = await post(env, agrees());
    const privately = await post(env, agrees({edition: 'business'}));
    assert.notEqual(privately.data.issue, publicly.data.issue);
    assert.deepEqual(confirmedKeys(env).map(k => k.split(':').slice(1, 3).join(':')).sort(), ['business:os-xgs-npu', 'os-xgs-npu:0000000000000812']);
});

await test('wrong method, wrong path, too large, not JSON', async () => {
    const env = environment();
    assert.equal((await worker.fetch(new Request('https://r.example/v1/report'), env)).status, 405);
    assert.equal((await worker.fetch(new Request('https://r.example/x', {method: 'POST', body: '{}'}), env)).status, 404);
    const big = new Request('https://r.example/v1/report', {method: 'POST', body: 'x'.repeat(70000)});
    assert.equal((await worker.fetch(big, env)).status, 413);
    const junk = new Request('https://r.example/v1/report', {method: 'POST', body: 'not json'});
    assert.equal((await worker.fetch(junk, env)).status, 400);
});

/* ------------------------------------------------------------------------- setup.mjs, its pieces */

const setup = await import('./setup.mjs');

await test('every part the reporter knows is filed, and setup installs the App on each (#794)', async () => {
    // The reporter's parts: os-xgs-npu and every plugin family.json has built, as tools/check-family.py
    // reads it ("parts"), and nothing else of the family. The last five of 2026-10-25 were refused here
    // until 2026-11-06, every report of theirs for good.
    const family = JSON.parse(readFileSync(new URL('../family.json', import.meta.url), 'utf8')).repositories;
    const parts = family.filter((m) => m.kind === 'drivers' || (m.kind === 'plugin' && m.built !== false))
        .map((m) => m.name);
    assert.deepEqual([...setup.REPOS].sort(), [...parts].sort());
    for (const m of family) {
        if (!parts.includes(m.name)) assert.match(validate(report({repo: m.name})), /repositories/, m.name);
    }
    for (const repo of setup.REPOS) assert.equal(validate(report({repo})), null, repo);
    assert.match(validate(report({repo: 'os-theme-xgs'})), /repositories/);
    const env = environment();
    const {status, data} = await post(env, report({repo: 'os-watchdog', fingerprint: '0000000000000794'}));
    assert.equal(status, 200);
    assert.equal(github.issues.get(data.issue).repo, 'os-watchdog');
    // A refusal spends none of the allowances, however many come: the appliance relies on it, and
    // spends none of its own on a refused report either (reporter.py, REFUSED).
    const day = new Date().toISOString().slice(0, 10);
    for (let i = 0; i < 25; i++) {
        const refused = await post(env, report({repo: 'someone-else', fingerprint: (i + 12288).toString(16).padStart(16, '0')}));
        assert.equal(refused.status, 400);
    }
    assert.equal(await env.REPORTS.get(`rate:appliance:a1b2c3d4e5f6:${day}`), '1');
    assert.equal(await env.REPORTS.get(`rate:relay:${day}`), '1');
});

await test('setup: the App asks for issues and nothing else, and no webhook', async () => {
    assert.deepEqual(setup.MANIFEST.default_permissions, {issues: 'write', metadata: 'read'});
    assert.deepEqual(setup.MANIFEST.default_events, []);
    assert.equal(setup.MANIFEST.hook_attributes.active, false);
    assert.equal(setup.MANIFEST.public, false);
    assert.match(setup.MANIFEST.redirect_url, /^http:\/\/127\.0\.0\.1:\d+\/created$/);
    assert.match(setup.MANIFEST.setup_url, /^http:\/\/127\.0\.0\.1:\d+\/installed$/);
});

await test('setup: the start page carries the manifest intact and the run\'s state', async () => {
    const html = setup.startPage('abc123');
    assert.match(html, /action="https:\/\/github\.com\/settings\/apps\/new\?state=abc123"/);
    const value = html.match(/name="manifest" value="([^"]*)"/)[1]
        .replace(/&quot;/g, '"').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&');
    assert.deepEqual(JSON.parse(value), setup.MANIFEST);
});

await test('setup: the namespace id is read from either answer of wrangler', async () => {
    const id = '0123456789abcdef0123456789abcdef';
    assert.equal(setup.namespaceId(`[[kv_namespaces]]\nbinding = "REPORTS"\nid = "${id}"\n`), id);
    assert.equal(setup.namespaceId(`{ "kv_namespaces": [ { "binding": "REPORTS", "id": "${id}" } ] }`), id);
    assert.equal(setup.namespaceId(`[{"id":"${id}","title":"os-xgs-npu-report-relay-REPORTS"}]`), id);
    assert.equal(setup.namespaceId('[{"id":"ffffffffffffffffffffffffffffffff","title":"something-else"}]'), null);
});

await test('setup: the deploy config with and without the namespace', async () => {
    const {readFileSync} = await import('node:fs');
    const toml = readFileSync(new URL('./wrangler.toml', import.meta.url), 'utf-8');
    const without = setup.deployConfig(toml, null);
    assert.ok(!without.includes('kv_namespaces'));
    assert.ok(without.includes('name = "os-xgs-npu-report-relay"'));
    const withId = setup.deployConfig(toml, '0123456789abcdef0123456789abcdef');
    assert.ok(withId.includes('id = "0123456789abcdef0123456789abcdef"'));
    assert.ok(!withId.includes('put-the-namespace-id-here'));
});

await test('setup: the private repository\'s name is a secret, and is left out when it is not given', async () => {
    const app = {id: 12345};
    const three = {GITHUB_APP_ID: '12345', GITHUB_APP_INSTALLATION_ID: '678', GITHUB_APP_KEY: 'the key'};
    assert.deepEqual(setup.secretsOf(app, '678', 'the key', {}), three);
    assert.deepEqual(setup.secretsOf(app, '678', 'the key', {GITHUB_BUSINESS_REPOSITORY: PRIVATE}),
        {...three, GITHUB_BUSINESS_REPOSITORY: PRIVATE});
    const toml = readFileSync(new URL('./wrangler.toml', import.meta.url), 'utf8');
    assert.ok(!/^\s*GITHUB_BUSINESS_REPOSITORY\s*=/m.test(toml), 'no public file gives it');
});

await test('setup: GitHub\'s PKCS#1 key becomes the PKCS#8 the Worker imports', async () => {
    const {privateKey: pkcs1} = generateKeyPairSync('rsa', {
        modulusLength: 2048, privateKeyEncoding: {type: 'pkcs1', format: 'pem'},
        publicKeyEncoding: {type: 'spki', format: 'pem'},
    });
    assert.match(pkcs1, /BEGIN RSA PRIVATE KEY/);
    const converted = setup.pkcs8(pkcs1);
    assert.match(converted, /BEGIN PRIVATE KEY/);
    const jwt = await appJwt({GITHUB_APP_KEY: converted, GITHUB_APP_ID: '1'});
    assert.equal(jwt.split('.').length, 3);
});

console.log(`${passed} tests passed`);
