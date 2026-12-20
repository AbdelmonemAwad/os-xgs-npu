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
"""A published build made again, and compared with what was published (docs/reproducible-build.md).

    reproduce.py release [<v-tag>] [--repo DIR] [--published DIR] [--keys DIR] [--keep FILE]
    reproduce.py library [<modules-tag>] --plan FILE [--newest-kernel] [--published DIR] [--keys DIR]
    reproduce.py compare --archive REBUILT (--tag <modules-tag> | --list modules.json --published ARCHIVE)
                         [--epoch N] [--toolchain DIGEST] [--keys DIR]
    reproduce.py modules [<modules-tag>] [--kernel ARCHIVE] [--repo DIR] [--recipe FILE] [--out FILE]
                         [--published DIR] [--keys DIR]

release makes a release's archive again with `git archive`, as the signing does (RELEASING.md, step 5),
from the tag fetched from GitHub (or from --repo, a clone that has it), and compares it with the size
and SHA-256 its signed release.json gives. It writes release.json again from the tag's commit, its
date and the archive, compares it byte for byte with the published one, and checks its signature with
the public keys in src/opnsense/scripts/xgs/release-keys. With no tag, the newest published release.

library reads a module library's signed modules.json (the newest published with no tag) and writes the
plan to make each of its kernels again: the archive, the kernel line, its set's URL, and for an entry
in the fixed form its epoch, toolchain and recipe. --newest-kernel keeps the last kernel alone.

compare holds an archive made again by tools/build-module-set.sh to the library's entry of that name.
An entry in the fixed form - it records its epoch and recipe, and its toolchain is --toolchain's - is
compared archive for archive. One published before the fixed form is compared member for member with
its published archive: the same modules and stamps, whatever their tar and gzip metadata. Each member
is named as the same, CONTENT differs, same bytes with other metadata, or missing. --epoch also
requires the rebuilt archive to be in the fixed form with that epoch.

modules does the three steps on FreeBSD 15.1 (`pkg install python3 git`): the library's release's
driver sources, its recipe (the entry's, else this checkout's tools/build-module-set.sh) run, and the
comparison.

Exit 0 when everything compared is the same, 1 when something differs, 2 when it could not be compared.
Git 2.38 or newer: since then `git archive` compresses with its own gzip, the one the archives were made
with. GH_TOKEN or GITHUB_TOKEN, when set, is sent to GitHub's API alone.
"""
import argparse
import hashlib
import http.client
import io
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = 'AbdelmonemAwad/os-xgs-npu'
KEYS = os.path.join(ROOT, 'src', 'opnsense', 'scripts', 'xgs', 'release-keys')
RECIPE = os.path.join(HERE, 'build-module-set.sh')
MIRROR = 'https://pkg.opnsense.org/FreeBSD:15:amd64'
MEMBERS = ['octep.ko', 'octep.ko.kernel', 'npuep.ko', 'npuep.ko.kernel', 'fchemmc.ko', 'fchemmc.ko.kernel']
RELEASE_TAG = re.compile(r'v[0-9][0-9A-Za-z.+-]{0,62}')
LIBRARY_TAG = re.compile(r'modules-[0-9]{8}T[0-9]{6}Z')
ARCHIVE_NAME = re.compile(r'modules-[0-9][0-9.]*-[0-9a-f]{7,40}\.tar\.gz')
SET_NAME = re.compile(r'kernel-[0-9][0-9._]*-amd64\.txz')
KERNEL_LINE = re.compile(r'FreeBSD [0-9][0-9A-Za-z ._/:+-]*stable/[0-9A-Za-z._/+-]+[0-9A-Za-z ._/:+-]*')
# The settings that change what `git archive` writes, held to git's own defaults: a clone's or a
# user's configuration must not make another archive than the signing made.
ARCHIVE_CONFIG = ['-c', 'tar.umask=0002', '-c', 'core.autocrlf=false', '-c', 'core.eol=lf',
                  '-c', 'tar.tar.gz.command=git archive gzip', '-c', 'tar.tgz.command=git archive gzip']

