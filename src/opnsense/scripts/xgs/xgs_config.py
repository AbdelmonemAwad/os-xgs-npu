#!/usr/local/bin/python3
#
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
"""config.xml's root element, for the scripts here that act on what it says.

OPNsense saves the file in place: Config::save() empties it, builds the new text and only then writes it, and
write_config() ends in the same function. A read that meets a save finds nothing in the file, or a text without
its end. To go by the defaults for that moment is no small thing here: a setting the owner turned off is on for
that reading, the Captive Portal's clients leave the hardware, and every watched list is a first run again, its
open connections cut anew.

    import xgs_config
    root = xgs_config.root()    the root element, or None where config.xml cannot be read

It reads and nothing else, and takes no lock: a page's action holds OPNsense's from its start, over a file that
is whole, and a read has no reason to wait for that, nor a save for a read. The name is this project's own:
hwdrop.py, which imports it, is loaded by plugins whose folders hold modules of their own (os-blocklists has a
config_xml.py).
"""
import time
import xml.etree.ElementTree as ET

CONFIG = '/conf/config.xml'
WAIT = 5.0      # seconds a file that is not whole is looked at again, at most
LOOK = 0.1      # and between two looks at it


def root(path=CONFIG, wait=WAIT):
    """The root element of the file at path. It is read in one piece, as a save between two would spoil what
    began whole, and looked at again while it is not whole, wait seconds at most; one that stays so is None.
    A file that is not there, or may not be read, is None at once: that is no save."""
    give_up = time.monotonic() + wait
    while True:
        try:
            with open(path, 'rb') as handle:
                text = handle.read()
            return ET.fromstring(text)
        except OSError:
            return None
        except ET.ParseError:
            if time.monotonic() >= give_up:
                return None
        time.sleep(LOOK)
