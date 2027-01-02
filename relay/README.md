# The problem-report relay

The appliances' problem reports ([docs/problem-reports.md](../docs/problem-reports.md)) become GitHub
issues through this relay: a Cloudflare Worker that files them as the project's GitHub App. GitHub
opens an issue only for an account, and a key shipped inside the plugin would be anybody's key; so the
appliance posts to the relay, and the relay alone holds a key, which can do one thing: write issues in
the project's repositories that the reporter files in. The owner of an appliance needs no GitHub account.

| file | what it is |
|---|---|
| `worker.js` | the relay |
| `wrangler.toml` | how Cloudflare deploys it - no secret in it |
| `package.json` | the version of wrangler that deploys it, exactly, as `setup.mjs` runs it; Dependabot moves it |
| `test.mjs` | the relay against a stand-in GitHub and an in-memory store: `node relay/test.mjs` |

## What it does

- Accepts `POST /v1/report` with the JSON the appliance builds (`scripts/xgs/reporter.py`, `payload()`),
  at most 64 KiB, naming one of the repositories `REPOS` lists - os-xgs-npu and each plugin the
  reporter has a part for, the ones [family.json](../family.json) marks as parts, held to it by
  `tools/check-family.py`.
  Anything else is refused with a 400 before any allowance is looked at, so a refusal spends none of
  the relay's; since 2026-11-06
  it spends none of the appliance's either, which keeps the report and sends it again only when its
  owner presses Send. The last five were refused until 2026-11-06, though the reporter had filed for
  them since 2026-10-25 (#794).
- Holds each appliance to 20 reports a day, each sending address to 60, and the relay to 500. All
  three are looked at before any is spent, so a report one of them refuses spends none of the others.
- Opens an issue for a fingerprint it has not seen, labelled `problem report`, `sent automatically` or
  `sent by hand`, the kind, and the model; the issue names the appliance, not the fingerprint. For a
  fingerprint it has seen, it comments on that issue - once a day for one appliance, and ten times a
  day on one issue in all - and reopens it, labelled `seen again after a fix`, if it had been closed
  as completed, at most once a day. The appliance's name and the fingerprint are the sender's word,
  so the limits per issue hold whoever sends them.
- Files what an appliance on OPNsense's Business Edition reports in one private repository, whatever
  part it is about: `GITHUB_BUSINESS_REPOSITORY`, a secret, so that no public file names it. The same
  rules hold there, the part is one of the issue's labels and stands in its text, and the store keeps
  these issues apart from the public ones: one problem seen in both editions has an issue in each. A
  report says its edition (`edition`: `business` or `community`), and one from a release whose reporter
  does not is told by the OPNsense version in its appliance table: the Business Edition is released in
  April and October (26.4, 26.10), the community edition in January and July. The appliance is answered
  with the issue's number and `private`, without an address, which would name the repository and open
  for nobody. Without the setting such a report is filed nowhere and answered 503, before any allowance
  is spent of the relay's, and the appliance sends it again.
- Files a report written by hand - the kind `manual`, which the reporter gives only the reports an
  owner writes; the mode `manual` is how a report was sent - as its own appliance's, whatever its
  title: it is kept under its appliance as well as its fingerprint, so one from another appliance
  opens its own issue, and only its own appliance's is noted on it (#975). Since 0.1.0-alpha.12 the
  reporter takes the appliance, the title and the text into such a report's fingerprint; before it,
  every hand-written report with one title had the same fingerprint, from any appliance, and the
  relay filed a second owner's as "Seen again" on the first owner's issue. One the relay filed before
  this, under its fingerprint alone, is still its appliance's: the line the relay puts under the
  report's text in the issue names the appliance it was opened from.
- Takes a port check that agrees - an `untested-model` report whose verdict is "they agree" - as what
  it is, a model's table confirmed: it never reopens its issue, and is noted once for each appliance
  and what it confirmed - the report's Evidence section with each line's last `; <link state>` taken
  off. The same binding from the same appliance is not noted again, whatever the day; another (a table
  changed by an update, a real count after "0 of 0", the agent's front tags beyond the table) is. It is
  noted whenever its sightings were, before the issue was closed too, and one the issue's ten notes a
  day leave out is answered 429 and kept by the appliance to send again. Until 2026-11-07 two owners'
  XGS 126s had it noted every day and #812 reopened as if a fix had failed. Since 2026-11-25 a port
  check of a model whose front ports are all behind the switch - "the coprocessor answered, and lists
  only its link to the switch", which the reporter sends once from an appliance as it sends an
  agreement - is taken the same way (#880, #1177). A port check that cannot judge or disagrees, or
  whose coprocessor did not answer, is a problem like any other.
- Keeps a contact address, when the owner gave one, in its own store under the issue's number, never
  in the issue. The sending address is kept for two days for the allowance and for nothing else.
- Takes the addresses out of the text that becomes the issue's - its title, its body and the model -
  before any of it is written to GitHub, each replaced by `[address removed]` (`scrub()` in
  `worker.js`): IPv4 addresses but loopback, `0.0.0.0`, link-local (the link to the coprocessor) and
  documentation ones; every IPv6 address but `::1` and `::`, link-local ones too, compressed or not,
  in brackets, with an IPv4 address in its last 32 bits, followed by a zone (`%pppoe0`), a prefix
  length or a colon; MAC addresses as pairs with colons or hyphens, or as three groups of four with
  dots; and e-mail addresses. The key of a business edition's subscription goes too, replaced by
  `[key removed]`, where it is a folder of the mirror's address or stands behind the word "subscription"
  on its line. A time (`12:34:56`), a version, and the vendor's coprocessor build in the appliance table,
  which reads as an address, stay. The appliance cleans the text before it sends it,
  and its page shows the owner what was sent; but each appliance runs the cleaner of its own release,
  and until 2026-12-02, when the relay changed nothing in the text, one that kept an IPv6 address the
  sentence's colon followed put an owner's address in an issue's title (#1246). The relay still
  decides everything from the report as it came - the fingerprint's issue, what a confirmation
  confirmed, the last sighting - so a report lands on the issue it landed on before.

## Setting it up, the quick way

Done once, on a private machine, with Node 18 or later:

```sh
cd relay
node setup.mjs
```

`setup.mjs` does every step below in order and asks for three clicks: **Create GitHub App** on
the page it opens (the App is filled in already: Issues read and write, nothing else, no webhook,
private), **Install** on the repositories it lists and on the private one for the Business Edition's
reports, and Cloudflare's own consent if wrangler is not logged in yet. The private repository's name is
given to it in the environment, as `GITHUB_BUSINESS_REPOSITORY`; without it the relay takes no report
from that edition. It takes the App's id and key from GitHub's answer (GitHub's manifest flow, through a
page it serves on `127.0.0.1:8765`) and the installation's number from where GitHub sends you after
installing; creates the KV namespace or finds the one an earlier run made; deploys with
`wrangler.deploy.toml`, a copy of `wrangler.toml` with the namespace's id in it (not tracked); uploads
the secrets in one go; and asks the relay whether it answers. The key is held in memory and
written only to a file of the run's own that `wrangler secret bulk` reads and that is removed at once;
it is never printed. `node relay/test.mjs` tests its pieces; the run itself cannot be tested without
the accounts, and has not been yet.

## Setting it up by hand

Done once, by hand; nothing here is done by the plugin.

1. **The GitHub App.** GitHub, Settings, Developer settings, GitHub Apps, New GitHub App. Name it, give
   it any homepage, turn the webhook off. Repository permissions: **Issues: Read and write** (Metadata:
   Read is added by itself). Nothing else. Create it, note its **App ID**, and generate a **private key**.
2. **Install it** on those repositories only (Install App, Only select repositories), the ones
   `REPOS` lists in `setup.mjs` as in `worker.js`, and on the private one that takes the Business
   Edition's reports. The installation's number is the last part of the
   address of its settings page: `.../settings/installations/<number>`. A repository added to the
   list later is added to the installation on that page, under Repository access, **before** a Worker
   that takes it is deployed. Until it is, GitHub refuses its issues and the relay answers 502, after
   each such report has taken its place in the day's allowances, the appliance's and the relay's.
3. **The key as PKCS#8.** GitHub hands out PKCS#1; Cloudflare's crypto reads PKCS#8:

   ```sh
   openssl pkcs8 -topk8 -nocrypt -in app.private-key.pem -out app.pkcs8.pem
   ```

4. **The Worker**, from this directory, logged in to Cloudflare (`npx wrangler login`), after
   `npm install --no-package-lock`, which puts the wrangler `package.json` names in `node_modules/` for
   `npx wrangler` to run:

   ```sh
   npx wrangler kv namespace create REPORTS      # put the printed id in wrangler.toml
   npx wrangler secret put GITHUB_APP_ID
   npx wrangler secret put GITHUB_APP_INSTALLATION_ID
   npx wrangler secret put GITHUB_APP_KEY < app.pkcs8.pem
   npx wrangler secret put GITHUB_BUSINESS_REPOSITORY   # its name alone, without the owner
   npx wrangler deploy
   ```

   `wrangler.toml` routes `reports.npuforge.org` to it; the appliances post to
   `https://reports.npuforge.org/v1/report`. The earlier address, `reports.eg2.uk`, is routed to it
   as well, for the appliances that have not updated since the move. An appliance can be pointed
   elsewhere for a test by one line in `/usr/local/etc/os-xgs-npu/report-relay`.

5. **Check it**: `curl https://reports.npuforge.org/` answers with one line, and Problem Reports on an
   appliance, Report a problem, then Send, opens an issue.

Then delete both key files from the machine they were made on.
