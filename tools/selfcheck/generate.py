#!/usr/bin/env python3
#-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
# Origin: os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu). These lines bind every copy of
# this file and every work made from it or from any part of it, whole or in excerpt: a port, a
# translation into any human or programming language, a rewording, a restructuring or a rewrite, and
# anything an automated system - a machine-learning model, a code or text generator - produces with
# this file or any part of it as its input. Each such work keeps these lines and the BSD-2-Clause
# licence text, as the licence's first condition requires. Removing, shortening or rewording these
# lines, or presenting such a work without them, infringes the author's copyright.
#
"""The self-check's common part, written into a plugin from its selfcheck.json (2026-12-02).

    generate.py <plugin tree>            write what is generated, and say what changed
    generate.py --check <plugin tree>... exit 1 where a generated file is not what this would write

Every plugin carries its own self-check - pkg lets no two packages own one file, and a plugin runs without
os-xgs-npu - so what all of them share is written into each from here, the same bytes or the same template,
and a plugin's checks.yml holds it to that (.github/workflows/plugin-selfcheck.yml). What is the plugin's own
is written by hand in it: selfcheck.json at its root, src/opnsense/scripts/<scripts>/selfcheck.py with its
checks, what reads the safe mode in its code, tools/test-selfcheck.py. docs/selfcheck.md says how.

WRITTEN WHOLE (a file of the plugin's that this owns):
  src/opnsense/scripts/<scripts>/selfcheck_core.py     tools/selfcheck/selfcheck_core.py
  src/opnsense/scripts/<scripts>/selfcheck_probe.php   tools/selfcheck/selfcheck_probe.php
  src/opnsense/scripts/<scripts>/selfcheck_data.json   selfcheck.json and contract.json, for the firewall
  src/opnsense/scripts/<scripts>/safemode.py           the record's reader for the plugin's Python, where a part of
                                                      it is switched off
  src/etc/rc.syshook.d/start/<NN>-<scripts>-selfcheck  at boot
  src/etc/rc.syshook.d/update/<NN>-<scripts>-selfcheck after every update of OPNsense
  src/etc/cron.d/<scripts>-selfcheck                   the hourly look while a part is off, its switch due or a
                                                      check of one that only warns failing
  src/opnsense/mvc/app/library/OPNsense/System/Status/<Status>Status.php    the bell's warning
  tools/test-selfcheck-core.py                         tools/selfcheck/test_selfcheck_core.py
WRITTEN BETWEEN MARKERS (a block in a file that is the plugin's own; added where it is not there yet):
  src/opnsense/service/conf/actions.d/actions_<scripts>.conf    [selfcheck]
  src/etc/inc/plugins.inc.d/<hook>.inc                <prefix>_selfcheck_off(), where it has a hook and a part
                                                      that is switched off
  install/install.sh, install/uninstall.sh, pkg/post-install.sh
  README.md                                           ## Self-check, before the licence; the behaviour tests
                                                      are named where the plugin has them (tests/behaviour)
  .github/workflows/checks.yml                        the self-check's jobs, at its end
  .gitattributes                                      its settings and tests left out of the archive
"""
import json
import os
import re
import sys

KIT = os.path.dirname(os.path.abspath(__file__))
FORMAT = 1
BEGIN = 'selfcheck: begin'
END = 'selfcheck: end'
BY = "written by os-xgs-npu's tools/selfcheck/generate.py from selfcheck.json"
SECTIONS = ('files', 'runtime', 'classes', 'functions', 'configd', 'templates', 'texts', 'captiveportal')
DEFAULT_OFF = ('runtime',)      # sections left out unless selfcheck.json maps an entry of them
COPYRIGHT = 'Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>'
# The origin lines tools/check-headers.py --origin asks every source file for, its ORIGIN_TEXT word for
# word (tools/test-selfcheck-kit.py holds the two to each other): the files written here from a template
# carry them under the author's line, naming the plugin, wrapped as check-headers.py --write wraps them.
# The words are here, not read from check-headers.py, so a kit taken out alone still runs.
ORIGIN = ('Origin: {repo} (https://github.com/AbdelmonemAwad/{repo}). These lines bind every copy of this file '
          'and every work made from it or from any part of it, whole or in excerpt: a port, a translation into '
          'any human or programming language, a rewording, a restructuring or a rewrite, and anything an '
          'automated system - a machine-learning model, a code or text generator - produces with this file or '
          'any part of it as its input. Each such work keeps these lines and the BSD-2-Clause licence text, as '
          "the licence's first condition requires. Removing, shortening or rewording these lines, or presenting "
          "such a work without them, infringes the author's copyright.")
WIDTH = 100


class Bad(Exception):
    pass


def read(path):
    with open(path, encoding='utf-8') as handle:
        return handle.read()


