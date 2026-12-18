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
"""The record of an OPNsense update followed on an appliance - compat.json, the README's and
docs/guide/measured.md's badges, and the family's machine page - written from what the appliance said
of itself after the update (tools/collect-update-record.sh), or refused where that does not hold.

    record-update.py --name 'the XGS 136' --before before.txt --after after.txt [--dry-run]
    record-update.py --name 'the XGS 136' --no-before --after after.txt [--dry-run]

--name is how the pages call the appliance ("the second XGS 3300"); --before is the same script's
output from before the update, for the OPNsense and the kernel it ran and the front ports it had with
link. One of --before and --no-before is required: a record made without a before compares no front
ports, and with --no-before the record says so. The board is the one in compat.json whose assembly
number the appliance reports. Exit 0 when the record is written, or already says this; 2 when the
appliance's word does not hold, with every reason; 1 on a usage error.

WHY. After each update a person read kern.version, the module's stamp and install/verify.sh's summary
off each appliance and typed them into five files, and upstream.yml's issue asked for exactly that
("update compat.json"). A line typed by hand is a line that can be wrong, and a record that waits for
someone to type it is late. This writes the same lines from the appliance's own answers.

WHAT IT REFUSES. A host that does not run the kernel in /boot/kernel (a boot sent to kernel.old, or no
reboot since the update); a module not stamped for the kernel running, or not loaded; a heartbeat that
is not alive; install/verify.sh with a failure, or without "The chain is intact."; a follower whose last
run was for another kernel, or that recorded no build before the boot that runs it; fewer front ports
with link than before the update; a record from before the update that is not of the same appliance -
another assembly, model or driver - or was not taken before the boot the record after it was taken in,
or whose kernel is not the one the module kept from before the update (.prev) is stamped for; and a
before and an after with the same kernel and the same release of OPNsense, which is no update to
record. Two appliances of one model are told apart by nothing the records carry: which one each came
from is for whoever runs this to say, as --name says.

WHAT IT WRITES, for that board: its kernel, verified_on and verified_how in compat.json, the new
account first and the ones before it kept; its OPNsense, FreeBSD and kernel badges; and on its machine
page the line that says which OPNsense it runs and a paragraph of what was measured, under the ones
before it. compat.json's top-level fields - opnsense, upstream_release, freebsd, kern_version,
kern_osreldate, kernel_sources - move only once every board in it records the new kernel: they say
what the project is verified against, and upstream.yml closes its issue when upstream_release reaches
the release it raised it for.

BUILT OR TAKEN. The follower takes the signed prebuilt module from the module library where it has one
for the new kernel, and builds the module from the kernel's sources only where it has none; its own
record says "built" of both. collect-update-record.sh's module_from tells them apart, and the record
says which: until 2026-12-08 it said the follower built a module the library had given it, and that
each appliance fetched the kernel's sources, where none had (26.7.11, both boards). A record taken by
an older collect-update-record.sh carries no module_from, and is read as a build.

A RELEASE THAT KEEPS THE KERNEL. A record that refused a before and an after on the same kernel, and
wrote nothing where the board already recorded it, would never let upstream_release reach a release
whose kernel is the one before it, and upstream.yml's issue of that release would stay open until a
later one overtook it. So where the update kept the kernel the board records, and the release is a
later one than the board's, the board's account and its OPNsense badge move to the release, and so
do compat.json's opnsense and upstream_release once every board records that kernel; no kernel
paragraph is written, and on the XGS 3300's page the row of what it runs says the kernel was kept. Each
board records the release it was last seen on, as opnsense.
"""
import argparse
import datetime
import json
import os
import re
import sys
import textwrap

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
COMPAT = 'compat.json'
BADGE_PAGES = ('README.md', 'docs/guide/measured.md')
DRIVER_FAMILY = {'octep': 'OCTEON_TX', 'npuep': 'ARMADA'}