# get(): a download whose failure passes is tried again after each of these waits, in seconds, so
# ATTEMPTS times in all; these HTTP statuses pass, as a timeout or a connection that breaks does
WAITS = (5, 15)
ATTEMPTS = len(WAITS) + 1
PASSING = (429, 500, 502, 503, 504)


class Refused(Exception):
    """Something could not be compared: exit 2."""


def say(text=''):
    print(text, flush=True)


def git_env():
    # a GIT_DIR or GIT_WORK_TREE of the caller's would point every command at another repository
    return {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}


def git(repo, *args, binary=False):
    done = subprocess.run(['git', '-C', repo] + list(args), capture_output=True, env=git_env())
    if done.returncode:
        raise Refused('git %s: %s' % (' '.join(args[:3]), done.stderr.decode('utf-8', 'replace').strip()))
    return done.stdout if binary else done.stdout.decode('utf-8').strip()


def git_version():
    done = subprocess.run(['git', 'version'], capture_output=True, text=True, env=git_env())
    found = re.search(r'(\d+)\.(\d+)', done.stdout or '')
    if done.returncode or not found:
        raise Refused('git is not installed')
    if (int(found.group(1)), int(found.group(2))) < (2, 38):
        raise Refused('%s: git 2.38 or newer is needed, whose `git archive` compresses with its own gzip'
                      % done.stdout.strip())
    return done.stdout.strip()


def get(url, limit):
    """The body of url, at most limit bytes. A failure that passes - a timeout, a connection or TLS error, an
    answer cut short, HTTP 429, 500, 502, 503 or 504 - is tried again after each of WAITS in turn: one
    handshake that times out is not a build that cannot be made. Any other HTTP status is refused at once."""
    headers = {'User-Agent': 'os-xgs-npu reproduce'}
    token = os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN')
    if token and url.startswith('https://api.github.com/'):
        headers['Authorization'] = 'Bearer ' + token
    for wait in (0,) + WAITS:
        if wait:
            time.sleep(wait)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=300) as answer:
                data = answer.read(limit + 1)
                short = getattr(answer, 'length', None)
        except urllib.error.HTTPError as error:
            # before OSError: an HTTPError is one
            if error.code not in PASSING:
                raise Refused('%s: %s' % (url, error))
            last = error
        except (OSError, http.client.HTTPException) as error:
            # an answer cut short in its chunks, or a status line that is not one, is not an OSError
            last = error
        else:
            if len(data) > limit:
                raise Refused('%s is larger than expected' % url)
            if not short:
                return data
            # the connection closed before the length the server gave: urllib returns what came
            last = 'the answer ended %d bytes short' % short
    raise Refused('%s: %s (tried %d times)' % (url, last, ATTEMPTS))


def newest(kind):
    """The newest published release of the driver ('v'), or module library ('modules')."""
    found = json.loads(get('https://api.github.com/repos/%s/releases?per_page=100' % REPO, 8 << 20))
    if kind == 'v':
        tags = sorted((r.get('published_at') or '', r['tag_name']) for r in found
                      if not r.get('draft') and RELEASE_TAG.fullmatch(r.get('tag_name', '')))
        tags = [t for _, t in tags]
    else:
        tags = sorted(r['tag_name'] for r in found
                      if not r.get('draft') and LIBRARY_TAG.fullmatch(r.get('tag_name', '')))
    if not tags:
        raise Refused('no %s is published' % ('release' if kind == 'v' else 'module library'))
    return tags[-1]


def published(tag, name, where, tmp, limit=64 << 20):
    """A file of a published release: from the directory --published names, or downloaded."""
    if where:
        path = where if os.path.isfile(where) else os.path.join(where, name)
        if not os.path.isfile(path):
            raise Refused('no %s in %s' % (name, where))
        return path
    path = os.path.join(tmp, name)
    with open(path, 'wb') as handle:
        handle.write(get('https://github.com/%s/releases/download/%s/%s' % (REPO, tag, name), limit))
    return path


