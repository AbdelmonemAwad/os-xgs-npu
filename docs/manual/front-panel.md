<!-- reviewed: 2027-01-01 -->
# XGS: Front Panel

What the small display on the front of the appliance shows, in which order, and what its keys do.

This page belongs to the plugin **os-frontpanel**. Install it from the **Plugins** tab of [XGS:
Updates](xgs-updates.md). On a model without a display there is nothing for it to do.

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: Front Panel** in the menu |
| What it sets | The screens, their order, your own message, and the four keys |
| What it changes | The display alone |
| When to open it | You want another text on it, or the display shows nonsense |
| How to see it here | The **Preview** tab draws every screen as the display shows it, once you have pressed **Apply** |

## Choose what it shows

![The Settings tab: the screens in the rotation, and the two lines of the message](../images/manual/front-panel/settings.webp)

| | | |
| --- | --- | --- |
| 1 | **Enabled** | Without it the display keeps the last thing it showed |
| 2 | **Reboot and shutdown from the panel** | Whether the display's own menu may do that. Each asks once more before it does |
| 3 | **Seconds per screen** | How long each one stays |
| 4 | **Rotation** | The screens it goes through. Drag them into the order you like, and take out what you do not need |
| 5 | **Message, first line**, **second line** | Two lines of your own, for example the name of the site and a telephone number |

The first time the page may show a notice with the button **Put these in the settings**: press it, and it fills in what
fits the display of your appliance. Then tick **Enabled**, press **Apply**, and look at the **Preview** tab:

![The Preview tab: every screen of the rotation, as the display draws it](../images/manual/front-panel/preview.webp)

A line that is too long is cut where you see it cut here. The display knows Latin letters only.

## What the keys do

![The Buttons tab: the drawing of the display with its four keys, and what each one does](../images/manual/front-panel/buttons.webp)

| Key | New install |
| --- | --- |
| **Enter** | Opens the menu |
| **Esc** | Back to the screens |
| **▲** and **▼** | The screen before, the screen after |

To change one, click it on the drawing and choose what it does: go to a certain screen, for example. In the menu itself
the keys keep their meaning, whatever you choose here.

## When something is wrong

| You see | What to do |
| --- | --- |
| The display is dark or keeps its old text | **Diagnostics** tab: does the service run? If not, press **Put these in the settings** where the page offers it, tick **Enabled** and press **Apply** |
| The text starts in the middle of the line | **Align the text**, on the Settings tab: a ruler appears, and you choose its first character |
| Characters are missing or wrong | See whether the page shows a notice with **Put these in the settings**: press it, then **Apply**. On an older XG model raise the **Delay multiplier** by one; on an XGS it changes nothing |
| *Port health* is missing | It needs the plugin [Link Health](link-health.md). A screen that has nothing to say is left out |
| A key does nothing | **Learn the codes from the panel**, on the Buttons tab, and press each key when it asks for it |

## Questions

**Can somebody shut my firewall down from the front?** Only through the menu, and only after a second question. Take the
tick from **Reboot and shutdown from the panel**, and it is not offered at all.

**Which temperature does it show?** The processor's: the mean of its cores, and beside it the warmest one.

## More

- [os-frontpanel](https://github.com/AbdelmonemAwad/os-frontpanel): the plugin, its menu, and the displays it knows