# Each family's badges, by the page each one links to: the XGS 136's OPNsense and FreeBSD badges link
# to compat.json, the XGS 3300's to its machine page; each kernel badge to the section that holds its
# measurement.
BADGE_LINKS = {
    'ARMADA': {'release': re.compile(r'href="(?:\.\./\.\./)?compat\.json"'),
               'kernel': re.compile(r'href="[^"]*armada\.md#building-and-running-it"')},
    'OCTEON_TX': {'release': re.compile(r'href="[^"]*xgs3300\.md#the-machine"'),
                  'kernel': re.compile(r'href="[^"]*xgs3300\.md#a-kernel-update-must-not-cost-the-front-ports"')},
}
PAGES = {'ARMADA': 'docs/families/armada.md', 'OCTEON_TX': 'docs/measurements/xgs3300.md'}
SECTIONS = {'ARMADA': '## Building and running it', 'OCTEON_TX': '## A kernel update must not cost the front ports'}
KERNEL = re.compile(r'^FreeBSD (\S+) stable/(\S+?)-n(\d+)-([0-9a-f]+)')


class Refused(Exception):
    pass


# ---------------------------------------------------------------- what the appliance said

def parse(text):
    """The KEY=value lines of collect-update-record.sh's output, with verify.sh's lines under 'verify'"""
    section, rec, verify = None, {}, []
    for line in text.splitlines():
        if line.startswith('#### '):
            section = line[5:].strip()
            continue
        if section == 'verify.sh':
            verify.append(line)
        elif section in ('record', 'verify.sh exit') and '=' in line:
            key, value = line.split('=', 1)
            rec[key.strip()] = value.strip()
    if rec.get('record') != '1':
        raise Refused('not the output of tools/collect-update-record.sh')
    rec['verify'] = verify
    summary = None
    for line in verify:
        m = re.match(r'\s*(\d+) passed, (\d+) failed, (\d+) worth a look', line)
        if m:
            summary = tuple(int(x) for x in m.groups())
    rec['summary'] = summary
    rec['intact'] = any(line.strip() == 'The chain is intact.' for line in verify)
    return rec


def kernel(version):
    """(release, branch, n, sha) of a kern.version: 15.1-RELEASE-p7, 26.7, 284337, 9d35d0d196e4"""
    m = KERNEL.match(version or '')
    if not m:
        raise Refused('no kernel to read in %r' % version)
    return m.group(1), m.group(2), m.group(3), m.group(4)


def token(version):
    """26.7-n284337, the part of a kernel's version that changes from one kernel to the next"""
    _, branch, n, _ = kernel(version)
    return '%s-n%s' % (branch, n)


def short(version):
    return 'n' + kernel(version)[2]


def patch(version):
    """p7 of 15.1-RELEASE-p7"""
    rel = kernel(version)[0]
    return rel.rsplit('-', 1)[-1] if '-p' in rel else rel


def release(opnsense):
    """26.7.10 of 'OPNsense 26.7.10p1 (amd64)' or of '26.7.9_1': the release, as opnsense/core tags it"""
    m = re.search(r'(\d+\.\d+(?:\.\d+)?)', opnsense or '')
    if not m:
        raise Refused('no OPNsense version to read in %r' % opnsense)
    return m.group(1)


def number(text):
    return int(text) if (text or '').isdigit() else None


def key(version):
    """26.7.10 as (26, 7, 10), to compare as releases compare"""
    return tuple(int(n) for n in re.findall(r'\d+', version or ''))


def later(a, b):
    """whether release a is a later one than release b"""
    return key(a) > key(b)


def utc(seconds, fmt):
    return datetime.datetime.fromtimestamp(seconds, datetime.timezone.utc).strftime(fmt)


