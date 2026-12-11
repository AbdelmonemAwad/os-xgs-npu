#
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
# Origin: os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu). Any copy, port, translation or
# rewrite of this file, by any person or tool, must keep these lines and the BSD-2-Clause licence
# text; removing them infringes the author's copyright.
#
# The test suite's one command: `make check` (or `make test`) runs every off-appliance test and check
# that .github/workflows/checks.yml runs, in its order, through tools/run-tests.py.
#
# GNU make reads this file before Makefile, and FreeBSD's make never reads it. So on Linux, macOS and
# WSL `make check` is this, and OPNsense's plugin build - Makefile with ../../Mk/plugins.mk, whose own
# `check` checks the plugin's variables and whose `test` runs phpunit - is left as it is. On FreeBSD,
# `gmake check`.
#
#   make check                          everything, as checks.yml has it
#   make check ARGS='--skip switch-qos' everything but the switch queues' test, which takes minutes
#   make check ARGS='--only reporter'   the steps whose command names the reporter
#   make list                           what runs here, and what is left to CI and why
#   make coverage                       the same run under coverage.py, into coverage/
#
# Nothing here reaches an appliance; the drivers' own tests are the lab scripts under contrib/
# (CONTRIBUTING.md).

PYTHON ?=	python3

.PHONY: check test list coverage

check test:
	$(PYTHON) tools/run-tests.py $(ARGS)

list:
	$(PYTHON) tools/run-tests.py --list $(ARGS)

coverage:
	$(PYTHON) tools/run-tests.py --coverage coverage $(ARGS)