def verify(path, signature, keys):
    """The release key the signature verifies with, or ''."""
    if not shutil.which('openssl'):
        raise Refused('openssl is not installed: the signature cannot be checked')
    names = sorted(n for n in os.listdir(keys) if n.endswith('.pub'))
    if not names:
        raise Refused('no public key in %s' % keys)
    for name in names:
        done = subprocess.run(['openssl', 'pkeyutl', '-verify', '-pubin', '-inkey', os.path.join(keys, name),
                               '-rawin', '-in', path, '-sigfile', signature], capture_output=True)
        if done.returncode == 0:
            return name
    return ''


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def fetch_tag(tmp, tag):
    """A repository holding the tag alone, fetched from GitHub."""
    repo = os.path.join(tmp, 'repo')
    os.makedirs(repo)
    git(repo, 'init', '-q')
    git(repo, 'fetch', '-q', '--depth', '1', 'https://github.com/%s.git' % REPO,
        'refs/tags/%s:refs/tags/%s' % (tag, tag))
    return repo


def make_archive(repo, tag, tmp):
    empty = os.path.join(tmp, 'no-attributes')
    open(empty, 'w').close()
    return git(repo, *ARCHIVE_CONFIG, '-c', 'core.attributesFile=' + empty, 'archive', '--format=tar.gz',
               '--prefix=os-xgs-npu-%s/' % tag, 'refs/tags/%s' % tag, binary=True)


def release_manifest(repo, tag, archive):
    commit = git(repo, 'rev-parse', 'refs/tags/%s^{commit}' % tag)
    fields = {'format': 1, 'repository': REPO, 'tag': tag, 'commit': commit,
              'date': git(repo, 'log', '-1', '--format=%cI', commit),
              'archive': 'os-xgs-npu-%s.tar.gz' % tag, 'sha256': sha256(archive), 'size': len(archive)}
    return (json.dumps(fields, sort_keys=True, indent=1) + '\n').encode()


def release(args):
    version = git_version()
    tag = args.tag or newest('v')
    if not RELEASE_TAG.fullmatch(tag):
        raise Refused('not a release tag: %s' % tag)
    with tempfile.TemporaryDirectory() as tmp:
        listed_path = published(tag, 'release.json', args.published, tmp, 1 << 16)
        signature = published(tag, 'release.json.sig', args.published, tmp, 1 << 12)
        with open(listed_path, 'rb') as handle:
            listed_raw = handle.read()
        try:
            listed = json.loads(listed_raw)
        except ValueError:
            listed = None
        if not isinstance(listed, dict):
            raise Refused('release.json of %s is not a manifest' % tag)
        repo = args.repo or fetch_tag(tmp, tag)
        archive = make_archive(repo, tag, tmp)
        bad = []
        say('%s, made again with %s' % (tag, version))
        say('  archive       %s  %d bytes' % (sha256(archive), len(archive)))
        say('  release.json  %s  %s bytes' % (listed.get('sha256'), listed.get('size')))
        if (sha256(archive), len(archive)) != (listed.get('sha256'), listed.get('size')):
            bad.append('the archive')
        again = release_manifest(repo, tag, archive)
        if again == listed_raw:
            say('  release.json written again: the same, byte for byte')
        else:
            bad.append('release.json')
            mine = json.loads(again)
            for key in sorted(set(mine) | set(listed)):
                if mine.get(key) != listed.get(key):
                    say('  release.json %s: %r published, %r made again' % (key, listed.get(key), mine.get(key)))
            if mine == listed:
                say('  release.json: the same fields, other bytes')
        if args.no_signature:
            say('  signature     not checked (--no-signature)')
        else:
            key = verify(listed_path, signature, args.keys)
            say('  signature     %s' % ('verifies with %s' % key if key else 'DOES NOT VERIFY with any key in %s' % args.keys))
            if not key:
                bad.append('the signature')
        if args.keep:
            with open(args.keep, 'wb') as handle:
                handle.write(archive)
    say('%s: %s' % (tag, 'reproduced byte for byte' if not bad else 'DIFFERS - ' + ', '.join(bad)))
    return 1 if bad else 0