def judge(after, before=None, no_before=False):
    """Every reason the record cannot be written from these, or []"""
    why = []
    run = after.get('kern_version', '')
    if not KERNEL.match(run):
        why.append('no kernel version in the record')
        return why
    if after.get('boot_kernel') != run:
        why.append('the host runs %s, not the kernel in /boot/kernel (%s): a boot sent to kernel.old, or no '
                   'reboot since the update' % (run, after.get('boot_kernel') or 'unread'))
    driver = after.get('driver')
    if driver not in DRIVER_FAMILY:
        why.append('no driver module installed')
    else:
        if after.get('module_stamp') != run:
            why.append('%s.ko is built for %s, not for the kernel running' % (driver, after.get('module_stamp') or
                                                                              'no kernel (no stamp)'))
        if after.get('module_loaded') != '1':
            why.append('%s is not loaded' % driver)
        if after.get('heartbeat') not in ('alive', ''):
            why.append("the coprocessor's fast path is %s, not alive" % after.get('heartbeat'))
    if after.get('verify_exit') != '0' or not after['summary'] or after['summary'][1] != 0:
        why.append('install/verify.sh did not pass: exit %s, %s' % (
            after.get('verify_exit'), '%d passed, %d failed' % after['summary'][:2] if after['summary'] else
            'no summary'))
    elif not after['intact']:
        why.append('install/verify.sh did not say "The chain is intact."')
    if after.get('follow_target') != run or after.get('follow_result') not in ('ok', 'built'):
        why.append("the follower's last run was %s for %s, not for the kernel running" % (
            after.get('follow_result') or 'not recorded', after.get('follow_target') or 'no kernel'))
    built, booted = number(after.get('follow_built_at')), number(after.get('booted'))
    if built is None or booted is None:
        why.append('no time recorded of the build, or of the boot')
    elif built >= booted:
        why.append('the module was built after the boot that runs it')
    if before is None:
        if not no_before:
            why.append('no record from before the update, so nothing compares the front ports with link: give '
                       '--before, or --no-before, which the record then says')
        return why
    for field in ('assembly', 'model', 'driver'):
        if before.get(field) != after.get(field):
            why.append('the record from before the update is of another appliance: %s %s, and %s after' % (
                field, before.get(field) or 'unread', after.get(field) or 'unread'))
    taken, booted = number(before.get('taken_at')), number(after.get('booted'))
    if taken is None or booted is None or taken >= booted:
        why.append('the record from before the update was not taken before the boot the one after it was taken in')
    if before.get('kern_version') == run:
        try:
            same = not later(release(after.get('opnsense')), release(before.get('opnsense')))
        except Refused:
            same = True
        if same:
            why.append('the record before the update has the same kernel and the same release of OPNsense: no '
                       'update to record')
    elif after.get('module_prev_stamp') != before.get('kern_version'):
        why.append('the module kept from before the update (%s.ko.prev) is stamped %s, and the record from before '
                   'the update ran %s' % (driver, after.get('module_prev_stamp') or 'for no kernel',
                                          before.get('kern_version') or 'no kernel'))
    b, a = number(before.get('ports_active')), number(after.get('ports_active'))
    if b is not None and (a is None or a < b):
        why.append('%s front ports with link after the update, %d before' % (a if a is not None else 'no', b))
    return why


# ---------------------------------------------------------------- the record

def board_of(compat, after):
    """The board in compat.json of the appliance's family and assembly number - AMDA0202 of the
    AMDA0202-0004 compat.json names, as models.py reads it without the revision"""
    family = DRIVER_FAMILY[after['driver']]
    assembly = after.get('assembly', '')
    base = re.match(r'AMDA\d{4}', assembly)
    for i, b in enumerate(compat['boards']):
        if b.get('family') == family and base and (b.get('assembly') or '').startswith(base.group(0)):
            return i
    raise Refused('no board in compat.json with assembly %s and family %s' % (assembly or 'unread', family))


def kernels(prev, run):
    """how the pages say the kernel moved: under the same label, or from one label to another"""
    if patch(prev) == patch(run):
        return 'a new kernel under the same label - %s, from %s to %s' % (patch(run), short(prev), short(run))
    return 'the kernel from %s (%s) to %s (%s)' % (patch(prev), short(prev), patch(run), short(run))


def ports(after, before, same, other):
    a = int(after['ports_active'])
    if before is None:
        return '%d front ports with link, compared with nothing: no record from before the update' % a
    b = number(before.get('ports_active'))
    if b is None:
        return '%d front ports with link' % a
    return (same % a) if a == b else other % (a, b)