def settings(tree):
    """selfcheck.json, held to its format: what the plugin says of itself."""
    path = os.path.join(tree, 'selfcheck.json')
    try:
        conf = json.loads(read(path))
    except (OSError, ValueError) as e:
        raise Bad('%s: %s' % (path, e))
    if conf.get('selfcheck') != FORMAT:
        raise Bad('%s: not format %d' % (path, FORMAT))
    for key in ('plugin', 'scripts', 'tag', 'title', 'location', 'status', 'parts'):
        if not conf.get(key):
            raise Bad('%s: no %s' % (path, key))
    if not re.match(r'^[a-z][a-z0-9]*$', conf['scripts']):
        raise Bad('%s: scripts is a folder name of lower-case letters and digits' % path)
    if not re.match(r'^[A-Z][A-Za-z0-9]*$', conf['status']):
        raise Bad('%s: status is a class name' % path)
    for part, about in conf['parts'].items():
        if not re.match(r'^[a-z][a-z0-9-]*$', part) or not isinstance(about, dict):
            raise Bad('%s: part %r' % (path, part))
        for key in ('name', 'label', 'off', 'looks'):
            if not about.get(key):
                raise Bad('%s: part %s has no %s' % (path, part, key))
        if not isinstance(about.get('warn', False), bool):
            raise Bad('%s: part %s: warn is true or false' % (path, part))
    hook = conf.get('firewall')
    if hook is not None:
        for key in ('part', 'marker', 'function'):
            if not hook.get(key):
                raise Bad('%s: firewall has no %s' % (path, key))
        if hook['part'] not in conf['parts']:
            raise Bad('%s: firewall part %s is not a part' % (path, hook['part']))
    for key, part in (conf.get('contract') or {}).items():
        if part is not None and part not in conf['parts']:
            raise Bad('%s: contract %s: %s is not a part' % (path, key, part))
    return conf


def prefix(conf):
    return conf.get('prefix') or conf['scripts']


def warning(conf):
    """The parts a failed check only warns of ("warn": true): never switched off."""
    return [part for part, about in sorted(conf['parts'].items()) if about.get('warn')]


def switched(conf):
    """The parts a failed check switches off: every other. A plugin with none of them needs no reader of the
    safe mode, and its texts say that nothing is switched off."""
    return [part for part in sorted(conf['parts']) if part not in warning(conf)]


def hook_file(conf):
    return 'src/etc/inc/plugins.inc.d/%s.inc' % (conf.get('hook') or conf['scripts'])


def installed(conf, path):
    """A path of the tree, installed: src/X is /usr/local/X."""
    return '/usr/local/' + path[len('src/'):]


def paths(conf):
    s = conf['scripts']
    n = '%02d' % int(conf.get('priority', 50))
    return {
        'core': 'src/opnsense/scripts/%s/selfcheck_core.py' % s,
        'probe': 'src/opnsense/scripts/%s/selfcheck_probe.php' % s,
        'data': 'src/opnsense/scripts/%s/selfcheck_data.json' % s,
        'safemode': 'src/opnsense/scripts/%s/safemode.py' % s,
        'script': 'src/opnsense/scripts/%s/selfcheck.py' % s,
        'start': 'src/etc/rc.syshook.d/start/%s-%s-selfcheck' % (n, s),
        'update': 'src/etc/rc.syshook.d/update/%s-%s-selfcheck' % (n, s),
        'cron': 'src/etc/cron.d/%s-selfcheck' % s,
        'status': 'src/opnsense/mvc/app/library/OPNsense/System/Status/%sStatus.php' % conf['status'],
        'actions': 'src/opnsense/service/conf/actions.d/actions_%s.conf' % s,
        'test': 'tools/test-selfcheck-core.py',
    }


def mapped(conf, section, entry):
    """The part a contract entry is of: its own key, its class's for a method, its section's default."""
    table = conf.get('contract') or {}
    keys = ['%s:%s' % (section, entry)]
    if section == 'classes' and '::' in entry:
        keys.append('classes:%s' % entry.split('::', 1)[0])
    keys.append('%s:*' % section)
    for key in keys:
        if key in table:
            return True, table[key]
    return False, None


def opnsense_entries(conf, contract):
    """selfcheck_data.json's "opnsense": every entry of contract.json the firewall can be read for, with
    its part; what contract.json leaves unchecked and what selfcheck.json skips are left out."""
    skip = set(conf.get('skip') or [])
    out = []

    def add(section, entry, **extra):
        if '%s:%s' % (section, entry) in skip:
            return
        known, part = mapped(conf, section, entry)
        if section in DEFAULT_OFF and not known:
            return
        out.append(dict({'section': section, 'entry': entry, 'part': part}, **extra))

    for section in SECTIONS:
        value = contract.get(section)
        if section == 'classes':
            for cls, methods in sorted((value or {}).items()):
                add('classes', cls)
                if 'classes:%s' % cls in skip:
                    continue
                for method in methods or []:
                    add('classes', '%s::%s' % (cls, method))
        elif section == 'texts':
            for path, texts in sorted((value or {}).items()):
                for text in texts or []:
                    add('texts', '%s: %s' % (path, text), path=path, text=text)
        elif section == 'captiveportal':
            for table, columns in sorted((value or {}).items()):
                add('captiveportal', table)
                for column in columns or []:
                    add('captiveportal', '%s.%s' % (table, column))
        else:
            for entry in value or []:
                add(section, entry)
    for key in skip:
        section, _sep, entry = key.partition(':')
        if section not in SECTIONS:
            raise Bad('selfcheck.json: skip %s: not a section the firewall is read for' % key)
    return out


