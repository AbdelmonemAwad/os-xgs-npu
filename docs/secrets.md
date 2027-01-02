<!-- reviewed: 2026-12-11 -->
# Secrets and credentials

The rule for every secret and credential the project's builds, releases, problem-report relay and site
use: what each is for, where it is kept, who can use it and who replaces it, when it is replaced, and
what is done when one may have been exposed. A secret is named here by its name and its purpose, never
by its value. Who holds each of the project's resources, these among them, is in
[GOVERNANCE.md](../GOVERNANCE.md#who-holds-what); how a release is signed with them, in
[RELEASING.md](../RELEASING.md#how).

## The rules

1. **No secret is in a repository** - nor in an issue, a pull request, a page, a log, a package or an
   image. A secret is kept, encrypted, in one of two stores and nowhere else: the Actions secrets of
   the GitHub repository whose workflow uses it, or the secrets of the Cloudflare Worker that uses it.
   The exceptions are the developer's own keys, on his own machine and outside any repository: the
   release key, which his signing tool also keeps, encrypted, so that a release can be signed there as
   well, and the key that signs his commits. An example in a page or a test is a placeholder or a
   provider's published test value, never a real one.
2. **Each secret does one job, and reaches only what that job needs.** A GitHub token is a fine-grained
   one, limited to the repositories and the permissions its job needs; a new job gets a token of its
   own rather than a wider old one. What each secret can reach is written in the tables below, and
   changed there in the same change that changes it.
3. **Nobody reads a stored secret back, and only the developer sets one.** GitHub and Cloudflare let a
   workflow or a Worker use a secret, and let it be replaced or deleted; neither shows its value to
   anyone again. The project's repositories and its Cloudflare account are the developer's alone
   ([GOVERNANCE.md](../GOVERNANCE.md#who-holds-what)), so only he can set, replace or delete a secret,
   and only what he has merged or pushed runs with one: changing a workflow on `main`, or pushing a
   branch to one of these repositories, takes write access, which is his alone.
4. **A workflow hands a secret only to the step that uses it**, through that step's `env:` - or an
   action's `with:` - and never writes it into a `run:` script, where it would become part of the
   command that runs; no workflow passes `secrets: inherit` on. GitHub masks a secret's value in a
   run's log. A pull request from a fork runs with no secret at all: GitHub gives none to the
   `pull_request` event of a fork, and no workflow here runs on `pull_request_target`. Every workflow
   sets `permissions:` at its top, so the token GitHub makes for each of its jobs gets the least.
5. **Nothing an appliance installs carries a secret.** An appliance holds the public halves of the
   release keys ([release-keys](../src/opnsense/scripts/xgs/release-keys/)) and sends a problem report
   to the relay with no credential: the relay alone holds a key ([relay/README.md](../relay/README.md)).
6. **This page is held to the workflows.** `tools/check-secrets-policy.py`, run by
   [checks.yml](../.github/workflows/checks.yml) on every pull request, refuses a secret a workflow
   names that the next section's table does not list, a row of that table that no workflow uses any
   more, a secret written into a `run:` script or set in the `env:` of a whole job or workflow,
   `secrets: inherit`, `secrets[...]` and the whole `secrets` context, a workflow with no
   `permissions:` at its top, and a Worker secret that a page or a workflow sets with
   `wrangler secret put` and this page does not name.

The secrets an owner keeps on an appliance - its configuration's keys and passwords - are the owner's,
and none of the project's: the support bundle is made without them, and a configuration backup is never
sent ([SECURITY.md](../SECURITY.md#worth-knowing-before-you-report)).

## This repository's secrets

Actions secrets of os-xgs-npu. "Last set" is the day each was last written, as GitHub's list of the
repository's secrets gave it on 2026-12-11.

| secret | what it is for | what it can reach | last set |
|---|---|---|---|
| `SIGNING_DISPATCH_TOKEN` | starts the private signing repository's workflow: for a release, from `release.yml`, and for the module library, from `kernel-modules.yml` | a fine-grained token: Actions read and write on the signing repository alone | 2026-11-18 |
| `IMAGES_DISPATCH_TOKEN` | starts xgs-image-builder's `release-images.yml` for a main release, from `released.yml` | a fine-grained token: Actions read and write on xgs-image-builder alone | 2026-10-24 |
| `CLOUDFLARE_API_TOKEN` | deploys the site's Workers from `website.yml`; that step, and the one that offers the day's pages to IndexNow, run only when it is set | a Cloudflare API token: Workers Scripts, Edit | 2026-10-19 |
| `SITE_GITHUB_TOKEN` | handed to the site's Worker as its `GITHUB_TOKEN` at every deploy, from `website.yml`: the clone counts on the home page, and the build page's builds | a fine-grained token: Administration read-only on the project's repositories, and Actions read and write on xgs-image-builder ([website/README.md](../website/README.md)) | 2026-10-20 |

The token GitHub makes for each job - `GITHUB_TOKEN`, `github.token` in a workflow - is not a stored
secret: it is made when the job starts and stops working when the job ends, so there is nothing to keep
or replace. What it may do is what its workflow's `permissions:` give it, at the top and, for a job that
writes, in that job alone ([the assurance case](assurance-case.md)).

Not secrets, and kept as what they are: the Actions variables `CLOUDFLARE_ACCOUNT_ID`,
`NPUFORGE_MESSAGES_KV_ID` and `NPUFORGE_D1_ID` say where the site is deployed and give no access; the
Turnstile site key in `website/wrangler.toml` and the IndexNow key in `website/pages/` are public by
design.

## Held elsewhere

| secret | where it is kept | what it is for, and what it can reach | last set |
|---|---|---|---|
| `SIGNING_KEY` | an Actions secret of the private signing repository; the developer's signing tool keeps it too, on his own machine | the release key: an Ed25519 private key, kept encrypted. It signs every release of this repository and of the plugins, and the module library; its public half is in [release-keys](../src/opnsense/scripts/xgs/release-keys/) | 2026-11-07 |
| `SIGNING_KEY_PASSPHRASE` | an Actions secret of the signing repository | the passphrase the release key is encrypted with | 2026-11-07 |
| `RELEASE_TOKEN` | an Actions secret of the signing repository | a fine-grained token: Contents read and write on os-xgs-npu and on every plugin whose releases it signs; it puts the signed files up on a draft and publishes it | 2026-11-07 |
| `SIGNING_DISPATCH_TOKEN` | an Actions secret of each plugin's repository whose `release.yml` starts the signing | the same job as here, for the plugin's release | 2026-11-18 |
| `TURNSTILE_SECRET` | a secret of the site's Worker, `npuforge-site` | checks the Cloudflare Turnstile answer of the site's forms: the contact form, the newsletter and the build page | not read here |
| `CONTACT_TO` | a secret of the site's Worker | the address the contact form's messages go to: not a credential, kept as a secret so that it is in no repository | not read here |
| `GITHUB_TOKEN` | a secret of the site's Worker | `SITE_GITHUB_TOKEN`, written there by `website.yml` at every deploy | with it |
| `GITHUB_APP_KEY` | a secret of the relay's Worker, `os-xgs-npu-report-relay` | the private key of the project's GitHub App, the relay's one credential: the App can read and write issues on the repositories it is installed on, and read their metadata, which GitHub adds, and nothing else | not read here |
| `GITHUB_APP_ID`, `GITHUB_APP_INSTALLATION_ID` | secrets of the relay's Worker | which App, and which installation of it: not credentials, kept beside the key | not read here |
| `GITHUB_BUSINESS_REPOSITORY` | a secret of the relay's Worker | the name of the private repository that takes the problem reports from OPNsense's Business Edition: not a credential, kept as a secret so that no public file names it | not read here |
| the developer's commit-signing key | the developer's own machine, outside any repository | signs his commits ([GOVERNANCE.md](../GOVERNANCE.md)) | - |

"Not read here" means the date is on the Worker's own settings page, which this page cannot read.

## When a secret is replaced

**On a schedule.** The "last set" dates above start each one's year, and this page is read again every
60 days ([REVIEW.md](REVIEW.md)), which is where a secret that is due is seen.

| secret | how often | how |
|---|---|---|
| the GitHub tokens: `SIGNING_DISPATCH_TOKEN`, `IMAGES_DISPATCH_TOKEN`, `SITE_GITHUB_TOKEN`, `RELEASE_TOKEN` | each made with an expiry date at most a year away, and replaced in the month before it | a new fine-grained token with the same repositories and permissions, set in every place the tables say it is kept; the workflow that uses it run once by hand, or its next run read; then the old token deleted on GitHub |
| `CLOUDFLARE_API_TOKEN` | once a year | a new token with the same permission, set, `website.yml` run by hand, and the old token deleted in Cloudflare |
| `GITHUB_APP_KEY` | once a year | a second key generated on the App's page, made PKCS#8 and set as [relay/README.md](../relay/README.md) says; the next report the relay files read; then the old key deleted from the App, and both key files from the machine |
| `TURNSTILE_SECRET` | once a year | the widget's secret key rotated in Cloudflare and set in the Worker; the contact form tried once |
| `SIGNING_KEY`, `SIGNING_KEY_PASSPHRASE` | not by the calendar | a new release key reaches an appliance only in a release signed with a key it already holds ([RELEASING.md](../RELEASING.md#how)), so the key is replaced for one of the reasons below, and its passphrase with it |
| `CONTACT_TO`, `GITHUB_APP_ID`, `GITHUB_APP_INSTALLATION_ID`, `GITHUB_BUSINESS_REPOSITORY` | when what they name changes | set again; they give no access |

**At once, whatever the schedule**, when:

- it may have been exposed (the next section);
- someone who could reach it, or change a workflow that uses it, no longer should;
- the machine it was made on or is kept on, or the developer's GitHub or Cloudflare account, may have
  been reached by someone else;
- an Action, a tool or a service that ran with it is reported compromised;
- what it must reach changes - a repository added or dropped, a permission no longer needed: it is
  narrowed or replaced, and the tables changed in the same change.

## When one may have been exposed

A secret may have been exposed when its value is seen where it should not be - in a commit, a pull
request, an issue, a log, a screenshot, a message, a file on a machine that is not the developer's -
when GitHub's secret scanning raises an alert for it, or when something it can do was done by someone
outside the project. A secret of the project's found anywhere is reported privately, as
[SECURITY.md](../SECURITY.md) says, and not in an issue. Then:

1. **It is replaced first**, before anything is looked into: at the provider, so that the old value
   works nowhere - the token deleted and a new one made, the App's key deleted and a new one generated,
   the Turnstile secret rotated - and the new one set where the tables say. Taking the value out of a
   commit, an issue or a log does not undo an exposure, so it is replaced even when the place it showed
   in is cleaned.
2. **The new one is checked**: what uses it is run once, as the table above says.
3. **What the old one could reach is read** for the time it was out, and anything that was not the
   developer's doing undone: the releases, the tags and the workflow runs of the repositories it
   reached, and the account's security log, for a GitHub token; the Worker's deployments, for the
   Cloudflare token; the issues the App wrote, for the relay's key.
4. **For the release key**, a new key pair is made. Its public half goes into `release-keys/` in a
   release signed with the old key - the only one the appliances accept yet - and the exposed key's
   public half leaves in that same release, so an appliance that installs it accepts the new key alone
   from then on: an install takes away a key the tree no longer holds
   ([install/install.sh](../install/install.sh)). Each plugin's own `release-keys/` is changed the same
   way, in a release of the plugin, and the module library is signed again with the new key. Every
   release signed while the old key was out is read against its signed manifest.
5. **It is said in public** once the secret is replaced: in a security advisory of the repository when
   a release, an appliance or a user could have been reached, named in the changelog of the release
   that follows; otherwise on the issue or pull request where it was found. A secret-scanning alert is
   closed as revoked only once the secret is.
6. **The cause gets a check** that would have caught it, as
   [RELEASING.md](../RELEASING.md#what-keeps-a-fault-from-coming-back) asks of any fault.

## How a secret is kept out of the repositories

- **GitHub's secret scanning, with push protection**, is on for this repository (read on 2026-12-11):
  a push that carries a credential it knows is refused, and one it finds is raised as an alert on the
  Security tab ([SECURITY.md](../SECURITY.md#how-the-repository-is-kept)).
- **[tools/check-private-data.py](../tools/check-private-data.py)**, on every pull request, refuses a
  private key, a GitHub token of the older kinds, and a line that sets what looks like a password or a
  key. A fine-grained token, the kind the tables above hold, is not yet among its patterns.
- **A file that holds a secret on a machine is kept out of git**: `website/.gitignore` names
  `.dev.vars`, where the site's local tests keep Cloudflare's published Turnstile test keys. The relay's
  `setup.mjs` writes the App's key only to a file of its own run, which `wrangler secret bulk` reads and
  which is removed at once; set up by hand, both key files are deleted from the machine once the key is
  set ([relay/README.md](../relay/README.md)).
- **`tools/check-secrets-policy.py`** holds this page to the workflows, as rule 6 says.
