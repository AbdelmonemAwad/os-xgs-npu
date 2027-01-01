<!-- reviewed: 2027-01-01 -->
# XGS: Link Health

Which cables are good, and which are damaged. The page reads the broken frames that each port's driver counts, says how
bad it is, and helps you find the right socket on the appliance.

This page belongs to the plugin **os-linkhealth**. Install it from the **Plugins** tab of [XGS:
Updates](xgs-updates.md).

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: Link Health** in the menu |
| What it shows | A verdict for each port, with its reason, and the front of the appliance drawn in the same colours |
| What it changes | Nothing on the network. It can make a socket blink, and send test traffic when you ask it to |
| When to open it | The network is slow or breaks off, or you stand before the appliance and look for a socket |
| How fresh it is | A sweep every minute. The time of the last one is on the first card |

## Which cable is bad?

![The Ports tab: four cards, then each port with its errors, its verdict and the reason](../images/manual/link-health/ports.webp)

| | | |
| --- | --- | --- |
| 1 | **Health** | How many ports are clean, and how many are not |
| 2 | **Serves** | The device behind the port, where it is known |
| 3 | **Errors in this window** | Broken frames out of all that arrived. *0 ppm* is what a good cable has |
| 4 | **Verdict** | The word, and under it the reason in one sentence |
| 5 | The buttons | All about this port, make its socket blink, test it |

| Verdict | It means | What to do |
| --- | --- | --- |
| *clean* | No errors | Nothing |
| *watch* | A few frames break | Look again tomorrow |
| *warning*, *failing* | Many break, or the link keeps going down | Change the cable first. If it stays, try another port, then the device |
| *no traffic* | A link, and too little passes to judge it | Nothing. Or press **Test this port** |
| *down* | No link | No cable, or the other end is off |
| *disabled* | You switched it off in OPNsense | Nothing |

*Negotiated 100 Mbit/s where the port supports 1 Gbit/s* is nearly always a broken wire in the cable: it works, at a
tenth of its speed.

The front ports of an XGS are behind its switch and its coprocessor. These throw a damaged frame away before the
firewall can count it, so what this page knows of them is the link: its speed, and how often it is lost. The damaged
frames stand on the **Counters** tab of [XGS: Ports](xgs-ports.md#find-a-bad-cable).

## Which socket is it?

![The Front panel tab: the appliance drawn, each socket in the colour of its verdict](../images/manual/link-health/faceplate.webp)

The **Front panel** tab draws your appliance. Stand in front of it and press the small light above a socket in the
drawing, or **Blink this socket** in the port's row on the **Ports** tab: its light blinks for half a minute. Then say
whether it was the right one. The link stays up all the while.

A port without this button has no such light. **Beat this activity light**, in its row, does it with the light that
blinks for traffic, if a cable with a device behind it is in the socket.

## Test a cable

**Test this port** sends frames to a device that you choose from those seen behind the port. It counts those that come
back damaged, and those that do not come back at all. Both ends carry real traffic, for three minutes at the most, so do
it when nobody minds. The result stays on the **Port detail** tab. A few lost frames alone are no fault: a busy device
leaves some unanswered.

## Be told when a cable goes bad

![The Settings tab: who is told, and from which count of errors](../images/manual/link-health/settings.webp)

1. On the **Settings** tab write an e-mail address into **Send alerts to**. The mail goes out through the server that
   stands under **Services: Monit: Settings**: without one there, nothing can be sent.
2. Choose the language, and whether a port that recovers is worth a mail too.
3. Press **Save**.

The limits above it are in broken frames for each million. Leave them as they are: they hold for every port. In the
list at the bottom a port can get a name of its own, or be left out: take the tick from **Watched** for a port that you
know to be noisy or unused.

## Questions

**A port with a good cable says "no traffic".** Then too few frames passed to judge it: a thousand are needed. It is
not a fault.

**Every port shows errors at once.** Then it is not the cables. Restart the appliance, and if it stays, send a report
with [XGS: Problem Reports](xgs-problem-reports.md).

## More

- [XGS: Ports](xgs-ports.md): the same ports, with their addresses and speeds
- [os-linkhealth](https://github.com/AbdelmonemAwad/os-linkhealth): the plugin, and all that was measured with it
