<!-- reviewed: 2027-01-01 -->
# XGS: Link Health

Which cables are good, and which are damaged. The page reads how many frames arrived broken at each port, says how bad
it is, and helps you find the right socket on the appliance.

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
| 2 | **Serves** | The device behind the port, where it is known. A port that leads to a provider shows nobody |
| 3 | **Errors in this window** | Broken frames out of all that arrived. *0 ppm* is what a good cable has |
| 4 | **Verdict** | The word, and under it the reason in one sentence |
| 5 | The buttons | All about this port, make its socket blink, test it |

In the picture F1 is the bad one: of every hundred frames that reached it, three were broken. Its cable is the first
thing to change.

In a narrow window some columns are left out. What they hold is on the **Port detail** tab: the first button in the
port's row opens it.

| Verdict | It means | What to do |
| --- | --- | --- |
| *clean* | No errors | Nothing |
| *watch* | A few frames break | Look again tomorrow |
| *warning*, *failing* | Many break, or the link keeps going down | Change the cable first. If it stays, try another port, then the device |
| *no traffic* | A link, and too little passes to judge it | Nothing. Or press **Test this port** |
| *unknown*, *first look at this port* | Not measured yet: the appliance started a moment ago | Wait, ten minutes at the most |
| *unknown*, *broken frames are not counted* | A link, and nothing counts the frames that arrive broken there | Look at its speed and at how often the link is lost |
| *down* | No link | No cable, or the other end is off |
| *disabled* | You switched it off in OPNsense | Nothing |

*Negotiated 100 Mbit/s where the port supports 1 Gbit/s* is nearly always a broken wire in the cable: it works, at a
tenth of its speed.

The front ports of an XGS are behind its switch and its coprocessor, and these throw a broken frame away before the
firewall can count it. So the page asks them:

- **On an XGS 2100, 2300, 3100 or 3300** it reads every five minutes what they counted, and judges the port by what came
  between two readings. So it is *unknown* for some minutes after a start. Each kind of error stands on the **Counters**
  tab of [XGS: Ports](xgs-ports.md#find-a-bad-cable) too.
- **On an XGS 87 to 138** these frames are not counted yet. A front port with a link is *unknown* there, in grey, unless
  its speed or the losses of its link say that something is wrong.

Before release 1.0.15 of the plugin every front port of an XGS was called *clean*, whatever its cable did, before 1.0.16
only a port in a bridge showed who is behind it, and before 1.0.17 a port of an XGS 2100 to 3300 was called *not counted*
in the first minutes after a start. Take the update from the **Plugins** tab.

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

A port that leads to a provider offers nobody, for the device there is the provider's. To test its cable:

1. On the **Settings** tab press **+** below the list at the bottom.
2. Into **Port** write the name from the **Interface** column of the **Ports** tab, such as *oxp3*.
3. Into **Test neighbour** write the address of the device at the cable's other end, such as the provider's router.
4. Press **Save**. After the next sweep, a minute at the most, **Test this port** offers that address.

An address that is not at the end of this cable is refused, and nothing is sent.

A port that is *unknown* cannot be tested this way: nothing would count the damaged frames. Put another cable in, and
see whether the speed is right and the link stays.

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
