<!-- reviewed: 2027-01-01 -->
# XGS: Quotas

So much and no more: 5 GB a day for the tablet, three hours a day for the games console, 100 GB a month for the camera.
When it is used up the device has no network until the next day, week or month begins.

This page belongs to the plugin **os-quota**. Install it from the **Plugins** tab of [XGS: Updates](xgs-updates.md).

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: Quotas** in the menu |
| What it does | Counts what each device, person or group moves, and stops it at the limit you set |
| What it changes | It blocks a device that has used up its quota. Nobody else notices anything |
| When to open it | To give a quota, to see who has used how much, or to start a count again |
| How fresh it is | Counted once a minute |

## What you see

![The Quotas page: four cards, and for each device what it has used of its quota](../images/manual/quotas/quotas.webp)

| | | |
| --- | --- | --- |
| 1 | **Over quota** | How many have used theirs up and are blocked now |
| 2 | **Near the limit** | How many have used more than 80 percent |
| 3 | **Volume** | Used, of what is allowed, both directions together |
| 4 | **Time** | Minutes of real use. A console that only waits does not count |
| 5 | **This cycle** | How it stands now: under the limit, near it, or over it and since when |

## Give a quota

![The form of a quota: for whom, how much, how long, and for which period](../images/manual/quotas/form.webp)

1. On the **Settings** tab tick **Enable**, and press **Apply** there. You need this once only.
2. On the **Quotas** tab press **+**.
3. **Host**: the MAC address of the device is best. An IP address changes, and then the wrong one is stopped.
4. **Volume (MB)**, **Time (minutes of use)**, or both. 1000 MB is 1 GB. What stays empty has no limit.
5. **Cycle**: a day, a week or a month, and when it begins.
6. Save, and press **Apply**.

A quota can also be for a person or a group, on whatever device they sit. That needs the plugin
[User Identity](user-identity.md).

## Give somebody more

The arrow in the row, **Reset the count**, starts it again from nothing. The device has its network back at once.

## When something is wrong

| You see | What to do |
| --- | --- |
| A download went over the limit | The count comes once a minute, so a fast one can pass it by as much as it moves in that minute |
| **Volume** hardly grows | In [XGS: Settings](xgs-settings.md) tick **Count hardware traffic in pf**. Without it, what the coprocessor forwards is not counted |
| A blocked device keeps on | It has a second address. Use its MAC address, not its IP address |
| *not found in User Identity* | The person or group was deleted there. Choose another one |

## Questions

**Will I be told?** Yes, if [Network Report](network-report.md) is installed: once near the limit, and once at it.

**Does the count survive a restart?** Yes. It goes on where it was.

**Two quotas for one device?** Yes: for example three hours a day, and 100 GB a month.

## More

- [os-quota](https://github.com/AbdelmonemAwad/os-quota): what counts as a minute of use, and what was measured