def signed_library(tag, where, keys, tmp):
    if not LIBRARY_TAG.fullmatch(tag):
        raise Refused('not a module library tag: %s' % tag)
    path = published(tag, 'modules.json', where, tmp, 1 << 20)
    signature = published(tag, 'modules.json.sig', where, tmp, 1 << 12)
    key = verify(path, signature, keys)
    if not key:
        raise Refused('modules.json of %s does not verify with any key in %s' % (tag, keys))
    with open(path) as handle:
        listed = json.load(handle)
    if not isinstance(listed, dict) or not isinstance(listed.get('kernels'), list):
        raise Refused('modules.json of %s lists no kernels' % tag)
    say('modules.json of %s verifies with %s' % (tag, key))
    return listed


def commit_of(line):
    for word in line.split():
        if word.startswith('stable/'):
            return word.rsplit('-', 1)[-1]
    return ''


def fixed_form(entry):
    return bool(entry.get('epoch') and entry.get('recipe'))


def plan_entry(entry, freebsd):
    archive, kernel, name = entry.get('archive', ''), entry.get('kernel', ''), entry.get('set', '')
    series = entry.get('series', '')
    commit = commit_of(kernel)
    if not (ARCHIVE_NAME.fullmatch(archive) and KERNEL_LINE.fullmatch(kernel) and SET_NAME.fullmatch(name)
            and re.fullmatch(r'[0-9]+\.[0-9]+', series) and re.fullmatch(r'[0-9a-f]{7,40}', commit)):
        raise Refused('an entry of modules.json is not one this can make again: %r' % archive)
    epoch, recipe = entry.get('epoch', ''), entry.get('recipe', '')
    if epoch != '' and not isinstance(epoch, int) or recipe and not re.fullmatch(r'[0-9a-f]{40}', recipe):
        raise Refused('%s: its epoch or recipe is not one' % archive)
    return {'archive': archive, 'kernel': kernel, 'set': name, 'series': series,
            'url': '%s/%s/sets/%s' % (os.environ.get('MIRROR') or MIRROR, series, name), 'commit': commit,
            'freebsd': entry.get('freebsd') or freebsd, 'epoch': epoch, 'recipe': recipe,
            'toolchain': entry.get('toolchain', ''), 'members_only': not fixed_form(entry)}


def library_plan(tag, where, keys, freebsd, newest_kernel, tmp):
    listed = signed_library(tag, where, keys, tmp)
    source = listed.get('release', '')
    if not RELEASE_TAG.fullmatch(source):
        raise Refused('modules.json of %s names no release: %r' % (tag, source))
    entries = [e for e in listed['kernels'] if isinstance(e, dict)]
    if newest_kernel:
        entries = entries[-1:]
    return {'tag': tag, 'release': source, 'include': [plan_entry(e, freebsd) for e in entries]}, entries


def library(args):
    tag = args.tag or newest('modules')
    with tempfile.TemporaryDirectory() as tmp:
        plan, _ = library_plan(tag, args.published, args.keys, args.freebsd, args.newest_kernel, tmp)
    with open(args.plan, 'w') as handle:
        json.dump(plan, handle, indent=1, sort_keys=True)
        handle.write('\n')
    for item in plan['include']:
        say('  %s  %s%s' % (item['archive'], item['kernel'],
                            '  (member for member: published before the fixed form)' if item['members_only'] else ''))
    say('%d kernel(s) of %s to make again, from the driver sources of %s'
        % (len(plan['include']), tag, plan['release']))
    out = os.environ.get('GITHUB_OUTPUT')
    if out:
        with open(out, 'a') as handle:
            handle.write('matrix=%s\n' % json.dumps({'include': plan['include']}, sort_keys=True))
            handle.write('any=%s\n' % ('yes' if plan['include'] else 'no'))
            handle.write('tag=%s\nrelease=%s\n' % (plan['tag'], plan['release']))
    return 0