def facts(after, before, compat):
    run = after['kern_version']
    prev = after.get('module_prev_stamp') or ''
    if not KERNEL.match(prev):
        raise Refused('no previous build kept beside the module (%s.ko.prev.kernel), so nothing says which kernel '
                      'it followed from' % after['driver'])
    f = {
        'run': run, 'prev': prev, 'rel': release(after.get('opnsense')),
        'from': release(before['opnsense']) if before and before.get('opnsense') else compat['opnsense'],
        'date': utc(int(after['taken_at']), '%Y-%m-%d'),
        'built': utc(int(after['follow_built_at']), '%H:%M:%S'),
        'booted': utc(int(after['booted']), '%H:%M:%S'),
        'driver': after['driver'], 'passed': after['summary'][0], 'failed': after['summary'][1],
        'kernels': kernels(prev, run),
        # the signed prebuilt module the follower took from the module library, or one it built here
        'library': after.get('module_from') == 'library',
    }
    return f


def esc(text):
    """a badge's text as shields.io takes it in a path: - doubled, _ doubled, spaces as %20"""
    return text.replace('-', '--').replace('_', '__').replace(' ', '%20')


def badges(text, family, rel, freebsd, ktoken):
    links = BADGE_LINKS[family]
    out = []
    for line in text.split('\n'):
        if links['release'].search(line) and 'alt="OPNsense ' in line:
            line = re.sub(r'alt="OPNsense [^"]+"', 'alt="OPNsense %s"' % rel, line)
            line = re.sub(r'/badge/OPNsense-[0-9.]+-', '/badge/OPNsense-%s-' % esc(rel), line)
        elif links['release'].search(line) and 'alt="FreeBSD ' in line:
            line = re.sub(r'alt="FreeBSD [^"]+"', 'alt="FreeBSD %s"' % freebsd, line)
            line = re.sub(r'/badge/FreeBSD-\S+?-([0-9a-f]{6})\.svg', '/badge/FreeBSD-%s-\\1.svg' % esc(freebsd), line)
        elif links['kernel'].search(line) and 'alt="kernel ' in line:
            line = re.sub(r'alt="kernel [^,"]+,', 'alt="kernel %s,' % ktoken, line)
            line = re.sub(r'/badge/kernel-[0-9.]+--n[0-9]+%20', '/badge/kernel-%s%%20' % esc(ktoken), line)
        out.append(line)
    return '\n'.join(out)


def wrap(paragraph):
    return textwrap.fill(paragraph, width=100, break_long_words=False, break_on_hyphens=False)


def insert_after_last(text, section, starts, contains, paragraph):
    """text with paragraph put after the last paragraph of section that starts with starts and holds
    contains - and after the notes that correct it, paragraphs starting "Corrected on ", which follow
    it - or Refused where the section has none"""
    lines = text.split('\n')
    try:
        top = lines.index(section)
    except ValueError:
        raise Refused('no section %r' % section)
    end = next((i for i in range(top + 1, len(lines)) if lines[i].startswith('## ')), len(lines))
    last = None
    i = top + 1
    while i < end:
        if lines[i].startswith(starts) and (i == 0 or not lines[i - 1].strip()):
            j = i
            while j + 1 < end and lines[j + 1].strip():
                j += 1
            if contains in ' '.join(lines[i:j + 1]):
                last = j
            i = j + 1
        else:
            i += 1
    if last is None:
        raise Refused('no paragraph starting %r under %r to put the new one after' % (starts, section))
    while last + 2 < end and not lines[last + 1].strip() and lines[last + 2].startswith('Corrected on '):
        last += 2
        while last + 1 < end and lines[last + 1].strip():
            last += 1
    return '\n'.join(lines[:last + 1] + [''] + paragraph.split('\n') + lines[last + 1:])