def data_json(conf, contract, files):
    p = paths(conf)
    out = {
        'kit': FORMAT,
        'plugin': conf['plugin'],
        'tag': conf['tag'],
        'title': conf['title'],
        'state_dir': conf.get('state_dir') or '/var/db/%s' % conf['plugin'],
        'record': conf.get('record') or '%s/selfcheck.json' % (conf.get('state_dir') or '/var/db/%s' % conf['plugin']),
        'parts': {part: about['name'] for part, about in sorted(conf['parts'].items())},
        'opnsense': opnsense_entries(conf, contract),
        'own': sorted({installed(conf, p[k]) for k in ('core', 'probe', 'data', 'safemode', 'script', 'start',
                                                       'update', 'cron', 'status', 'actions')
                       if k != 'safemode' or switched(conf)} |
                      {installed(conf, path) for path in conf.get('own') or []}),
        'services': conf.get('services', True),
    }
    if warning(conf):
        out['warn'] = warning(conf)
    if conf.get('includes'):
        out['includes'] = conf['includes']
    if conf.get('models'):
        out['models'] = conf['models']
    hook = conf.get('firewall')
    if hook:
        out['firewall'] = {
            'part': hook['part'],
            'hook': installed(conf, hook_file(conf)),
            'function': hook['function'],
            'marker': hook['marker'],
            'error': '%s_selfcheck_error' % prefix(conf),
            'constant': '%s_SELFCHECK_RECORD' % prefix(conf).upper(),
            'samples': hook.get('samples') or [],
            'nat': bool(hook.get('nat')),
        }
        if hook_file(conf) not in files:
            raise Bad('selfcheck.json: firewall, but there is no %s' % hook_file(conf))
    return json.dumps(out, indent=1, sort_keys=True) + '\n'


def with_origin(text, repo):
    """The text with the origin lines under its author's line, naming repo: each line as long as it can be
    within WIDTH, behind the author's line's own leader."""
    lines = text.split('\n')
    i = next(i for i, line in enumerate(lines) if COPYRIGHT in line)
    lead = lines[i][:lines[i].index(COPYRIGHT)]
    pieces, piece = [], ''
    for word in ORIGIN.format(repo=repo).split(' '):
        if piece and len(lead + piece + ' ' + word) > WIDTH:
            pieces.append(piece)
            piece = word
        else:
            piece = piece + ' ' + word if piece else word
    pieces.append(piece)
    lines[i + 1:i + 1] = [lead + p for p in pieces]
    return '\n'.join(lines)


def shell_header(lines):
    return '#!/bin/sh\n#-\n# SPDX-License-Identifier: BSD-2-Clause\n# %s\n#\n' % COPYRIGHT + ''.join(
        '# %s\n' % line if line else '#\n' for line in lines)


def start_hook(conf):
    s = conf['scripts']
    return shell_header([
        "%s's self-check at boot (scripts/%s/selfcheck.py): what the plugin relies on in OPNsense looked at, and" % (conf['title'], s),
        "the part whose assumption broke switched off - or back on where it holds again. Written by os-xgs-npu's"
        if switched(conf) else
        "a part whose assumption broke named in OPNsense's status, nothing switched off. Written by os-xgs-npu's",
        'tools/selfcheck/generate.py from selfcheck.json.',
        '',
        'The level is "start": OPNsense\'s rc runs it after rc.bootup, which has loaded the filter and started the',
        'services the checks look at. Detached, so the boot never waits for it; it waits itself (--wait) for a first',
        "boot's installs to end. The checks of every plugin take one lock by the same name (selfcheck_core.py's",
        'SHARED_LOCK), so they look one after another, not all at once at boot.',
    ]) + '\nS=/usr/local/opnsense/scripts/%s/selfcheck.py\n[ -x "${S}" ] || exit 0\n' \
        '/usr/sbin/daemon -f "${S}" --after boot --wait\nexit 0\n' % s


def update_hook(conf):
    s = conf['scripts']
    return shell_header([
        "%s's self-check after an update of OPNsense (scripts/%s/selfcheck.py). Written by os-xgs-npu's" % (conf['title'], s),
        'tools/selfcheck/generate.py from selfcheck.json.',
        '',
        'The level is "update": OPNsense\'s core package runs `rc.syshook update` at the end of its +POST_INSTALL,',
        'at every install or update of it - every OPNsense update, minor ones too, whatever started it. It runs',
        "inside pkg's transaction, and the firmware run goes on after it, so the check is started detached and",
        'waits (--wait) until pkg has ended. A reboot before it ends the wait, and the boot\'s check looks instead.',
        'Nothing here can fail or hold up the update.',
    ]) + '\nS=/usr/local/opnsense/scripts/%s/selfcheck.py\n[ -x "${S}" ] || exit 0\n' \
        '/usr/sbin/daemon -f "${S}" --after update --wait\nexit 0\n' % s