def members(raw):
    """{name: (metadata, sha256)} of a gzip'd tar, names without their './'; and their order."""
    found, order = {}, []
    with tarfile.open(fileobj=io.BytesIO(raw), mode='r:gz') as tar:
        for m in tar.getmembers():
            name = m.name[2:] if m.name.startswith('./') else m.name
            data = tar.extractfile(m).read() if m.isfile() else b''
            found[name] = ((m.type, m.mode, m.mtime, m.uid, m.gid, m.uname, m.gname), sha256(data))
            order.append(m.name)
    return found, order


def meta(m):
    kind, mode, mtime, uid, gid, uname, gname = m
    return '%s mode %o time %d owner %d:%d %s:%s' % ('dir' if kind == tarfile.DIRTYPE else 'file', mode, mtime,
                                                    uid, gid, uname, gname)


def canonical(raw, epoch):
    """What keeps an archive from the fixed form tools/build-module-set.sh packs; [] when it is in it."""
    said = []
    if len(raw) < 10 or raw[:3] != b'\x1f\x8b\x08':
        return ['not a gzip file']
    if raw[3] != 0:
        said.append('the gzip header carries a name or a comment (flags %d)' % raw[3])
    if struct.unpack('<I', raw[4:8])[0] != 0:
        said.append('the gzip header carries a time')
    try:
        with tarfile.open(fileobj=io.BytesIO(raw), mode='r:gz') as tar:
            got = tar.getmembers()
            pax = tar.pax_headers
    except (tarfile.TarError, OSError, EOFError) as error:
        return said + ['not a tar archive: %s' % error]
    if pax or any(m.pax_headers for m in got):
        said.append('pax headers, not plain ustar')
    names = [m.name for m in got]
    if names != ['.'] + ['./' + n for n in MEMBERS]:
        said.append('the members are %s, not ./ then %s in that order' % (names, ', '.join(MEMBERS)))
    for m in got:
        want = (tarfile.DIRTYPE, 0o755) if m.name == '.' else (tarfile.REGTYPE, 0o644)
        if (m.type, m.mode) != want or m.mtime != epoch or (m.uid, m.gid, m.uname, m.gname) != (0, 0, 'root', 'wheel'):
            said.append('%s: %s' % (m.name, meta((m.type, m.mode, m.mtime, m.uid, m.gid, m.uname, m.gname))))
    return said