def armada_page(text, f, name):
    # the persistence row: the release and the day the kernel was last followed, the ones before struck
    row = re.compile(r'(followed through \S+ to (?:~~[^~]+~~ )*)([0-9][0-9.]*)'
                     r'( \(\[measured\]\(#building-and-running-it\) on (?:~~[^~]+~~ )*)(\d{4}-\d{2}-\d{2})\)')
    text, n = row.subn(lambda m: '%s~~%s~~ %s%s~~%s~~ %s)' % (m.group(1), m.group(2), f['rel'], m.group(3),
                                                              m.group(4), f['date'])
                       if m.group(2) != f['rel'] else m.group(0), text, count=1)
    if n != 1:
        raise Refused('%s: no persistence row naming the release the kernel was followed to' % PAGES['ARMADA'])
    para = ('Measured again on %(date)s, on %(name)s: the update from OPNsense %(from)s to %(rel)s brought '
            '%(kernels)s. The follower %(made)s at %(built)s UTC, '
            'before the boot that brought the host up on it at %(booted)s - the %(nprev)s one kept as '
            '`npuep.ko.prev` with its stamp - and the host came up on %(nrun)s with the module loaded and '
            '%(ports)s; `install/verify.sh` then read %(passed)d passed, %(failed)d failed. The README\'s kernel '
            'badge carried ~~%(nprev)s~~ until that day.') % dict(f, name=name, nprev=short(f['prev']),
                                                                   nrun=short(f['run']),
                                                                   made=made(f, 'the module', '`/boot/kernel`', 'module'))
    return insert_after_last(text, SECTIONS['ARMADA'], 'Measured again on ', 'the update from OPNsense', wrap(para))


def octeon_page(text, f, name, before_rel):
    lines = text.split('\n')
    for i, line in enumerate(lines):
        if line.startswith('| operating system |') and line.endswith('and carry these since |'):
            lines[i] = line[:-len('since |')] + (
                '~~since~~ until %(date)s; OPNsense %(rel)s / `%(run)s`, read %(date)s after the update on %(name)s - '
                'the badges carried ~~%(before)s and %(nprev)s~~ until that day and carry these since |') % dict(
                f, name=name, before=before_rel, nprev=short(f['prev']))
            break
    else:
        raise Refused('%s: no "operating system" row ending "and carry these since |"' % PAGES['OCTEON_TX'])
    para = ('Measured on %(date)s, on %(name)s: the update from OPNsense %(from)s to %(rel)s brought %(kernels)s. '
            'The follower %(made)s at %(built)s UTC, before the boot '
            'that brought the host up on it at %(booted)s - the module\'s stamp read %(nrun)s afterwards and the '
            '%(nprev)s one was kept as `octep.ko.prev` - and the host came up with the module loaded and '
            '%(ports)s; `install/verify.sh` read %(passed)d passed, %(failed)d failed. The README\'s kernel badge '
            'carried ~~%(nprev)s~~ until that day.') % dict(f, name=name, nprev=short(f['prev']),
                                                             nrun=short(f['run']),
                                                             made=made(f, '`octep`', '`/boot/kernel`'))
    return insert_after_last('\n'.join(lines), SECTIONS['OCTEON_TX'], 'Measured on ', 'the update from OPNsense',
                             para)


def made(f, module, where, prebuilt=None):
    """what the follower did for the new kernel in where: took the signed prebuilt module from the module
    library - prebuilt, where that reads better after "the signed prebuilt" than module does - or built
    module on the appliance"""
    if f['library']:
        return 'took the signed prebuilt %s for the new kernel in %s from the module library' % (
            prebuilt or module, where)
    return 'built %s for the new kernel in %s' % (module, where)


def verified_how(f, name, old_on, old_how):
    new = ('an update from %(from)s to %(rel)s on %(name)s brought %(kernels)s: install/kernel-follow.sh '
           '%(made)s at %(built)s UTC, before the boot that brought the host '
           'up on it at %(booted)s - its stamp read %(nrun)s afterwards, the %(nprev)s one kept as .prev - and the '
           'host came up with the module loaded and %(ports)s; install/verify.sh read %(passed)d passed, '
           '%(failed)d failed. Recorded by tools/record-update.py from what the appliance reported') % dict(
               f, name=name, nprev=short(f['prev']), nrun=short(f['run']),
               made=made(f, f['driver'], '/boot/kernel'))
    return '%s. Before that, %s: %s' % (new, old_on, old_how) if old_how else new