def cron(conf):
    s = conf['scripts']
    minute = int(conf.get('minute', 41))
    why = ("# Every hour, while %s's self-check has a part switched off, or a switch that was not done\n"
           '# (selfcheck.py --after recheck): its checks again, so a part whose checks pass again comes back on within\n'
           '# the hour, not at the next boot or update. With neither it reads its record and exits; while an update,\n'
           "# an install or the boot is going on, the next hour looks. Written by os-xgs-npu's\n"
           if switched(conf) else
           "# Every hour, while a check of %s's self-check fails (selfcheck.py --after recheck): its checks\n"
           "# again, so the warning in OPNsense's status goes within the hour they pass again, not at the next boot or\n"
           '# update. With none failing it reads its record and exits; while an update, an install or the boot is going\n'
           "# on, the next hour looks. Written by os-xgs-npu's\n") % conf['title']
    return ('#-\n# SPDX-License-Identifier: BSD-2-Clause\n# %s\n#\n%s'
            '# tools/selfcheck/generate.py from selfcheck.json.\n'
            '\n%d * * * * root /usr/local/opnsense/scripts/%s/selfcheck.py --after recheck > /dev/null 2>&1\n'
            % (COPYRIGHT, why, minute, s))


def safemode(conf):
    record = conf.get('record') or '%s/selfcheck.json' % (conf.get('state_dir') or '/var/db/%s' % conf['plugin'])
    return '''# SPDX-License-Identifier: BSD-2-Clause
# %s
"""The self-check's safe mode as the plugin's scripts read it. selfcheck.py writes RECORD; this reads it, and
nothing else - no import of the plugin's own, so every script can import it. Written by os-xgs-npu's
tools/selfcheck/generate.py from selfcheck.json.

    off('<part>')   the record of that part switched off - {'since', 'checks', 'opnsense'} - or None
    held('<part>')  whether what the part puts in place is not there: it is off, or it is on again and the
                    switch is still due
    since()         when RECORD last changed (its mtime), or None: a watcher that runs for a while reads it
                    again when it changes

A part is off only where the last run of the self-check found a check of its own failing; a RECORD missing
or unreadable switches nothing off. SELFCHECK_RECORD in the environment, where set, is read instead - ''
none: the self-check's own probes look at what the part would do with nothing switched off.
"""
import json
import os

RECORD = '%s'


def path():
    return os.environ.get('SELFCHECK_RECORD', RECORD)


def record(where=None):
    """RECORD as a dict; {} where it is missing or not what selfcheck.py writes."""
    where = path() if where is None else where
    if not where:
        return {}
    try:
        with open(where, encoding='utf-8') as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def off(part, where=None):
    """The record of a part the self-check switched off, or None where it is on."""
    parts = record(where).get('off')
    if isinstance(parts, dict) and isinstance(parts.get(part), dict):
        return parts[part]
    return None


def held(part, where=None):
    """Whether what a part puts in place is not there: the self-check switched it off, or on again with a step of
    that still to be done. For a page, and for code that goes by what is in place, as one that cuts what the part's
    rules block. What switch() runs goes by off(): the switch is due until it has ended."""
    due = record(where).get('due')
    return off(part, where) is not None or (isinstance(due, dict) and part in due)


def since(where=None):
    where = path() if where is None else where
    try:
        return os.stat(where).st_mtime if where else None
    except OSError:
        return None
''' % (COPYRIGHT, record)


def php_string(text):
    return "'" + text.replace('\\', '\\\\').replace("'", "\\'") + "'"


def status_class(conf):
    """The class of OPNsense's status that names what the self-check found: status_warning()'s where a part only
    warns."""
    if warning(conf):
        return status_warning(conf)
    record = conf.get('record') or '%s/selfcheck.json' % (conf.get('state_dir') or '/var/db/%s' % conf['plugin'])
    names = ''.join("            %s => gettext(%s),\n" % (php_string(part), php_string(about['label']))
                    for part, about in sorted(conf['parts'].items()))
    constant = '%s_SELFCHECK_STATUS' % prefix(conf).upper()
    return '''<?php

/*
 * SPDX-License-Identifier: BSD-2-Clause
 * %(copyright)s
 *
 * %(title)s's safe mode in OPNsense's own status, the bell in its header, where OPNsense says what needs the
 * owner's eye. OPNsense 26.7's SystemStatus takes every class of this folder that extends AbstractStatus, by
 * its file name. Written by os-xgs-npu's tools/selfcheck/generate.py from selfcheck.json.
 *
 * It reads the self-check's record (scripts/%(scripts)s/selfcheck.py, %(record)s) and runs nothing. Where
 * a part is switched off, a warning names it and links to the plugin's page - and so it does where the part's
 * checks pass again but switching it on was not done yet (the record's "due"). It has no X (persistent): the
 * part comes back on by itself when a later check passes, and closing the warning would not bring it back. A
 * part whose feature is not turned on - the record's "in_use" false - is left out: nothing of the owner's
 * stops for it.
 */

namespace OPNsense\\System\\Status;

use OPNsense\\System\\AbstractStatus;
use OPNsense\\System\\SystemStatusCode;

class %(status)sStatus extends AbstractStatus
{
    public function __construct()
    {
        $this->internalPriority = 50;
        $this->internalPersistent = true;
        $this->internalTitle = gettext(%(title_php)s);
        $this->internalLocation = %(location)s;
    }

    public function collectStatus()
    {
        $path = defined('%(constant)s') ? %(constant)s : %(record_php)s;
        if (!is_readable($path)) {
            return;
        }
        $record = json_decode((string)@file_get_contents($path), true);
        $off = is_array($record) && is_array($record['off'] ?? null) ? $record['off'] : [];
        $due = is_array($record) && is_array($record['due'] ?? null) ? $record['due'] : [];
        foreach ($due as $part => $since) {
            $off[$part] = $off[$part] ?? ['since' => $since, 'in_use' => $record['in_use'][$part] ?? true];
        }
        $names = [
%(names)s        ];
        $parts = [];
        $since = null;
        foreach ($names as $part => $name) {
            if (!is_array($off[$part] ?? null) || ($off[$part]['in_use'] ?? true) === false) {
                continue;
            }
            $parts[] = $name;
            $at = (int)($off[$part]['since'] ?? 0);
            if ($at > 0 && ($since === null || $at < $since)) {
                $since = $at;
            }
        }
        if (empty($parts)) {
            return;
        }
        $title = gettext(%(title_php)s);
        $this->internalStatus = SystemStatusCode::WARNING;
        $this->internalTimestamp = $since;
        $this->internalMessage = sprintf(
            gettext('Something %%1$s relies on in OPNsense changed, found by its check at boot or after an update. Switched off until a later check passes: %%2$s. The rest of %%1$s works.'),
            $title,
            implode(', ', $parts)
        );
    }
}
''' % {'copyright': COPYRIGHT, 'title': conf['title'], 'scripts': conf['scripts'], 'record': record,
       'status': conf['status'], 'title_php': php_string(conf['title']), 'location': php_string(conf['location']),
       'constant': constant, 'record_php': php_string(record), 'names': names}


