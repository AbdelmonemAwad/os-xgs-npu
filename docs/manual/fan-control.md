<!-- reviewed: 2027-01-01 -->
# XGS: Fan Control

How warm every part of the appliance is, now and over the last month, and how fast its fans turn. On some models you
can also make them quieter, or drive them yourself.

This page belongs to the plugin **os-fanctl**. Install it from the **Plugins** tab of [XGS: Updates](xgs-updates.md).

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: Fan Control** in the menu |
| What it shows | Every temperature with its lowest, mean and highest value, and the speed of each fan |
| What it changes | Nothing, until you switch it on yourself on the **Settings** tab |
| When to open it | The appliance is loud or hot, or you have moved it to another place |
| How fresh it is | Read as the page opens. A record is kept once a minute, for a month |

## Is my appliance too hot?

![The Readings tab: four cards, then a bar for each temperature with its lowest, mean and highest value](../images/manual/fan-control/readings.webp)

| | | |
| --- | --- | --- |
| 1 | **Hottest** | The warmest part at this moment, and which one it is |
| 2 | The fans | How fast each one turns. One that should turn and does not is called *STOPPED* |
| 3 | **Fans held by** | *the hardware*: the appliance runs them by its own rules. *this plugin*: you do |
| 4 | **Over** | The time that lowest, mean and highest are taken from |
| 5 | A temperature | The bar is the reading now. The time it spent above 60 and 70 °C stands under it |

What is usual for an XGS 3300 at rest: the coprocessor at about 75 °C, the processor between 45 and 60 °C, the air that
goes in at 30 °C.

| You see | It means | What to do |
| --- | --- | --- |
| **inlet air** above 40 °C | It breathes warm air | Give it room, or a cooler place |
| All temperatures higher than a month ago, and the same air | Dust | Clean the air slots |
| One temperature far above what it was | One part works harder, or lost its cooling | Look at **Load** below: is the processor busy? |
| *STOPPED* beside a fan | It stands still | Switch the appliance off and look at the fan. The processor slows itself down before it is harmed, and that is no way to go on |

## Make it quieter: XGS 3100 and 3300

![The Settings tab with Board fan curve set to Quiet](../images/manual/fan-control/quiet.webp)

These models run their fans themselves, and have two ways of doing it. An XGS 2100 or 2300 runs the quieter one from
the start, and this setting changes nothing there.

1. Open the **Settings** tab and tick **Enabled**.
2. For **Board fan curve** choose *Quiet - the lower curve of the same board*.
3. Press **Apply**.

At rest the fans of an XGS 3300 then make about 5,400 turns a minute in place of 7,200, and its coprocessor is about 5
°C warmer. The fans still get faster with heat, and if a part becomes too warm the standard curve comes back by itself.

## Drive the fan yourself: XGS 116 and 136

Here the plugin can set the fan. It is careful with that, for a fan that stops is the one fault nobody hears. How slowly
the fan of these models may turn is not known beforehand. So the first step is to find it out for yours. Another small
model may have a board that the plugin does not know: then it shows the fan, and does not drive it.

1. Stand beside the appliance. On the **Hardware** tab find your fan, write a percentage beside it and press
   **Measure the floor at this duty**. The plugin sets it, watches the fan, and gives it back. If the fan went on
   turning, one step above that is its floor from now on: the plugin never sets it lower. This works only while
   **Enabled**, on the **Settings** tab, is off.
2. On the **Settings** tab tick **Enabled**, choose your fan under **Fans to control**, and tick **I accept an
   unconfirmed table entry**: without it nothing is driven on these models.
3. For **Mode** choose *Follow the temperature curve*. The curve is drawn below as you change its points. Without a
   measured floor only *Hold one fixed duty* at 100 % is accepted.
4. Press **Apply**. The card **Fans held by** says *this plugin* from now on.

It writes nothing while one of its six conditions is not met. A line above the tabs says how many are: press it, and
each one shows with a green tick or an orange cross. To give the fan back, take the tick from **Enabled**.

## Questions

**Is 75 °C for the coprocessor bad?** No. On an XGS 3300 that is its usual reading, for months on end.

**Why can I not set a speed on my XGS 3300?** Its board has no way to be told one. It offers the two curves, and
nothing between them.

**Does the record fill my disk?** No. Its length is fixed: new values take the place of the oldest.

## More

- [os-fanctl](https://github.com/AbdelmonemAwad/os-fanctl): the plugin, and all that was measured with it
- [XGS: Settings](xgs-settings.md#the-hardware-tab): **Hardware watchdog**, for an appliance that hangs