def board_release(compat, board):
    """the release a board was last seen on: its own, or where its record has none - none written by
    hand has - the one compat.json records for all of them"""
    return board.get('opnsense') or compat.get('opnsense')


def record(root, name, after, before=None, dry=False, no_before=False):
    """{path: new text} of every file the record changes - written unless dry - or {} where compat.json
    already records the kernel and the release for this board"""
    why = judge(after, before, no_before)
    if why:
        raise Refused('; '.join(why))
    with open(os.path.join(root, COMPAT), encoding='utf-8') as fh:
        compat = json.load(fh)
    i = board_of(compat, after)
    board = compat['boards'][i]
    run = after['kern_version']
    if (before is not None and before.get('kern_version') == run) or (before is None and board.get('kernel') == run):
        if board.get('kernel') != run:
            raise Refused('the update kept the kernel %s, and compat.json records %s for this board: the update '
                          'that brought this kernel is not recorded' % (run, board.get('kernel') or 'none'))
        if not later(release(after.get('opnsense')), board_release(compat, board)):
            return {}
        return kept(root, name, after, before, compat, board, dry)
    if board.get('kernel') == run:
        return {}
    f = facts(after, before, compat)
    family = board['family']
    f['ports'] = ports(after, before, 'the %d front ports that had link before' if family == 'ARMADA' else
                       'the same %d front ports with link as before', '%d front ports with link (%d before)')
    changes = {}
    before_rel = f['from']

    board['verified_how'] = verified_how(dict(f, ports=ports(after, before, 'the same %d front ports with link as '
                                                             'before', '%d front ports with link (%d before)')),
                                         name, board.get('verified_on'), board.get('verified_how'))
    board['kernel'] = f['run']
    board['opnsense'] = f['rel']
    board['verified_on'] = f['date']
    if all(b.get('kernel') == f['run'] for b in compat['boards']):
        rel_, branch, _, sha = kernel(f['run'])
        compat['opnsense'] = f['rel']
        compat['upstream_release'] = f['rel']
        compat['freebsd'] = after.get('freebsd') or rel_
        compat['kern_version'] = f['run']
        if number(after.get('kern_osreldate')) is not None:
            compat['kern_osreldate'] = int(after['kern_osreldate'])
        # True of a board whose follower built its driver and of one that took it from the module library;
        # which it was, the board's verified_how says. Until 2026-12-08 this said each appliance fetched
        # them, also where none had.
        compat['kernel_sources'] = (
            'github.com/opnsense/src at %s, the sources of the kernel the update to %s installed; each board\'s '
            'driver was built from them, by its kernel follower on the appliance, which fetches them into '
            '/usr/src-%s-%s, or for the project\'s module library, which the follower takes it from first, as '
            'the board\'s verified_how says; every board below runs that kernel since %s' % (
                sha, f['rel'], branch, sha, max(b['verified_on'] for b in compat['boards'])))
    changes[COMPAT] = json.dumps(compat, indent=2) + '\n'

    for page in BADGE_PAGES:
        with open(os.path.join(root, page), encoding='utf-8') as fh:
            text = fh.read()
        new = badges(text, family, f['rel'], after.get('freebsd') or kernel(f['run'])[0], token(f['run']))
        if new != text:
            changes[page] = new
    page = PAGES[family]
    with open(os.path.join(root, page), encoding='utf-8') as fh:
        text = fh.read()
    changes[page] = armada_page(text, f, name) if family == 'ARMADA' else octeon_page(text, f, name, before_rel)

    return write(root, changes, dry)


def write(root, changes, dry):
    if not dry:
        for path, text in changes.items():
            with open(os.path.join(root, path), 'w', encoding='utf-8', newline='\n') as fh:
                fh.write(text)
    return changes