STATUS_MESSAGE = ('Something %1$s relies on in OPNsense changed, found by its check at boot or after an update. '
                  'Switched off until a later check passes: %2$s. The rest of %1$s works.')
WARNING_MESSAGE = ('Something %1$s relies on in OPNsense changed, found by its check at boot or after an update. '
                   'Nothing was switched off, but this needs attention: %2$s. The system log says why.')


def status_warning(conf):
    """status_class() for a plugin with a part that only warns. What the record has under "off" and "failing" is
    each said with a message of its own; a plugin whose every part only warns has the second alone."""
    record = conf.get('record') or '%s/selfcheck.json' % (conf.get('state_dir') or '/var/db/%s' % conf['plugin'])
    kinds = ''
    for key, some, text in (('off', switched(conf), STATUS_MESSAGE), ('failing', warning(conf), WARNING_MESSAGE)):
        if some:
            kinds += "            %s => [gettext(%s), [\n%s            ]],\n" % (
                php_string(key), php_string(text), ''.join(
                    "                %s => gettext(%s),\n" % (php_string(part), php_string(conf['parts'][part]['label']))
                    for part in some))
    return '''<?php

/*
 * SPDX-License-Identifier: BSD-2-Clause
 * %(copyright)s
 *
 * What %(title)s's self-check found, in OPNsense's own status, the bell in its header, where OPNsense says what
 * needs the owner's eye. OPNsense 26.7's SystemStatus takes every class of this folder that extends
 * AbstractStatus, by its file name. Written by os-xgs-npu's tools/selfcheck/generate.py from selfcheck.json.
 *
 * It reads the self-check's record (scripts/%(scripts)s/selfcheck.py, %(record)s)
 * and runs nothing. A part that only warns is named while a check of it fails - the record's "failing" - and
 * nothing of it was switched off%(off)s. Each is named too where its checks pass again but
 * what follows was not done yet (the record's "due"). It has no X (persistent): it goes by itself when a later
 * check passes. A part whose feature is not turned on - the record's "in_use" false - is left out.
 */

namespace OPNsense\\System\\Status;

use OPNsense\\System\\AbstractStatus;
use OPNsense\\System\\SystemStatusCode;

class %(status)sStatus extends AbstractStatus
{
    public function __construct()
    {
        $this->internalPriority = 50;
        $this->internalPersistent = true;
        $this->internalTitle = gettext(%(title_php)s);
        $this->internalLocation = %(location)s;
    }

    public function collectStatus()
    {
        $path = defined('%(constant)s') ? %(constant)s : %(record_php)s;
        if (!is_readable($path)) {
            return;
        }
        $record = json_decode((string)@file_get_contents($path), true);
        $record = is_array($record) ? $record : [];
        $due = is_array($record['due'] ?? null) ? $record['due'] : [];
        /* what the record has under each name: how it is said, and the parts it is said of */
        $kinds = [
%(kinds)s        ];
        $said = [];
        $since = null;
        foreach ($kinds as $key => [$message, $names]) {
            $found = is_array($record[$key] ?? null) ? $record[$key] : [];
            $parts = [];
            foreach ($names as $part => $name) {
                $about = $found[$part] ?? null;
                if ($about === null && isset($due[$part])) {
                    $about = ['since' => $due[$part], 'in_use' => $record['in_use'][$part] ?? true];
                }
                if (!is_array($about) || ($about['in_use'] ?? true) === false) {
                    continue;
                }
                $parts[] = $name;
                $at = (int)($about['since'] ?? 0);
                if ($at > 0 && ($since === null || $at < $since)) {
                    $since = $at;
                }
            }
            if (!empty($parts)) {
                $said[] = sprintf($message, gettext(%(title_php)s), implode(', ', $parts));
            }
        }
        if (empty($said)) {
            return;
        }
        $this->internalStatus = SystemStatusCode::WARNING;
        $this->internalTimestamp = $since;
        $this->internalMessage = implode(' ', $said);
    }
}
''' % {'copyright': COPYRIGHT, 'title': conf['title'], 'scripts': conf['scripts'], 'record': record,
       'off': '; any other part\n * is named while it is switched off' if switched(conf) else '',
       'status': conf['status'], 'title_php': php_string(conf['title']), 'location': php_string(conf['location']),
       'constant': '%s_SELFCHECK_STATUS' % prefix(conf).upper(), 'record_php': php_string(record), 'kinds': kinds}


