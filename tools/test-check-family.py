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
"""tools/check-family.py on a copy of this repository's lists, and on a made-up plugin.

The copy passes as it stands; then one list at a time is changed the way they drifted - a plugin left
out, a name typed twice, a label or a path that is not family.json's, a model taken off a form or a
card - and the check has to fail naming the file, the list and the name. A plugin's issue form and
its model table are checked against website/data/devices.json both ways: a model it must offer and
does not, and one the table does not have; a known gap is printed and does not fail, and a new one
does; and the models and gaps can be read from the plugin's own checks.yml. What every image carries
is held to a made-up components.list both ways, and only a repository with a page on the site can be
in the image.

    python3 tools/test-check-family.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CHECK = os.path.join(HERE, 'check-family.py')
# every file the check reads, copied as it is
FILES = ['family.json', 'README.md', 'docs/problem-reports.md', 'website/data/devices.json', 'website/build.py',
         'src/opnsense/scripts/xgs/plugins.py', 'src/opnsense/scripts/xgs/reporter.py',
         'src/opnsense/mvc/app/views/OPNsense/XGS/updates.volt',
         'src/opnsense/mvc/app/views/OPNsense/XGS/reports.volt',
         'src/opnsense/mvc/app/views/OPNsense/XGS/about.volt',
         'relay/worker.js', 'relay/setup.mjs', 'website/worker/index.js',
         'website/pages/forms.md', 'website/i18n/ar/forms.md', 'website/pages/project/index.md',
         'website/i18n/ar/project/index.md',
         '.github/ISSUE_TEMPLATE/appliance.yml', '.github/ISSUE_TEMPLATE/problem.yml',
         '.github/ISSUE_TEMPLATE/measurement.yml']
FORM = '''name: Something does not work
body:
  - type: dropdown
    id: appliance
    attributes:
      label: Appliance
      options:
%s
    validations:
      required: true
  - type: input
    id: version
'''


def run(*args):
    r = subprocess.run([sys.executable, CHECK] + list(args), capture_output=True, text=True, encoding='utf-8')
    return r.returncode, r.stdout + r.stderr


class Repository(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        for rel in FILES:
            os.makedirs(os.path.dirname(os.path.join(self.root, rel)), exist_ok=True)
            shutil.copy(os.path.join(ROOT, rel), os.path.join(self.root, rel))
        for pattern in ('website/data/plugins', 'website/i18n'):
            for name in os.listdir(os.path.join(ROOT, pattern)):
                if name.endswith('.json'):
                    os.makedirs(os.path.join(self.root, pattern), exist_ok=True)
                    shutil.copy(os.path.join(ROOT, pattern, name), os.path.join(self.root, pattern, name))

    def tearDown(self):
        self.tmp.cleanup()

    def edit(self, rel, old, new, count=1):
        path = os.path.join(self.root, rel)
        with open(path, encoding='utf-8') as f:
            text = f.read()
        self.assertIn(old, text, rel)
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text.replace(old, new, count))

    def fails(self, *wanted):
        rc, out = run('--source', self.root)
        self.assertEqual(rc, 1, out)
        for line in wanted:
            self.assertIn(line, out)
        return out

    def test_the_lists_as_they_stand(self):
        rc, out = run('--source', self.root)
        self.assertEqual(rc, 0, out)

    def test_a_plugin_left_out_of_the_relay(self):
        self.edit('relay/worker.js', "'os-openwisp']", "]")
        self.edit('relay/worker.js', "'os-clientless', ]", "'os-clientless']")
        self.fails('relay/worker.js: const REPOS: missing os-openwisp')

    def test_a_plugin_added_to_family_json_is_missing_from_every_list_it_joins(self):
        with open(os.path.join(self.root, 'family.json'), encoding='utf-8') as f:
            family = json.load(f)
        family['repositories'].append({'name': 'os-new', 'title': 'New', 'kind': 'plugin', 'scripts': 'new',
                                       'what': 'something new'})
        with open(os.path.join(self.root, 'family.json'), 'w', encoding='utf-8') as f:
            json.dump(family, f)
        out = self.fails('src/opnsense/scripts/xgs/plugins.py: PLUGINS: missing os-new',
                         'src/opnsense/mvc/app/views/OPNsense/XGS/updates.volt: WHAT: missing os-new',
                         'src/opnsense/scripts/xgs/reporter.py: PARTS: missing os-new',
                         'reports.volt: const parts: missing os-new',
                         'relay/setup.mjs: const REPOS: missing os-new',
                         'docs/problem-reports.md: the parts table: missing os-new',
                         'about.volt: the repositories: missing os-new',
                         'website/worker/index.js: CLONED: missing os-new',
                         'website/worker/index.js: MIRRORED: missing os-new',
                         # on the site too, unless it says it is not there yet
                         'website/pages/forms.md: the forms table: missing os-new',
                         'website/data/plugins: the plugin pages: missing os-new',
                         'website/i18n/en.json: family.items: missing os-new')
        family['repositories'][-1]['site'] = False
        with open(os.path.join(self.root, 'family.json'), 'w', encoding='utf-8') as f:
            json.dump(family, f)
        out = self.fails('src/opnsense/scripts/xgs/plugins.py: PLUGINS: missing os-new')
        self.assertNotIn('forms.md', out)
        self.assertNotIn('the plugin pages', out)
        # the README links the site's forms page and has no table of its own since 2026-12-20
        self.assertNotIn('README.md: the forms table', out)

    def test_a_repository_with_no_plugin_yet_joins_only_the_signing(self):
        with open(os.path.join(self.root, 'family.json'), encoding='utf-8') as f:
            family = json.load(f)
        family['repositories'].append({'name': 'os-later', 'title': 'Later', 'kind': 'plugin', 'built': False})
        with open(os.path.join(self.root, 'family.json'), 'w', encoding='utf-8') as f:
            json.dump(family, f)
        rc, out = run('--source', self.root)
        self.assertEqual(rc, 0, out)
        rc, out = run('--source', self.root, '--list', 'signing')
        self.assertIn('os-later', out.split())
        rc, out = run('--source', self.root, '--list', 'parts')
        self.assertNotIn('os-later', out.split())

    def test_a_name_twice_and_a_stranger(self):
        self.edit('src/opnsense/mvc/app/views/OPNsense/XGS/reports.volt', "'os-quota',", "'os-quota', 'os-quota', 'os-fips',")
        self.fails('reports.volt: const parts: extra os-fips; twice os-quota')

    def test_a_label_and_a_path_not_family_json_s(self):
        self.edit('src/opnsense/scripts/xgs/plugins.py', "'/usr/local/opnsense/scripts/sflow/self-update.py', 'sFlow export'",
                  "'/usr/local/opnsense/scripts/sflow/update.py', 'sflow'")
        self.edit('src/opnsense/mvc/app/views/OPNsense/XGS/updates.volt', "lang._('quotas')", "lang._('quota')")
        self.fails("plugins.py: os-sflow: self-update.py at /usr/local/opnsense/scripts/sflow/update.py",
                   "plugins.py: os-sflow: named 'sflow', family.json says 'sFlow export'",
                   "updates.volt: os-quota: translates 'quota', family.json says 'quotas'")

    def test_a_part_present_somewhere_else(self):
        self.edit('src/opnsense/scripts/xgs/reporter.py', "'present': '/usr/local/opnsense/scripts/pimd',",
                  "'present': '/usr/local/opnsense/scripts/pim',")
        self.fails('reporter.py: os-pimd: present at /usr/local/opnsense/scripts/pim')

    def test_a_title_on_the_sites_forms_page(self):
        # held on the README's forms table until 2026-12-20, when that table left the README for the site's
        self.edit('website/pages/forms.md', ') - Quotas |', ') - Quota |')
        self.fails("website/pages/forms.md: os-quota: titled 'Quota', family.json says 'Quotas'")

    def test_the_site_s_pages(self):
        os.remove(os.path.join(self.root, 'website', 'data', 'plugins', 'os-portguard.json'))
        self.edit('website/i18n/ar/project/index.md', '**[os-blocklists](/ar/plugins/os-blocklists/)**', '')
        self.fails('website/data/plugins: the plugin pages: missing os-portguard',
                   'website/i18n/ar/project/index.md: the plugin cards: missing os-blocklists')

    def components(self, *names):
        path = os.path.join(self.root, 'components.list')
        with open(path, 'w', encoding='utf-8') as f:
            f.write('# name  repository  ref\n#\n')
            for n in names:
                f.write('%-18s https://github.com/AbdelmonemAwad/%s  main\n' % (n, n))
        return path

    def test_what_every_image_carries(self):
        rc, image = run('--source', self.root, '--list', 'image')
        image = image.split()
        self.assertIn('os-fanctl', image)
        self.assertNotIn('os-quota', image)
        self.assertNotIn('os-xgs-npu', image)
        rc, out = run('--source', self.root, '--components', self.components(*image))
        self.assertEqual(rc, 0, out)
        # a plugin the builder stopped fetching, and one with a page that it does not fetch
        rc, out = run('--source', self.root, '--components',
                      self.components(*[n for n in image if n != 'os-portguard'] + ['os-quota']))
        self.assertEqual(rc, 1, out)
        self.assertIn("xgs-image-builder's components.list: what every image carries: "
                      'missing os-portguard; extra os-quota', out)

    def test_in_the_image_only_with_a_page(self):
        with open(os.path.join(self.root, 'family.json'), encoding='utf-8') as f:
            family = json.load(f)
        for m in family['repositories']:
            if m['name'] in ('os-tlsinspect', 'xgs-image-builder'):
                m['image'] = True
            if m['name'] == 'os-quota':
                m['image'] = 'yes'
        with open(os.path.join(self.root, 'family.json'), 'w', encoding='utf-8') as f:
            json.dump(family, f)
        self.fails('family.json: os-tlsinspect: in the image, with no page on the site',
                   'family.json: xgs-image-builder: in the image, with no page on the site',
                   "family.json: os-quota: image 'yes' is not true or false")

    def test_a_model_off_the_appliance_form(self):
        self.edit('.github/ISSUE_TEMPLATE/appliance.yml', '        - XGS 138\n', '')
        self.fails('.github/ISSUE_TEMPLATE/appliance.yml: models (all): missing XGS 138',
                   "website/build.py: APPLIANCES, against appliance.yml's Appliance: extra XGS 138")

    def test_a_model_the_table_does_not_have(self):
        self.edit('.github/ISSUE_TEMPLATE/problem.yml', '        - XGS 3300\n', '        - XGS 3300\n        - XGS 3399\n')
        self.fails('.github/ISSUE_TEMPLATE/problem.yml: models (run): not in website/data/devices.json XGS 3399')

    def test_a_model_the_project_runs_left_off_the_problem_form(self):
        self.edit('.github/ISSUE_TEMPLATE/measurement.yml', '        - XGS 136\n', '')
        self.fails('.github/ISSUE_TEMPLATE/measurement.yml: models (run): missing XGS 136')

    def test_the_readme_s_families_table(self):
        self.edit('README.md', 'AMDA0201 XGS 126/136, AMDA0208 XGS 116', 'AMDA0201 XGS 126/136/137')
        self.fails("README.md: the families table, ARMADA's models: missing XGS 116; extra XGS 137",
                   "README.md: the families table, ARMADA's boards: missing AMDA0208")

    def test_a_family_of_the_range_off_the_readme(self):
        # every family has its row, the ones without a driver too, their pages' and their rows' models
        self.edit('README.md', 'AMDA0223 XGS 128 |', 'AMDA0223 XGS 128, AMDA0224 XGS 129 |')
        self.edit('README.md', '| [GR](docs/families/gr.md) |', '| [GR family](docs/families/gr.md) |')
        self.fails("README.md: the families table, TOPAZ's models: extra XGS 129",
                   "README.md: the families table, TOPAZ's boards: extra AMDA0224",
                   'README.md: the families table: no row for GR')

    def test_a_model_without_a_driver_off_the_appliance_form(self):
        self.edit('.github/ISSUE_TEMPLATE/appliance.yml', '        - XGS 5510\n', '')
        self.fails('.github/ISSUE_TEMPLATE/appliance.yml: models (all): missing XGS 5510',
                   "website/build.py: APPLIANCES, against appliance.yml's Appliance: extra XGS 5510")

    def test_a_family_card_in_one_language(self):
        self.edit('website/i18n/de.json', 'XGS 87, 107, 116, 126, 136, 138', 'XGS 87, 107, 116, 126, 136')
        self.fails("website/i18n/de.json: appliances, npuep's models: missing XGS 138")


class Plugin(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.plugin = self.tmp.name
        os.makedirs(os.path.join(self.plugin, '.github', 'ISSUE_TEMPLATE'))
        os.makedirs(os.path.join(self.plugin, 'src'))

    def tearDown(self):
        self.tmp.cleanup()

    def form(self, *options):
        with open(os.path.join(self.plugin, '.github', 'ISSUE_TEMPLATE', 'problem.yml'), 'w', encoding='utf-8') as f:
            f.write(FORM % '\n'.join('        - ' + o for o in options))
        with open(os.path.join(self.plugin, '.github', 'ISSUE_TEMPLATE', 'idea.yml'), 'w', encoding='utf-8') as f:
            f.write('name: An idea\nbody:\n  - type: textarea\n    id: what\n')

    def table(self, text):
        with open(os.path.join(self.plugin, 'src', 'models.json'), 'w', encoding='utf-8') as f:
            f.write(text)

    def test_the_form_every_plugin_has(self):
        self.form('Some vendor XGS 136', 'Some vendor XGS 3300', 'An older model', 'Another machine')
        rc, out = run('--plugin', self.plugin)
        self.assertEqual(rc, 0, out)

    def test_a_run_model_left_off_and_one_made_up(self):
        self.form('XGS 136', 'XGS 9999', 'Another machine')
        rc, out = run('--plugin', self.plugin)
        self.assertEqual(rc, 1, out)
        self.assertIn('.github/ISSUE_TEMPLATE/problem.yml: models (run): missing XGS 3300; '
                      'not in website/data/devices.json XGS 9999', out)

    def test_a_table_by_board_and_assembly(self):
        self.form('XGS 136', 'XGS 3300')
        # the whole OCTEON TX board, and two ARMADA boards of four
        self.table('{"a": {"serial": "AMDA0202-"}, "b": {"serial": "AMDA0201"}, "c": {"serial": "AMDA0*208-"},'
                   ' "d": {"display": "XGS 2100, 2300 and 3100, measured 2026-10-13"}}')
        rc, out = run('--plugin', self.plugin, '--models', 'src/models.json:octeontx')
        self.assertEqual(rc, 0, out)
        rc, out = run('--plugin', self.plugin, '--models', 'src/models.json:armada+octeontx')
        self.assertEqual(rc, 1, out)
        self.assertIn('src/models.json: models (armada+octeontx): missing XGS 87, XGS 107, XGS 138', out)
        self.assertNotIn('XGS 2026', out)

    def test_an_assembly_the_table_does_not_have(self):
        self.form('XGS 136', 'XGS 3300')
        self.table('{"a": {"serial": "AMDA0004-0001"}, "b": {"serial": "AMDA0228-0002"}, "c": "AMDA0106-0001",'
                   ' "d": {"serial": "AMDA0099-0001"}}')
        rc, out = run('--plugin', self.plugin, '--models', 'src/*.json')
        self.assertEqual(rc, 1, out)
        # AMDA0004-0001 is the XGS 2180's, AMDA0106-0001 an expansion module the table has; the table has
        # AMDA0228-0003 alone of its board, and no AMDA0099 at all
        self.assertIn('src/models.json: models (none): not in website/data/devices.json AMDA0228-0002, AMDA0099-0001', out)
        self.assertNotIn('AMDA0004', out)
        self.assertNotIn('AMDA0106', out)

    def test_a_plugin_family_json_does_not_name(self):
        self.form('XGS 136', 'XGS 3300')
        rc, out = run('--plugin', self.plugin, '--member', 'os-quota')
        self.assertEqual(rc, 0, out)
        rc, out = run('--plugin', self.plugin, '--member', 'os-unheard')
        self.assertEqual(rc, 1, out)
        self.assertIn('family.json: os-unheard: not one of the family', out)

    def test_every_model_of_the_table(self):
        self.form('XGS 136', 'XGS 3300')
        # every model by name, a variant or a board, but XGS 88 and its XGS 88w
        self.table('XGS 87, XGS 107, XGS 116w, XGS 126, XGS 136, XGS 138, AMDA0202, XGS 4300, XGS 4500, '
                   'AMDA0228, XGS 5500, XGS 6500, XGS 6580, AMDA0205-0001, XGS 7580, '
                   'XGS 108w, AMDA0222, XGS 128, AMDA0004, XGS 4380, XGS 4580, XGS 5510, XGS 6510')
        rc, out = run('--plugin', self.plugin, '--models', 'src/models.json:all')
        self.assertEqual(rc, 1, out)
        self.assertIn('src/models.json: models (all): missing XGS 88\n', out)
        rc, out = run('--plugin', self.plugin, '--models', 'src/models.json:armada,octeontx')
        self.assertEqual(rc, 0, out)
        with open(os.path.join(self.plugin, 'src', 'models.json'), 'a', encoding='utf-8') as f:
            f.write(', XGS 88w')
        rc, out = run('--plugin', self.plugin, '--models', 'src/models.json:all')
        self.assertEqual(rc, 0, out)
        rc, out = run('--plugin', self.plugin, '--models', 'src/models.json:others')
        self.assertEqual(rc, 0, out)

    def test_the_families_without_a_driver_and_the_display(self):
        self.form('XGS 136', 'XGS 3300')
        self.table('XGS 88, XGS 108, AMDA0222, XGS 128w, AMDA0004, XGS 3300')
        for cover, rc_want in (('topaz', 0), ('gr', 0), ('topaz+gr', 0), ('octeontx2-98xx', 1), ('others', 1)):
            rc, out = run('--plugin', self.plugin, '--models', 'src/models.json:%s' % cover)
            self.assertEqual(rc, rc_want, '%s: %s' % (cover, out))
        rc, out = run('--plugin', self.plugin, '--models', 'src/models.json:octeontx2-98xx')
        self.assertIn('models (octeontx2-98xx): missing XGS 7500, XGS 7580, XGS 8500', out)
        # a row of the table whose board is not known is offered by its name
        rc, out = run('--plugin', self.plugin, '--models', 'src/models.json:octeontx2')
        self.assertIn('missing XGS 4300, XGS 4500, XGS 5500, XGS 5580, XGS 6500, XGS 4380, XGS 4580, XGS 5510, '
                      'XGS 6510, XGS 6580', out)
        # the models with a display: the 1U and 2U ones, the desktops not
        rc, out = run('--plugin', self.plugin, '--models', 'src/models.json:lcd')
        self.assertEqual(rc, 1, out)
        self.assertIn('models (lcd): missing XGS 2100, XGS 2300, XGS 3100, XGS 4300', out)
        self.assertNotIn('XGS 88', out.split('missing')[1].split('\n')[0])

    def test_a_known_gap_is_printed_and_a_new_one_fails(self):
        self.form('XGS 136', 'XGS 3300')
        self.table('AMDA0201, AMDA0208, XGS 2100, XGS 2300, XGS 3100, XGS 3300, AMDA0099-0001')
        args = ['--plugin', self.plugin, '--models', 'src/models.json:armada,octeontx']
        rc, out = run(*args)
        self.assertEqual(rc, 1, out)
        self.assertIn('missing XGS 87, XGS 107, XGS 138; not in website/data/devices.json AMDA0099-0001', out)
        rc, out = run(*args + ['--known-gap', 'XGS 87, XGS 107, XGS 138', '--known-gap', 'AMDA0099-0001'])
        self.assertEqual(rc, 0, out)
        self.assertIn('note: src/models.json: models (armada+octeontx): known gaps, not failed: '
                      'XGS 87, XGS 107, XGS 138, AMDA0099-0001', out)
        # a gap not named fails; a named one that is a gap no longer is printed
        rc, out = run(*args + ['--known-gap', 'XGS 87, XGS 107, XGS 116'])
        self.assertEqual(rc, 1, out)
        self.assertIn('missing XGS 138; not in website/data/devices.json AMDA0099-0001', out)
        self.assertIn('known gap XGS 116: no longer a gap', out)

    def test_the_models_and_gaps_from_the_plugin_s_checks(self):
        self.form('XGS 136', 'XGS 3300')
        self.table('AMDA0201, AMDA0208, XGS 2100, XGS 2300, XGS 3100, XGS 3300')
        os.makedirs(os.path.join(self.plugin, '.github', 'workflows'))
        with open(os.path.join(self.plugin, '.github', 'workflows', 'checks.yml'), 'w', encoding='utf-8') as f:
            f.write('name: checks\non:\n  push:\njobs:\n'
                    '  contract:\n    uses: AbdelmonemAwad/os-xgs-npu/.github/workflows/plugin-contract.yml@main\n'
                    '    with:\n      models: not-this\n'
                    '  # the family\n  family:\n'
                    '    uses: AbdelmonemAwad/os-xgs-npu/.github/workflows/plugin-family-check.yml@main\n'
                    '    with:\n      models: |\n        .github/ISSUE_TEMPLATE/*.yml:run\n\n'
                    '        src/models.json:armada,octeontx\n'
                    '      known_gaps: "XGS 87, XGS 107"\n'
                    '  other:\n    runs-on: ubuntu-latest\n')
        rc, out = run('--plugin', self.plugin, '--checks')
        self.assertEqual(rc, 1, out)
        self.assertIn('src/models.json: models (armada+octeontx): missing XGS 138\n', out)
        self.assertIn('known gaps, not failed: XGS 87, XGS 107', out)
        self.assertNotIn('not-this', out)

    def test_a_cover_that_is_not_one(self):
        self.form('XGS 136', 'XGS 3300')
        rc, out = run('--plugin', self.plugin, '--models', '.github/ISSUE_TEMPLATE/*.yml:octeon')
        self.assertEqual(rc, 1, out)
        self.assertIn("'octeon' is not one of", out)


if __name__ == '__main__':
    unittest.main()
