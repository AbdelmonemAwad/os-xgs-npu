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
 */

namespace OPNsense\RRD\Types;

/**
 * The connections the XGS coprocessor forwards by itself, for Reporting: Health, in
 * /var/db/rrd/system-xgs-flows.rrd: listed under System as "xgs-flows", described by
 * scripts/health/definitions/system-xgs-flows.xml. A file of its own because its scale (up to two
 * million) has nothing to do with a load or a percentage. Its figure comes from the same
 * collector as the load (Stats/XGSCoprocessor.php), and only where a driver counts it.
 */
class XGSFlows extends Base
{
    protected int $ds_heartbeat = 120;
    protected int $ds_min = 0;
    protected int $ds_max = 100000000;
    protected static string $stdfilename = 'system-xgs-flows.rrd';

    public function __construct(string $filename)
    {
        parent::__construct($filename);
        $this->addDataset('flows', 'GAUGE');
    }

    public static function wantsStats()
    {
        return 'XGSCoprocessor';
    }

    public static function payloadSplitter(array $payload)
    {
        if (isset($payload['flows'])) {
            yield static::$basedir . static::$stdfilename => $payload;
        }
    }
}