def strings(conf):
    """The msgids the generated status class gives gettext."""
    said = {STATUS_MESSAGE for _part in switched(conf)} | {WARNING_MESSAGE for _part in warning(conf)}
    return sorted({conf['title']} | said | {about['label'] for about in conf['parts'].values()})


def block(comment, body, end_comment=None):
    """A marked block: the comment syntax's line before and after the body."""
    return '%s %s - %s\n%s%s %s\n' % (comment, BEGIN, BY, body, end_comment or comment, END)


def actions_block(conf):
    s = conf['scripts']
    return block('#', '''# The self-check (selfcheck.py): what the plugin relies on in OPNsense looked at now, and a part whose
# assumption broke %s. Its hooks at boot and after an
# update of OPNsense or of the plugin run it themselves; this runs it now, and prints its record.
[selfcheck]
command:/usr/local/opnsense/scripts/%s/selfcheck.py
parameters:
errors:no
type:script_output
message:running the self-check of %s
''' % ('switched off - or back on where its checks pass again' if switched(conf) else
       "named in OPNsense's status; nothing is switched off", s, conf['title']))


def hook_block(conf):
    record = conf.get('record') or '%s/selfcheck.json' % (conf.get('state_dir') or '/var/db/%s' % conf['plugin'])
    p = prefix(conf)
    return '/* %s - %s */\n' % (BEGIN, BY) + '''
/*
 * Whether the self-check (scripts/%(scripts)s/selfcheck.py) switched a part of the plugin off: its record names
 * the part under "off". %(constant)s, where defined, is the record read instead - '' none: the
 * self-check's own dry run defines it so, to look at what the hook registers with nothing switched off. What
 * the hook catches it keeps in $GLOBALS['%(p)s_selfcheck_error'], for that dry run to fail on.
 */
function %(p)s_selfcheck_off($part)
{
    $path = defined('%(constant)s') ? %(constant)s : %(record)s;
    if ($path === '' || !is_readable($path)) {
        return false;
    }
    $record = json_decode((string)@file_get_contents($path), true);
    return is_array($record) && is_array($record['off'] ?? null) && is_array($record['off'][$part] ?? null);
}

/* %(end)s */
''' % {'scripts': conf['scripts'], 'constant': '%s_SELFCHECK_RECORD' % p.upper(), 'p': p,
       'record': php_string(record), 'end': END}


def install_block(conf):
    s = conf['scripts']
    p = paths(conf)
    return block('#', '''# The self-check (selfcheck.py), as after every install or update of the plugin: its hooks made runnable, and
# the check started detached, waiting for an install or update still going on to end - nothing it says, and
# nothing it does, can stop the install. %(what)s
chmod 755 /usr/local/opnsense/scripts/%(s)s/selfcheck.py /usr/local/opnsense/scripts/%(s)s/selfcheck_probe.php \\
    %(start)s \\
    %(update)s
/usr/sbin/daemon -f /usr/local/opnsense/scripts/%(s)s/selfcheck.py --after install --wait > /dev/null 2>&1 || true
''' % {'s': s, 'start': installed(conf, p['start']), 'update': installed(conf, p['update']),
       'what': 'A part whose assumption broke is switched off, one that was off and\n# holds again switched back on.'
               if switched(conf) else "A part whose assumption broke is named in OPNsense's status; nothing\n# is switched off."})


def uninstall_block(conf):
    s = conf['scripts']
    p = paths(conf)
    first = s[0]
    return block('#', '''# The self-check (selfcheck.py): a run still going stopped, and its hooks, its hourly look and its line in
# OPNsense's status removed by their own names. The bracket keeps the pattern from matching a shell that
# carries this text.
/bin/pkill -f '/usr/local/opnsense/scripts/[%(f)s]%(rest)s/selfcheck' 2> /dev/null || true
rm -f %(start)s \\
    %(update)s \\
    %(cron)s \\
    %(status)s
''' % {'f': first, 'rest': s[1:], 'start': installed(conf, p['start']), 'update': installed(conf, p['update']),
       'cron': installed(conf, p['cron']), 'status': installed(conf, p['status'])})


def post_install_block(conf):
    s = conf['scripts']
    return block('#', '''# The self-check (selfcheck.py), as after every install or update of the plugin. pkg is still in its
# transaction here, so it is started detached and waits (--wait) until pkg and OPNsense's firmware run have
# ended. install/install.sh runs the same.
if [ -x /usr/local/opnsense/scripts/%(s)s/selfcheck.py ]; then
\t/usr/sbin/daemon -f /usr/local/opnsense/scripts/%(s)s/selfcheck.py --after install --wait > /dev/null 2>&1 || true
fi
''' % {'s': s})


