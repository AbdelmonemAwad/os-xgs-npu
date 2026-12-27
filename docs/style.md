<!-- reviewed: 2026-12-11 -->
# How the code is written, and what holds it there

Each language in this repository is written to a published style guide, with the differences
CONTRIBUTING.md lists, and `tools/check-style.py` - the `style` job of checks.yml - holds it there. This
page is the record of the day the check began: what each tool found in the tree as it stood, which rules
the whole tree was then held to and which only the lines a change adds or alters, and why.

Measured on 2026-12-11 on main at 1156f342, in a copy of the tree, with the versions the job pins:
checkstyle9.pl of freebsd-src at ca363716fc49, ruff 0.17.7, ShellCheck 0.11.0, PHP_CodeSniffer 4.0.4 on
PHP 8.5.4, ESLint 10.16.0 with @stylistic/eslint-plugin 6.1.0, yamllint 1.38.0. Nothing in the tree was
changed for it.

## The languages

| language | files | lines | guide | tool |
|---|---|---|---|---|
| C: the drivers (contrib/npuep, contrib/octep, contrib/fchemmc), the switch tool, tools/*.c | 34 | 60,147 | FreeBSD style(9) | checkstyle9.pl, FreeBSD's, named by style(9) itself |
| Python: the plugin's scripts, tools/, website/ | 184 | 68,045 | PEP 8 | ruff, its pycodestyle rules (E, W) |
| POSIX sh: install/, pkg/, the drivers' scripts, the hooks under src/etc/rc.syshook.d, tools/*.sh | 82 | about 12,000 | the Shell Command Language as FreeBSD's sh runs it, to ShellCheck's rules | ShellCheck, `-s sh` |
| PHP: the pages' controllers and models, the hook, the scripts | 42 | | PSR-12, as OPNsense core's ruleset.xml holds core | PHP_CodeSniffer |
| JavaScript: the dashboard widgets, the relay, the site | 11 | 4,270 | ESLint's recommended rules | ESLint, @stylistic for the layout |
| YAML: the workflows, the issue forms, mkdocs.yml | 30 | | yamllint's default rules | yamllint |
| Volt: the pages' templates | 12 | 5,098 | none is published | no free tool reads Volt; the check's own: four spaces, no tab, no trailing space |

The configd template `src/opnsense/service/templates/OPNsense/IDS/xgs-inspector.yaml` is Jinja that
renders YAML, not YAML, and is not read as YAML.

## What each tool found, before any rule was chosen

- **checkstyle9.pl**: 14,619 findings, 14,512 of them "line over 80 characters". The drivers are written
  to 120 columns: 58 lines are longer, 5 of them holding a message, which style(9) says is not broken up.
  Besides the width, 25 errors - 22 "trailing statements should be on next line" (`if (x) y;` and table
  rows: 15 in npuflow.c, 4 in npuipsec.c, 2 in tools/blast.c, 1 in contrib/mvsw/mvsw.c) and 3
  "parentheses required on return" (fchemmc.c) - and 24 warnings: 20 about block comments and 4 asking
  for braces style(9) lets a single statement go without.
- **clang-format with FreeBSD's own .clang-format** would rewrite 21,589 of the 60,147 lines at 80
  columns, and 9,173 at 120: it lays struct members and trailing comments out its own way, and FreeBSD's
  tree does not pass it either. It is not used: a driver rewritten for its layout is a driver to build and
  run on an appliance again, with its citations in docs/ moved.
- **pycodestyle as OPNsense runs it** (`--ignore=E501`, core's Mk/style.mk): 1,979 findings, 1,512 of them
  tabs (W191 1,392, E101 120), all but a handful inside the C sources that tests carry as strings, which
  pycodestyle reads as indentation. ruff reads strings as strings: 354 with E501 left out, 87 of them the
  header's `#-` line.
- **ShellCheck**: 355 - 2 errors, 66 warnings, 287 notes. The 2 errors and 26 of the warnings are
  install/image-fchemmc.sh, which ShellCheck cannot read past line 94 (below). 137 of the notes are
  `: ${VAR:=default}` (SC2223), the idiom of FreeBSD's rc scripts.
- **PHP_CodeSniffer, OPNsense's ruleset**: 30 errors and 51 warnings. 26 of the errors are the layout of
  a multi-line condition or call, which phpcbf would put right; 3 are the migrations' class names and 1
  `_authenticate()`, both names OPNsense's framework sets. 44 warnings are lines over 120, 7 a script that
  declares and runs.
- **ESLint**: 3,206 with one layout for every file; 51 with the layout each part was written in - four
  spaces and `'` in the widgets and the relay, two and `"` on the site.
- **yamllint**: 1,182 with its defaults, 1,042 of them lines over 80; 141 with 120 columns, no `---` and
  `on:` allowed, 52 of those the spaces in `[ main ]`.
- **Volt**: no tab, no trailing space, every file ending in a newline.

Since 2026-12-27 the scripts in the pages are read too, by ESLint's recommended rules, with Volt's own part
of them left blank: until then the job gave ESLint the `.js` files alone, and a page that asked a name
nobody declares was published (#1494). In the twelve pages it found that one, and six findings of two
rules that stand: a variable that is set and never read (4) and an escape that is not needed (2), held on
changed lines only from that day.

## What the whole tree is held to, and what only a changed line

With the differences CONTRIBUTING.md lists, each tool's findings on 2026-12-11:

| language | findings of the guide in full | of rules the whole tree meets | the rules held on changed lines only, with their counts |
|---|---|---|---|
| C | 98 | 0 | line over 120 (53), trailing statements (22), the four block-comment warnings (20), parentheses on return (3) |
| Python | 267 | 0 | E741 (72), E101 (66), E261 (51), E226 (41), E402 (9), E731 (6), E302 (4), W191, E116, E305, E225 (3 each), E306, E702, W605 (2 each) |
| sh | 130 | 0 | SC2086 (60), SC2046 (22), SC2034 (10), SC2162, SC2015 (5 each), SC2094, SC2035 (4 each), SC1003, SC2209, SC2116, SC2020, SC2012 (2 each), SC2329, SC2294, SC2181, SC2174, SC2154, SC2140, SC2059, SC2004, SC1010, SC1007 (1 each) |
| PHP | 70 | 0 | line length (44), the multi-line condition's and call's layout (25), the header's blank line (1) |
| JavaScript | 31 | 0 | max-len (14), indent (6), no-useless-assignment (4), no-empty (3), no-unused-vars, preserve-caught-error, no-irregular-whitespace, no-useless-escape (1 each) |
| YAML | 58 | 0 | line-length (52), comments (5), comments-indentation (1) |
| Volt | 0 | 0 | none |

Every rule not in the last column is held on every file, on every push: most of each guide. A rule in it
is held on every line a pull request adds or alters, and leaves the list for the whole tree when its count
reaches 0. A line written since 2026-12-11 is held to the guide in full; a line written before, to the
rules it already met.

32 exceptions were already marked in the code on 2026-12-11, all in Python: 31 `# noqa: E402`, a module
imported after the line that puts its directory on the path, and one `# noqa: E731`.
`python3 tools/check-style.py --exceptions` lists them, and every one marked after them.

## The one file a tool cannot read

install/image-fchemmc.sh, the XGS 87 image's script, says `${kmajor:-of the image's release}` inside
double quotes. ShellCheck, like bash, takes that apostrophe for an opening quote and stops; FreeBSD's sh,
like `sh -n` in the syntax job, takes it for a letter. The same construct was the parse failure of
upstream.yml on 2026-12-08 (tools/check-workflow-shell.py). The file is left to `sh -n` until its message
is reworded, a change that goes with the next run of that image.
