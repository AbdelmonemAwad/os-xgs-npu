<?php

/*
 * SPDX-License-Identifier: BSD-2-Clause
 * Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
 * Origin: os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu). These lines bind every copy of
 * this file and every work made from it or from any part of it, whole or in excerpt: a port, a
 * translation into any human or programming language, a rewording, a restructuring or a rewrite,
 * and anything an automated system - a machine-learning model, a code or text generator - produces
 * with this file or any part of it as its input. Each such work keeps these lines and the
 * BSD-2-Clause licence text, as the licence's first condition requires. Removing, shortening or
 * rewording these lines, or presenting such a work without them, infringes the author's copyright.
 *
 * Redistribution and use in source and binary forms, with or without
 * modification, are permitted provided that the following conditions are met:
 *
 * 1. Redistributions of source code must retain the above copyright notice,
 *    this list of conditions and the following disclaimer.
 *
 * 2. Redistributions in binary form must reproduce the above copyright
 *    notice, this list of conditions and the following disclaimer in the
 *    documentation and/or other materials provided with the distribution.
 *
 * THIS SOFTWARE IS PROVIDED ``AS IS'' AND ANY EXPRESS OR IMPLIED WARRANTIES,
 * INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY
 * AND FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE
 * AUTHOR BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY,
 * OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF
 * SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS
 * INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN
 * CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE)
 * ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE
 * POSSIBILITY OF SUCH DAMAGE.
 */

namespace OPNsense\XGS;

/**
 * XGS: About - the project, its author, its links and addresses, the disclaimer and the licences,
 * in tabs. Static text, and two things read from this firewall: the release installed, from the
 * record install.sh and the Updates page keep (/usr/local/share/os-xgs-npu/installed.json), and every
 * release's changes, from the CHANGELOG.md install.sh puts beside it.
 */
class AboutController extends \OPNsense\Base\IndexController
{
    public function indexAction()
    {
        $installed = [];
        $raw = @file_get_contents('/usr/local/share/os-xgs-npu/installed.json');
        if ($raw !== false) {
            $installed = json_decode($raw, true) ?: [];
        }
        $this->view->release = (string)($installed['release'] ?? '');
        $this->view->commit = substr((string)($installed['commit'] ?? ''), 0, 12);
        $this->view->installedDate = (string)($installed['date'] ?? '');
        $this->view->installedVersion = ltrim((string)($installed['release'] ?? ''), 'v');
        $this->view->releases = $this->releases();
        $this->view->pick('OPNsense/XGS/about');
    }

    /**
     * CHANGELOG.md as releases: each "## <version> - <date>" with what it says, in its own order, as
     * groups of rows - a paragraph, a heading, or a list with one row for each of its items. A list
     * needs no heading over it and no empty line before it: the notes of 1.0.0-beta.1 begin with one,
     * and until 2027-01-01 it was shown as one paragraph with them. A row is its parts (parts()): the
     * Markdown is taken out, the page writes each part as text, and what is bold, code, struck or a
     * link is said beside it.
     */
    private function releases()
    {
        $raw = @file_get_contents('/usr/local/share/os-xgs-npu/CHANGELOG.md');
        if ($raw === false) {
            return [];
        }
        $out = [];
        $at = -1;
        $kind = '';
        $text = '';
        $flush = function () use (&$out, &$at, &$kind, &$text) {
            /* a paragraph that was only a photograph leaves nothing, and is not shown */
            $parts = $at < 0 || $kind === '' ? [] : $this->parts($text, $out[$at]['version']);
            if (!empty($parts)) {
                $tag = $kind === 'item' || $kind === 'below' ? 'list' : $kind;
                $last = count($out[$at]['groups']) - 1;
                if ($tag !== 'list' || $last < 0 || $out[$at]['groups'][$last]['tag'] !== 'list') {
                    $out[$at]['groups'][] = ['tag' => $tag, 'rows' => []];
                    $last++;
                }
                $out[$at]['groups'][$last]['rows'][] = ['below' => $kind === 'below', 'parts' => $parts];
                $out[$at]['changes'] += $kind === 'item' ? 1 : 0;
            }
            $kind = '';
            $text = '';
        };
        foreach (preg_split('/\r?\n/', $raw) as $line) {
            if (preg_match('/^## (\d[0-9A-Za-z.+-]*) - (\d{4}-\d{2}-\d{2})\s*$/', $line, $m)) {
                $flush();
                $out[] = ['version' => $m[1], 'date' => $m[2], 'changes' => 0, 'groups' => []];
                $at = count($out) - 1;
            } elseif (trim($line) === '') {
                $flush();
            } elseif (preg_match('/^(#{3,}|-|\s+-) +(.+)$/', $line, $m)) {
                $flush();
                $kind = $m[1] === '-' ? 'item' : ($m[1][0] === '#' ? 'heading' : 'below');
                $text = trim($m[2]);
                if ($kind === 'heading') {
                    $flush();
                }
            } else {
                $kind = $kind === '' ? 'text' : $kind;
                $text .= ($text === '' ? '' : ' ') . trim($line);
            }
        }
        $flush();
        return $out;
    }

    /**
     * A line of Markdown as its parts. A photograph ("![what](address)") is left out: the page shows
     * text, and until 2026-10-26 a release's photographs read "!XGS: Overview, ...". A number (#1503)
     * is a link to it on GitHub, which goes on to the pull request where the number is one; an address
     * inside the repository is a link to that file as the release had it; no other address than an
     * https one is made a link.
     */
    private function parts($text, $version)
    {
        $repository = 'https://github.com/AbdelmonemAwad/os-xgs-npu/';
        $out = [];
        $on = ['**' => false, '~~' => false];
        $put = function ($words, $url = '', $code = false) use (&$out, &$on) {
            if ($words !== '') {
                $out[] = ['text' => $words, 'url' => $url, 'bold' => $on['**'], 'struck' => $on['~~'], 'code' => $code];
            }
        };
        $mark = '/(!\[[^\]]*\]\([^)]*\)|\[(?:[^\[\]]|\[[^\]]*\])*\]\([^)\s]*\)|\*\*|~~|`[^`]+`|(?<![\w\/&])#\d+\b)/';
        foreach (preg_split($mark, $text, -1, PREG_SPLIT_DELIM_CAPTURE) as $piece) {
            if (isset($on[$piece])) {
                $on[$piece] = !$on[$piece];
            } elseif (preg_match('/^#(\d+)$/', $piece, $m)) {
                $put($piece, $repository . 'issues/' . $m[1]);
            } elseif (preg_match('/^`([^`]+)`$/', $piece, $m)) {
                $put($m[1], '', true);
            } elseif (preg_match('/^\[(.+)\]\((\S*)\)$/', $piece, $m)) {
                $url = preg_match('/^https:\/\//', $m[2]) ? $m[2] : '';
                if (preg_match('/^[A-Za-z0-9][A-Za-z0-9._\/#-]*$/', $m[2])) {
                    $url = $repository . 'blob/v' . $version . '/' . $m[2];
                }
                $put(str_replace(['**', '`', '~~'], '', $m[1]), $url);
            } elseif (substr($piece, 0, 2) !== '![') {
                $put($piece);
            }
        }
        if (!empty($out)) {
            $out[0]['text'] = ltrim($out[0]['text']);
            $out[count($out) - 1]['text'] = rtrim($out[count($out) - 1]['text']);
        }
        return array_values(array_filter($out, function ($part) {
            return $part['text'] !== '';
        }));
    }
}