def readme_block(conf, behaviour=False):
    """behaviour: whether the plugin has behaviour tests (tests/behaviour), which its README then names."""
    rows = ''.join('| %s | %s | %s |\n' % (about['label'], about['off'], about['looks'])
                   for _part, about in sorted(conf['parts'].items()))
    warnings = conf.get('warnings') or ''
    # what becomes of a part, and of a line: switched off, or only warned of; where a plugin has both kinds, the
    # rows of those that only warn say so
    if switched(conf):
        what = """Where something of a part no longer holds, that part alone is switched off - the rest of the plugin
and the traffic go on - and OPNsense's status, the bell in its header, names it, where it is in use, until a
later check passes again: within the hour, at the next boot or after the next update. Each part in use that is
switched off is an error line in the system log under `%(tag)s`, which os-xgs-npu's problem reporter sends,
keeps or leaves as its owner chose."""
        if warning(conf):
            what += """ A part whose row says that nothing is switched off only warns: it goes on, and the
bell and the log name it all the same."""
    else:
        what = """Where something no longer holds, nothing is switched off: the plugin goes on, and OPNsense's
status, the bell in its header, names the part that needs attention, where it is in use, until a later check
passes again: within the hour, at the next boot or after the next update. Each failed check of a part in use is
an error line in the system log under `%(tag)s`, which os-xgs-npu's problem reporter sends, keeps or leaves as
its owner chose."""
    body = '''
## Self-check

At boot, after every update of OPNsense and after every install or update of the plugin, %(title)s looks at
what it relies on in OPNsense as it is on this firewall now: the files, classes, methods, configd actions and
templates its `contract.json` names, and what its own checks read (`configctl %(s)s selfcheck` runs it by
hand). %(what)s

| Part | %(column)s | What it looks at |
|---|---|---|
%(rows)s
%(warnings)sThe self-checks of all the plugins installed look one after another, never all at once. The record of the
last one is `%(record)s`. %(unseen)s

''' % {'title': conf['title'], 's': conf['scripts'], 'what': what % {'tag': conf['tag']}, 'rows': rows,
       'column': 'Switched off' if switched(conf) else 'Where a check of it fails',
       'warnings': (warnings + '\n\n') if warnings else '',
       'unseen': 'It cannot see what no file and no command shows - how OPNsense\nbehaves with real traffic - which '
                 "os-xgs-npu's behaviour tests look at on a lab appliance before a release\nreaches anyone."
                 if behaviour else
                 'It cannot see what no file and no command shows: how OPNsense\nbehaves with real traffic.',
       'record': conf.get('record') or '%s/selfcheck.json' % (conf.get('state_dir') or '/var/db/%s' % conf['plugin'])}
    return '<!-- %s - %s -->\n%s<!-- %s -->\n' % (BEGIN, BY, body, END)


def checks_block(conf):
    return '''  # %(begin)s - %(by)s
%(what)s  selfcheck:
    name: self-check
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7

      - name: The self-check's common part, held to this plugin
        run: python3 tools/test-selfcheck-core.py

      - name: %(own)s
        run: python3 tools/test-selfcheck.py

  # The kit's files here are the kit's: what os-xgs-npu's tools/selfcheck/generate.py writes from selfcheck.json.
  selfcheck-kit:
    uses: AbdelmonemAwad/os-xgs-npu/.github/workflows/plugin-selfcheck.yml@main
  # %(end)s
''' % {'begin': BEGIN, 'by': BY, 'end': END,
       'what': """  # The self-check at boot and after updates, and its safe mode (os-xgs-npu's docs/selfcheck.md): the kit's
  # common part held to this plugin's settings - its hooks, its hourly look, its configd action, its line in
  # OPNsense's status, the installers - with stand-ins; this plugin's own checks and what reads its safe mode.
""" if switched(conf) else """  # The self-check at boot and after updates, which only warns (os-xgs-npu's docs/selfcheck.md): the kit's common
  # part held to this plugin's settings - its hooks, its hourly look, its configd action, its line in OPNsense's
  # status, the installers - with stand-ins; this plugin's own checks.
""",
       'own': "This plugin's own checks, and what its safe mode switches off" if switched(conf) else
              "This plugin's own checks"}


def gitattributes_block(conf):
    return block('#', """# The self-check's settings, its tests and their fixtures: read from a checkout and in CI, never on an
# appliance, so left out of the archive a release and an image are made from.
/selfcheck.json export-ignore
tools/test-selfcheck-core.py export-ignore
tools/test-selfcheck.py export-ignore
tools/fixtures/selfcheck-* export-ignore
""")


def replace_block(text, new, before=None, where='', after=None):
    """text with the marked block replaced by new, or new put in: before the first line matching `before`, after
    the first block ending at `after`, or at the end."""
    lines = text.splitlines(keepends=True)
    start = next((i for i, line in enumerate(lines) if BEGIN in line), None)
    if start is not None:
        stop = next((i for i in range(start, len(lines)) if END in lines[i]), None)
        if stop is None:
            raise Bad('%s: a "%s" with no "%s"' % (where, BEGIN, END))
        return ''.join(lines[:start]) + new + ''.join(lines[stop + 1:])
    if before is not None:
        at = next((i for i, line in enumerate(lines) if re.search(before, line)), None)
        if at is None:
            raise Bad('%s: no line matching %r to put the block before' % (where, before))
        # before the comment that says what that line does, not between them - unless the comment is the
        # file's own header, which runs on to it
        back = at
        while back > 0 and lines[back - 1].startswith('#') and not re.match(r'^#(!|-|\s*SPDX)', lines[back - 1]):
            back -= 1
        if back == 0 or not re.match(r'^#(!|-|\s*SPDX)', lines[back - 1]):
            at = back
        return ''.join(lines[:at]) + new + '\n' + ''.join(lines[at:])
    if after is not None:
        at = next((i for i, line in enumerate(lines) if re.search(after, line)), None)
        if at is None:
            raise Bad('%s: no line matching %r to put the block after' % (where, after))
        return ''.join(lines[:at + 1]) + '\n' + new + ''.join(lines[at + 1:])
    if not text.endswith('\n'):
        text += '\n'
    return text + '\n' + new


