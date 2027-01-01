<!-- reviewed: 2027-01-01 -->
# XGS: File Types

Stops whole kinds of files on their way in: no Windows programs, no scripts, no documents with macros. Or it only
writes down that one came.

This page belongs to the plugin **os-filetypes**. Install it from the **Plugins** tab of [XGS: Updates](xgs-updates.md).

> **It does not see into HTTPS.** Nearly all web pages are encrypted, and a file inside is hidden from every firewall
> that does not open the encryption. This page works on plain HTTP: old devices, internal servers, some updates.

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: File Types** in the menu |
| What it does | Writes rules for OPNsense's own Intrusion Detection, one for each kind of file |
| What it changes | Files of a blocked kind do not arrive any more, over HTTP |
| What it needs | **Services: Intrusion Detection** switched on. To block, in **IPS mode** |
| When to open it | Once to set it up, and later to see what was stopped |

## Set it up

![The Types tab: seven kinds of files, and what is done with each](../images/manual/file-types/types.webp)

| | | |
| --- | --- | --- |
| 1 | The cards | Whether the Intrusion Detection runs, and whether it sees enough of each connection |
| 2 | **Action** | *Allow* does nothing, *Log* writes it down, *Block* stops it |
| 3 | **By content** | Looks at how the file begins. A false name does not help |
| 4 | **By extension** | Looks at the name only. Easily changed by whoever sends it |
| 5 | **In force** | What really happens now, after **Apply** |

1. Set **Services: Intrusion Detection** to *Netmap (IPS)* and switch it on.
2. In [XGS: Settings](xgs-settings.md) switch **Inspect, then hardware** on. Else the coprocessor takes each connection
   after its first packets, and the file is not seen.
3. Here, on the **Settings** tab, tick **Enable** and press **Apply**.
4. On the **Types** tab begin with *Log* everywhere: press the pencil in a row, choose *Log* as the **Action**, and
   save. Then press **Apply**. Look at it for a week.
5. Then set *Windows programs and libraries* and *Office documents with macros* to *Block*, and apply again.

## See what came

![The Matches tab: each file that was seen, from where, and whether it was stopped](../images/manual/file-types/matches.webp)

The **Matches** tab lists each file, who asked for it, where it came from, and what was done.

## When something is wrong

| You see | What to do |
| --- | --- |
| *start only* on the card **Inspection** | Step 2 above is missing |
| *Block* cannot be chosen | The Intrusion Detection runs in IDS mode, which can only watch |
| A program came through all the same | It came over HTTPS. That cannot be seen here |
| Web pages stop loading properly | *Scripts* blocks the scripts of every plain web page as well. Set it to *Log* |

## More

- [os-filetypes](https://github.com/AbdelmonemAwad/os-filetypes): each kind of file, and how it is recognised
- [Block Lists](block-lists.md): stops whole servers, HTTPS or not
