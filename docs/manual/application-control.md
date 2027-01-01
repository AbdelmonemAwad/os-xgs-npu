<!-- reviewed: 2027-01-01 -->
# XGS: Application Control

Shows which programs use your network: video, chat, updates, games. And blocks the one you name, for everybody or for a
single device.

This page belongs to the plugin **os-appcontrol**. Install it from the **Plugins** tab of [XGS:
Updates](xgs-updates.md).

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: Application Control** in the menu |
| What it does | Recognises the program behind each connection, and blocks or reports it if you say so |
| What it changes | Nothing, until you make a rule |
| When to open it | You want to know what your network is busy with, or a program has to stop |
| What it cannot do | Look inside encrypted traffic. It knows the program by how the connection begins |

## See what is going on

1. **Classify connections**, on the **Settings** tab, is on from the start. If somebody switched it off, tick it and
   press **Apply**.
2. Let the network work for a few minutes, then open **Applications**.

![The Applications tab: each program, its kind, and how many connections it had](../images/manual/application-control/applications.webp)

| | | |
| --- | --- | --- |
| 1 | **Application** | The program or service |
| 2 | **Category** | Its kind: video, chat, social network |
| 3 | **Connections** | How many it had since the counting began |
| 4 | **Blocked** | Whether it is blocked, and how many of its connections were cut |

## Block a program for one device

![The Rules tab: two rules that block and one that only reports](../images/manual/application-control/rules.webp)

1. On the **Rules** tab press **+**.
2. **Action**: *Block*. Or *Alert*, to be told only: that needs **Services: Intrusion Detection** switched on, and the
   alerts are shown there.
3. **Source**: the device, for example *192.168.1.33*, or a whole network such as the guests'.
4. **Application**: for example *TikTok*.
5. **Description**: say for whom and why. Save, and press **Apply**.

The first connection opens for a moment: it has to begin before anybody can know what it is. It is cut after 10 to 70
seconds. The next ones to that server do not open at all.

To block a program for everybody, choose it on the **Settings** tab under **Blocked applications**.

## When something is wrong

| You see | What to do |
| --- | --- |
| A blocked program still works a little | It uses many servers, and each has to be seen once. Wait some minutes |
| Something else stopped as well | It shares a server with the blocked program. Look at **Applications**, and block for one device instead of for everybody |
| Many connections under **Unknown** | That is usual. They are programs without a name of their own, or web pages |
| The list is empty | **Classify connections** is off, or not applied yet |

## Questions

**Does it slow my network?** It reads a copy of the traffic and stands in nobody's way.

**Can I send one program over another Internet line?** Yes. Choose it on the **Settings** tab under **Application
tables**, and press **Apply**: it then has an alias, for example *appcontrol_YouTube*. A whole kind has one already, for
example *appcontrol_cat_Video*. Use it as the destination of a rule under **Firewall: Rules**, and choose the gateway
there.

**May I read what people write?** No. It shows the program, not what is in it.

## More

- [Block Lists](block-lists.md): stops web pages by name, before a connection opens
- [Traffic Priority](traffic-priority.md): lets a program go first instead of blocking it
- [os-appcontrol](https://github.com/AbdelmonemAwad/os-appcontrol): how programs are recognised, and what was measured
