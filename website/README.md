# npuforge.org

The project's site: the documentation under `docs/`, the wiki's story and the repository's own
pages, as one site with search, a light and a dark mode, and a home page in English, Arabic, German,
Spanish, French, Turkish, Russian and Japanese -
in XGS Silicon, the identity of the GUI theme [os-theme-xgs](https://github.com/AbdelmonemAwad/os-theme-xgs):
carbon bar, copper for what you act on, teal for the data path, IBM Plex for Latin, Arabic and
machine text.

Nothing is written twice. The pages stay where they are, read the same on GitHub as here, and are
checked by the same pull requests; `build.py` gathers them and turns each link into the page it
names on the site, or the file it names on GitHub.

| | what it is |
|---|---|
| `build.py` | gathers the pages into `.build/src`, writes the news posts, the compatibility list (from the issues `.github/ISSUE_TEMPLATE/appliance.yml` makes) and the navigation, builds the English site and then one for each other language whose catalogue is in `i18n/` into `/<lang>/` (`LANGS`), copies the badges in, and checks every link and image of the built site. It stops when the menu has more or fewer sections than `mkdocs.yml` has icons for them |
| `mkdocs.yml` | the site's configuration; `build.py` adds the navigation into `mkdocs.gathered.yml` |
| `devices.py` | the models: a page listing every one and a page for each - its panel and its board drawn, every port's path, the technical details and the vendor's figures - in every language, from `data/devices.json`, which `tools/devices-table.py` writes from `scripts/xgs/models.py` and `tools/device_facts.py` |
| `plugins.py` | the plugins of the family: a page listing them by what they are for and a page for each - what it does, where it is in the menu, its page in the GUI, its features, how it is installed and updated, what is not tested yet, its repository - in every language, from `data/plugins/<repo>.json` (its keys at the top of `plugins.py`, checked at every build). A plugin with no file has no page, and a link to its page goes to its repository instead |
| `hooks.py` | GitHub's Markdown where Python-Markdown differs (a list after a line of text, `> [!NOTE]`), the edit links, the home page's words, the short notice of the official source and credit - red, in a red frame - from each catalogue's `rights`, at the top of its own page (`<!-- rights -->`), and in Arabic a date or an issue's number in the order it is written |
| `overrides/home.html` | the home page, in each language, with one line under its tabs that leads to *Before you install* (each catalogue's `before`) |
| `anniversary.py` | the project's anniversary: the banner over the home page and at the top of every repository's README for a week, by the dates in it; on every other day `readme/top/` holds the usual banners |
| `overrides/partials/header.html`, `footer.html` | the theme's header and footer, with the link to the official source and credit page, `/notice/`, on every page, in the page's language, and in the footer beside it the link to the page that tells an official copy from the rest, `/official/` (each catalogue's `official`) |
| `overrides/partials/tabs.html`, `tabs-item.html` | the top bar: a tab for each section of the navigation `build.py` writes - get started, before you install, the hardware, the measurements, the documentation, the story, the project, the forms, the contact page - with its icon (`extra.tab_icons` in `mkdocs.yml`) and a menu of its pages that opens under it, in CSS alone. A section whose pages are in English alone is marked EN in the other languages |
| `overrides/partials/comments.html` | the discussion under a page, from GitHub Discussions through giscus - loaded only when asked for |
| `i18n/<lang>.json` | every word of the home page, of the models', the modules', the plugins', the status and the releases pages, and each language's menu and footer; `en.json` also the compatibility list's. A menu entry for a page not translated leads to the English page, and says so |
| `i18n/<lang>/` | each language's translated pages - the Arabic guide and contact page, and in every language what to know before installing, the measuring methods and the official source and credit page. Each names the English page and the review date it was translated from, and says so at its top when the English page has been reviewed since |
| `news/` | the hand-written news posts; the rest are written by `build.py`, one for each release in `CHANGELOG.md` and each dated measurement, with `news/feed.xml` as RSS |
| `pages/` | the site's own pages - the home page, the contact page, the project, the official source and credit (`notice.md`), how to tell an official copy (`official.md`) - and its assets: the stylesheet, the script, the logo, the fonts (IBM Plex, under the SIL Open Font License, `pages/assets/fonts/LICENSE.IBMPlex.txt`) |
| `worker/index.js` | the Worker behind `/api/`: the newest release, the contact form, the visit counts, and `security.txt` |
| `worker/schema.sql` | the site's database: the visit counts, and the release notices' subscribers |
| `worker/hosts.js` | the project's other names: `build.npuforge.org`, whose page leads to the image builder's page here, `/build/`, since 2026-11-01, and whose other files come from xgs-image-builder's GitHub Pages; `www.npuforge.org`, `npuforge.com` and `www.npuforge.com`, each sent to `npuforge.org` |
| `wrangler.toml`, `wrangler.hosts.toml` | how Cloudflare deploys the two |
| `package.json` | the version of wrangler that deploys them, exactly; Dependabot moves it |

## Building it

```sh
python3 -m pip install -r website/requirements.txt
python3 website/build.py            # into website/.build/site
python3 website/build.py --check    # every warning fatal, as the checks run it
```

The story comes from a checkout of the wiki beside this repository (`../os-xgs-npu.wiki`), or the
one given with `--wiki`; without one the site is built without it.

To see it with the Worker - the release and the contact form - after a build:

```sh
cd website
npm install --no-package-lock     # once: the wrangler package.json names, in node_modules/
npx wrangler dev
```

`npx wrangler` runs the one in `node_modules/`, so these commands and the `website` workflow use the same
version; without it, `npx` fetches the newest. No lock file is kept ([docs/dependency-policy.md](../docs/dependency-policy.md#the-dependencies)).

`website/.dev.vars` (not committed) can hold Cloudflare's Turnstile test keys and a test address,
which the local e-mail binding only writes to a file:

```
TURNSTILE_SITEKEY=1x00000000000000000000AA
TURNSTILE_SECRET=1x0000000000000000000000000000000AA
CONTACT_TO=test@example.com
```

## The contact form

A message is checked by Cloudflare Turnstile and the form's own rules (a name, an address an answer
can reach, a topic, ten to five thousand characters, an empty trap field), kept for a year in the
`MESSAGES` namespace, and sent by Email Routing to `CONTACT_TO` with the writer's address to reply
to - answering it is answering an e-mail. Nothing from a message is shown on the site. Until the
Worker has `TURNSTILE_SITEKEY`, `TURNSTILE_SECRET` and somewhere to put a message, the form says it
is not open and points to an issue instead.

## Deploying it

Once, in the Cloudflare account that holds `npuforge.org`:

1. **Email Routing** on `npuforge.org`, with the address messages should reach verified as a
   destination - Cloudflare mails it a link to confirm.
2. **A Turnstile widget** for `npuforge.org`; it gives a site key, which goes in `wrangler.toml`
   (it is public), and a secret, which does not.
3. From `website/`:

   ```sh
   npx wrangler kv namespace create MESSAGES          # prints the id
   npx wrangler d1 create npuforge-site               # prints the other
   npx wrangler d1 execute npuforge-site --remote --file worker/schema.sql
   npx wrangler secret put TURNSTILE_SECRET
   npx wrangler secret put CONTACT_TO
   npx wrangler secret put GITHUB_TOKEN               # optional: a token that reads public repositories
   sed -e "s/put-the-namespace-id-here/<the KV id>/" \
       -e "s/put-the-database-id-here/<the D1 id>/" wrangler.toml > wrangler.deploy.toml
   npx wrangler deploy -c wrangler.deploy.toml
   npx wrangler deploy -c wrangler.hosts.toml
   ```

After that the `website` workflow deploys from `main` on every change to the pages and once a day,
given the repository secret `CLOUDFLARE_API_TOKEN` (Workers Scripts: Edit) and the variables
`CLOUDFLARE_ACCOUNT_ID`, `NPUFORGE_MESSAGES_KV_ID` and `NPUFORGE_D1_ID`. Without them it builds and checks only.

The home page's counters (`/api/counters`) need nothing more for the visits, the images built and the
appliances. The clones are GitHub's traffic figures, which only a token that may read them gets: a
fine-grained token on the project's repositories with **Administration: Read-only**, kept as the
repository secret `SITE_GITHUB_TOKEN`. The workflow hands it to the Worker as `GITHUB_TOKEN` at every
deploy; until it is there, the clones card stays hidden.

The build page starts a build itself (`/api/build`, since 2026-11-01), cancels one for the page that
started it (`/api/build/cancel`) and hands over a finished build's image (`/api/build/download`), all
with that same token, which for these needs **Actions: Read and write** on xgs-image-builder as well.
They also need the Turnstile keys and the `MESSAGES` namespace, where three builds a day for each
visitor are counted by a hashed address and a salt that last until the day ends. Without the
permission GitHub refuses the build, and the page says builds from it are not open yet.
`node website/worker/test-build.mjs` runs these routes against a stand-in GitHub, and
`node website/worker/test-notice.mjs` the notice of a release, as it is mailed.