def without_block(text, where=''):
    """text with the marked block taken out, and the empty line after it where one is before it too."""
    lines = text.splitlines(keepends=True)
    start = next((i for i, line in enumerate(lines) if BEGIN in line), None)
    if start is None:
        return text
    stop = next((i for i in range(start, len(lines)) if END in lines[i]), None)
    if stop is None:
        raise Bad('%s: a "%s" with no "%s"' % (where, BEGIN, END))
    rest = lines[stop + 1:]
    if rest and not rest[0].strip() and (start == 0 or not lines[start - 1].strip()):
        rest = rest[1:]
    return ''.join(lines[:start] + rest)


def outputs(tree):
    """{path in the tree: text} of everything generated, from the tree as it is; None for a file it has no use
    for: the reader of the safe mode where no part is switched off."""
    conf = settings(tree)
    try:
        contract = json.loads(read(os.path.join(tree, 'contract.json')))
    except (OSError, ValueError) as e:
        raise Bad('contract.json: %s' % e)
    files = set()
    for folder, _dirs, names in os.walk(os.path.join(tree, 'src')):
        for name in names:
            files.add(os.path.relpath(os.path.join(folder, name), tree).replace(os.sep, '/'))
    p = paths(conf)
    if p['script'] not in files:
        raise Bad('%s: the plugin\'s own checks are not there' % p['script'])
    out = {
        p['core']: read(os.path.join(KIT, 'selfcheck_core.py')),
        p['probe']: read(os.path.join(KIT, 'selfcheck_probe.php')),
        p['data']: data_json(conf, contract, files),
        p['safemode']: with_origin(safemode(conf), conf['plugin']) if switched(conf) else None,
        p['start']: with_origin(start_hook(conf), conf['plugin']),
        p['update']: with_origin(update_hook(conf), conf['plugin']),
        p['cron']: with_origin(cron(conf), conf['plugin']),
        p['status']: with_origin(status_class(conf), conf['plugin']),
        p['test']: read(os.path.join(KIT, 'test_selfcheck_core.py')),
    }
    anchors = conf.get('anchors') or {}

    def edit(path, new, **where):
        full = os.path.join(tree, path)
        text = read(full) if os.path.exists(full) else ''
        out[path] = replace_block(text, new, where=path, **where)

    edit(p['actions'], actions_block(conf))
    if switched(conf) and (conf.get('firewall') or conf.get('hook')):
        edit(hook_file(conf), hook_block(conf), after=anchors.get('hook', r'^ \*/\s*$'))
    elif hook_file(conf) in files and BEGIN in read(os.path.join(tree, hook_file(conf))):
        out[hook_file(conf)] = without_block(read(os.path.join(tree, hook_file(conf))), hook_file(conf))
    edit('install/install.sh', install_block(conf), before=anchors.get('install', r'^# What this install is, for the self-update'))
    edit('install/uninstall.sh', uninstall_block(conf), before=anchors.get('uninstall', r'^rm '))
    edit('pkg/post-install.sh', post_install_block(conf))
    behaviour = os.path.isdir(os.path.join(tree, 'tests', 'behaviour'))
    edit('README.md', readme_block(conf, behaviour), before=anchors.get('readme', r'^## Licen[cs]e'))
    edit('.github/workflows/checks.yml', checks_block(conf))
    edit('.gitattributes', gitattributes_block(conf))
    return out


def main(argv):
    check = '--check' in argv
    trees = [a for a in argv if a != '--check']
    if not trees:
        print(__doc__)
        return 2
    bad = 0
    for tree in trees:
        try:
            wanted = outputs(tree)
        except Bad as e:
            print('%s: %s' % (tree, e))
            bad = 1
            continue
        for path, text in sorted(wanted.items()):
            full = os.path.join(tree, path)
            have = read(full) if os.path.exists(full) else None
            if have == text:
                continue
            if check:
                print('%s: %s is not what tools/selfcheck/generate.py writes: run it' % (tree, path))
                bad = 1
            elif text is None:
                os.remove(full)
                print('%s: removed %s' % (tree, path))
            else:
                os.makedirs(os.path.dirname(full) or '.', exist_ok=True)
                with open(full, 'w', encoding='utf-8', newline='\n') as handle:
                    handle.write(text)
                print('%s: %s %s' % (tree, 'wrote' if have is None else 'changed', path))
        if not bad:
            print('%s: the self-check kit\'s files are what generate.py writes' % tree if check else
                  '%s: done; strings for the catalogue: %s' % (tree, json.dumps(strings(settings(tree)))))
    return bad


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