def compare_archive(entry, rebuilt, reference, epoch=None, toolchain=''):
    """0 when the rebuilt archive is the published one (an entry in the fixed form) or holds the same
    members (one before it); 1 otherwise. reference: the published archive's bytes, or None."""
    bad = []
    name = entry['archive']
    same = (sha256(rebuilt), len(rebuilt)) == (entry.get('sha256'), entry.get('size'))
    say('%s' % name)
    say('  made again  %s  %d bytes' % (sha256(rebuilt), len(rebuilt)))
    say('  published   %s  %s bytes' % (entry.get('sha256'), entry.get('size')))
    whole = fixed_form(entry) and (not toolchain or entry.get('toolchain') == toolchain)
    if fixed_form(entry) and not whole:
        say('  its toolchain %s is not the pinned %s: compared member for member' % (entry.get('toolchain'), toolchain))
    elif not whole:
        say('  published before the fixed form: compared member for member')
    if epoch is not None:
        wrong = canonical(rebuilt, epoch)
        say('  fixed form  %s' % ('yes, epoch %d' % epoch if not wrong else 'NO'))
        for line in wrong:
            say('    ' + line)
        if wrong:
            bad.append('not in the fixed form')
    if whole and not same:
        bad.append('the archive')
    try:
        mine, _ = members(rebuilt)
    except (tarfile.TarError, OSError, EOFError) as error:
        raise Refused('the archive made again is not a gzip\'d tar: %s' % error)
    if reference is not None:
        theirs, _ = members(reference)
    elif isinstance(entry.get('files'), dict):
        theirs = {n: (None, d) for n, d in entry['files'].items()}
        theirs.setdefault('.', (None, sha256(b'')))
    else:
        raise Refused('%s: no published archive, and its entry lists no member digests' % name)
    if same:
        say('  the archive: the same, byte for byte')
    else:
        for member in ['.'] + MEMBERS + sorted((set(mine) | set(theirs)) - set(['.'] + MEMBERS)):
            a, b = mine.get(member), theirs.get(member)
            if not a and not b:
                continue
            if not a:
                verdict = 'missing from the archive made again'
            elif not b:
                verdict = 'not in the published archive'
            elif a[1] != b[1]:
                verdict = 'CONTENT differs'
            elif b[0] is not None and a[0] != b[0]:
                verdict = 'same bytes, metadata differs: %s made again, %s published' % (meta(a[0]), meta(b[0]))
            else:
                verdict = 'the same'
            say('  %-20s %s' % (member if member == '.' else './' + member, verdict))
            if verdict in ('CONTENT differs', 'not in the published archive') or verdict.startswith('missing'):
                bad.append(member)
            elif verdict.startswith('same bytes') and whole:
                bad.append(member + ' metadata')
    say('  %s' % ('the same' if not bad else 'DIFFERS - ' + ', '.join(bad)))
    return 1 if bad else 0


def compare(args):
    with open(args.archive, 'rb') as handle:
        rebuilt = handle.read()
    name = args.entry or os.path.basename(args.archive)
    with tempfile.TemporaryDirectory() as tmp:
        if args.tag:
            listed = signed_library(args.tag, None, args.keys, tmp)
        elif args.list:
            with open(args.list) as handle:
                listed = json.load(handle)
        else:
            raise Refused('--tag or --list is needed')
        entry = next((e for e in listed.get('kernels', []) if isinstance(e, dict) and e.get('archive') == name), None)
        if not entry:
            raise Refused('%s is not in the library' % name)
        if args.tag:
            reference = published(args.tag, name, None, tmp)
        else:
            reference = args.published
        reference_raw = None
        if reference:
            with open(reference, 'rb') as handle:
                reference_raw = handle.read()
            if (sha256(reference_raw), len(reference_raw)) != (entry.get('sha256'), entry.get('size')):
                raise Refused('the published %s is not the one modules.json names' % name)
        return compare_archive(entry, rebuilt, reference_raw, args.epoch, args.toolchain)