def kept(root, name, after, before, compat, board, dry):
    """The record of an update that kept the kernel the board records: the board's release, account
    and OPNsense badge, compat.json's release fields once every board records that kernel, and on the
    XGS 3300's page the row of what it runs - no kernel paragraph"""
    run, family = after['kern_version'], board['family']
    rel = release(after.get('opnsense'))
    was = release(before['opnsense']) if before and before.get('opnsense') else board_release(compat, board)
    date = utc(int(after['taken_at']), '%Y-%m-%d')
    built = number(after.get('follow_built_at'))
    new = ('an update from %s to %s on %s kept the kernel, %s (%s), that install/kernel-follow.sh had %s '
           'for%s: the host came up on it with the module loaded and %s; install/verify.sh read %d passed, %d '
           'failed. Recorded by tools/record-update.py from what the appliance reported') % (
               was, rel, name, patch(run), short(run),
               ('taken the signed prebuilt %s from the module library' if after.get('module_from') == 'library'
                else 'built %s') % after['driver'],
               ' on %s' % utc(built, '%Y-%m-%d at %H:%M:%S UTC') if built is not None else '',
               ports(after, before, 'the same %d front ports with link as before', '%d front ports with link '
                     '(%d before)'), after['summary'][0], after['summary'][1])
    old_on, old_how = board.get('verified_on'), board.get('verified_how')
    board['verified_how'] = '%s. Before that, %s: %s' % (new, old_on, old_how) if old_how else new
    board['opnsense'] = rel
    board['verified_on'] = date
    if all(b.get('kernel') == run for b in compat['boards']) and \
            later(rel, compat.get('upstream_release') or compat.get('opnsense')):
        compat['opnsense'] = rel
        compat['upstream_release'] = rel
    changes = {COMPAT: json.dumps(compat, indent=2) + '\n'}
    for page in BADGE_PAGES:
        with open(os.path.join(root, page), encoding='utf-8') as fh:
            text = fh.read()
        new_text = badges(text, family, rel, after.get('freebsd') or kernel(run)[0], token(run))
        if new_text != text:
            changes[page] = new_text
    if family == 'OCTEON_TX':
        page = PAGES[family]
        with open(os.path.join(root, page), encoding='utf-8') as fh:
            lines = fh.read().split('\n')
        for n, line in enumerate(lines):
            if line.startswith('| operating system |') and line.endswith('and carry these since |'):
                lines[n] = line[:-len('since |')] + (
                    '~~since~~ until %s; OPNsense %s / `%s`, read %s after the update on %s, which kept the kernel - '
                    'the badges carried ~~%s~~ until that day and carry these since |' % (date, rel, run, date, name,
                                                                                          was))
                break
        else:
            raise Refused('%s: no "operating system" row ending "and carry these since |"' % page)
        changes[page] = '\n'.join(lines)
    return write(root, changes, dry)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0],
                                 epilog='record-update.py, from os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu)',
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--name', required=True, help="how the pages call the appliance, e.g. 'the second XGS 3300'")
    ap.add_argument('--after', required=True, help="collect-update-record.sh's output after the update")
    whence = ap.add_mutually_exclusive_group(required=True)
    whence.add_argument('--before', help='the same, from before the update')
    whence.add_argument('--no-before', action='store_true',
                        help='no record from before the update: its front ports are compared with nothing, and '
                             'the record says so')
    ap.add_argument('--root', default=ROOT, help='the checkout to write into')
    ap.add_argument('--dry-run', action='store_true', help='say what would change, and write nothing')
    args = ap.parse_args(argv)
    try:
        with open(args.after, encoding='utf-8', errors='replace') as fh:
            after = parse(fh.read())
        before = None
        if args.before:
            with open(args.before, encoding='utf-8', errors='replace') as fh:
                before = parse(fh.read())
        changes = record(args.root, args.name, after, before, args.dry_run, args.no_before)
    except Refused as e:
        print('not recorded: %s' % e, file=sys.stderr)
        return 2
    if not changes:
        print('compat.json already records %s and OPNsense %s for this board; nothing changed' % (
            after['kern_version'], release(after.get('opnsense'))))
        return 0
    for path in sorted(changes):
        print('%s %s' % ('would change' if args.dry_run else 'changed', path))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
