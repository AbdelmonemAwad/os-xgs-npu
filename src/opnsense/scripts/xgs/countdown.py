#!/usr/local/bin/python3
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
"""Count down on the console and wait for a key - the one question 30-xgs-assign asks.

    countdown.py        exit 0 when the time runs out, 3 when a key is pressed

Thirty seconds, or XGS_ASSIGN_SECONDS. A key pressed before the question appears is not an answer
to it, so the console's input is flushed first. With no console to open, or one that is not a
terminal, there is nobody to press a key, and the time is taken as run out.

A key was exit 1 until 2026-11-06 - Python's own on an error, so a countdown that failed counted as a
key, and 30-xgs-assign marked the box as assigned by hand for good. Any exit but 0 and 3 is a failure
there now, and the question is asked again at the next boot.
"""
import os
import select
import sys
import termios
import time

PRESSED = 3
try:
    SECONDS = int(os.environ.get('XGS_ASSIGN_SECONDS', '30'))
except ValueError:
    SECONDS = 30
ASK = 'XGS: assigning the front ports by the names on the chassis in %2d s - press any key to assign them by hand '


def main():
    try:
        fd = os.open(os.environ.get('XGS_ASSIGN_CONSOLE', '/dev/console'), os.O_RDWR | os.O_NOCTTY)
    except OSError:
        return 0
    try:
        saved = termios.tcgetattr(fd)
    except termios.error:
        os.close(fd)
        return 0
    quiet = termios.tcgetattr(fd)
    quiet[3] &= ~(termios.ICANON | termios.ECHO)
    quiet[6][termios.VMIN] = 0
    quiet[6][termios.VTIME] = 0
    pressed = False
    try:
        termios.tcsetattr(fd, termios.TCSANOW, quiet)
        termios.tcflush(fd, termios.TCIFLUSH)
        # Every number is shown, each until its own second ends: computed from the clock, a second
        # that ran long under a booting machine's load skipped one (7, then 5, seen under QEMU).
        start = time.monotonic()
        for left in range(SECONDS, 0, -1):
            os.write(fd, ('\r' + ASK % left).encode())
            wait = max(0.0, start + (SECONDS - left + 1) - time.monotonic())
            ready, _, _ = select.select([fd], [], [], wait)
            if ready and os.read(fd, 64):
                pressed = True
                break
    finally:
        termios.tcsetattr(fd, termios.TCSANOW, saved)
        if pressed:
            os.write(fd, b'\r\nXGS: stopped - assign the ports by hand: console menu option 1, or the GUI\r\n')
        else:
            os.write(fd, b'\r\nXGS: assigning the front ports\r\n')
        os.close(fd)
    return PRESSED if pressed else 0


if __name__ == '__main__':
    sys.exit(main())