def modules(args):
    if not shutil.which('sh'):
        raise Refused('no sh')
    git_version()
    tag = args.tag or newest('modules')
    with tempfile.TemporaryDirectory() as tmp:
        plan, entries = library_plan(tag, args.published, args.keys, args.freebsd, False, tmp)
        pairs = list(zip(plan['include'], entries))
        if args.kernel:
            pairs = [p for p in pairs if p[0]['archive'] == args.kernel]
        if not pairs:
            raise Refused('%s is not in %s' % (args.kernel or 'a kernel', tag))
        item, entry = pairs[-1]
        source = plan['release']
        repo = args.repo or fetch_tag(tmp, source)
        with tarfile.open(fileobj=io.BytesIO(git(repo, 'archive', '--format=tar', 'refs/tags/%s' % source,
                                                 'contrib', binary=True))) as tar:
            if hasattr(tarfile, 'data_filter'):
                tar.extractall(os.path.join(tmp, 'sources'), filter='data')
            else:
                tar.extractall(os.path.join(tmp, 'sources'))
        recipe = args.recipe
        if not recipe and item['recipe'] and not args.repo:
            git(repo, 'fetch', '-q', '--depth', '1', 'https://github.com/%s.git' % REPO, item['recipe'])
        if not recipe and item['recipe']:
            recipe = os.path.join(tmp, 'recipe.sh')
            with open(recipe, 'wb') as handle:
                handle.write(git(repo, 'show', '%s:tools/build-module-set.sh' % item['recipe'], binary=True))
        recipe = recipe or RECIPE
        epoch = item['epoch'] if item['epoch'] != '' else int(git(repo, 'log', '-1', '--format=%ct',
                                                                  'refs/tags/%s^{commit}' % source))
        out = os.path.abspath(args.out or item['archive'])
        command = ['sh', recipe, '-k', item['kernel'], '-u', item['url'], '-c',
                   os.path.join(tmp, 'sources', 'contrib'), '-e', str(epoch), '-o', out]
        if item['toolchain']:
            command += ['-t', item['toolchain']]
        say('%s: %s with %s, epoch %d' % (item['archive'], source, recipe, epoch))
        if subprocess.run(command).returncode:
            raise Refused('the recipe failed')
        with open(out, 'rb') as handle:
            rebuilt = handle.read()
        with open(published(tag, item['archive'], args.published, tmp), 'rb') as handle:
            reference = handle.read()
        if (sha256(reference), len(reference)) != (entry.get('sha256'), entry.get('size')):
            raise Refused('the published %s is not the one modules.json names' % item['archive'])
        return compare_archive(entry, rebuilt, reference, epoch)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    sub = parser.add_subparsers(dest='what', required=True)
    one = sub.add_parser('release', help='a release archive and its release.json')
    one.add_argument('tag', nargs='?', default='')
    one.add_argument('--repo', help='a clone holding the tag, instead of fetching it')
    one.add_argument('--published', help='a directory holding release.json and its .sig, instead of downloading')
    one.add_argument('--keep', help='write the archive made again here')
    one.add_argument('--no-signature', action='store_true', help='leave the signature unchecked')
    lib = sub.add_parser('library', help='the plan to make a module library again')
    lib.add_argument('tag', nargs='?', default='')
    lib.add_argument('--plan', required=True)
    lib.add_argument('--newest-kernel', action='store_true')
    lib.add_argument('--published', help='a directory holding modules.json and its .sig')
    cmp_ = sub.add_parser('compare', help='an archive made again, against the library')
    cmp_.add_argument('--archive', required=True)
    cmp_.add_argument('--tag', help='the library, downloaded and its signature checked')
    cmp_.add_argument('--list', help='a modules.json already at hand')
    cmp_.add_argument('--published', help='the published archive, with --list')
    cmp_.add_argument('--entry', help='the entry, when the file is named otherwise')
    cmp_.add_argument('--epoch', type=int, help='require the fixed form with this epoch')
    cmp_.add_argument('--toolchain', default='', help='the pinned toolchain digest')
    mod = sub.add_parser('modules', help='make a library entry again here, on FreeBSD 15.1')
    mod.add_argument('tag', nargs='?', default='')
    mod.add_argument('--kernel', help='the archive name of the kernel; the newest by default')
    mod.add_argument('--repo', help='a clone holding the library\'s release tag')
    mod.add_argument('--recipe', help='the build script, instead of the entry\'s')
    mod.add_argument('--out', help='where the archive made again goes')
    mod.add_argument('--published', help='a directory holding modules.json, its .sig and the archive')
    for p in (one, lib, cmp_, mod):
        p.add_argument('--keys', default=KEYS, help='the public keys (default: %(default)s)')
    for p in (lib, mod):
        p.add_argument('--freebsd', default='15.1', help='the FreeBSD of an entry that does not say')
    args = parser.parse_args(argv)
    try:
        return {'release': release, 'library': library, 'compare': compare, 'modules': modules}[args.what](args)
    except Refused as error:
        say('reproduce: %s' % error)
        return 2


if __name__ == '__main__':
    sys.exit(main())
