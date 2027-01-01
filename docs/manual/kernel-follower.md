<!-- reviewed: 2027-01-01 -->
# XGS: Kernel Follower

A driver fits one kernel only. When OPNsense brings a new kernel, each driver has to be built for it again before the
restart, or its device is dead afterwards. This page shows that it is done.

This page belongs to the plugin **os-kernelfollow**. The coprocessor's own driver does not need it: the XGS plugin
follows the kernel by itself. It is for other drivers that you have built on this appliance.

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: Kernel Follower** in the menu |
| What it shows | The kernel that runs, the kernel of the next start, and whether each driver fits it |
| What it changes | It builds the drivers in its list for the new kernel, by itself |
| When to open it | Before the restart that ends an update of OPNsense |
| How fresh it is | It looks every five minutes, and again when an update runs and when you restart |

## May I restart now?

![The Kernel Follower page: the kernel running, the one of the next boot, and the drivers built for them](../images/manual/kernel-follower/page.webp)

| | | |
| --- | --- | --- |
| 1 | **Kernel running** | The one you work with now |
| 2 | **Next boot** | *the same kernel*, or a newer one that waits for the restart |
| 3 | **State** | *matches*: this driver fits the kernel of the next start |
| 4 | **Followed by** | Who takes care of this driver. *os-xgs-npu* is the XGS plugin itself |

Restart when every row says *matches*. If one does not, look at **Followed by** in its row:

- *this plugin*: press **Follow now** and wait. The build runs in front of you, and takes a few minutes.
- *os-xgs-npu*: this button does nothing for it. Wait five minutes and look again. If it still does not match, open
  [XGS: Updates](xgs-updates.md#the-driver), where it says why.

## The settings

| Setting | What it does |
| --- | --- |
| **Follow the kernel** | Builds by itself. Without it only **Follow now** does |
| **Fetch kernel sources** | Downloads what a build needs, about 350 MB, from OPNsense's own repository. Without it a build works only if it is there already |
| **Remove old kernel sources** | Gives the space back once the new kernel has proved itself |
| **Settle time** | How many hours that takes |

## When something is wrong

| You see | What to do |
| --- | --- |
| A row of *this plugin* does not say *matches* after **Follow now** | Do not restart yet. The lines of the build name the reason |
| The build says that it has no sources | Tick **Fetch kernel sources**, and see that the appliance reaches the Internet |
| You have restarted, and a device is gone | If its driver is one of *this plugin*: press **Follow now**, then restart once more. If the front ports are gone: [XGS: Updates](xgs-updates.md#the-driver) |

## Questions

**Do I need this plugin on an XGS?** Not for the front ports. Only if you have built a driver of your own.

## More

- [os-kernelfollow](https://github.com/AbdelmonemAwad/os-kernelfollow): how a driver is put on its list
- [XGS: Updates](xgs-updates.md)
