<!-- reviewed: 2027-01-02 -->
# XGS: Problem Reports

When something goes wrong in the drivers, in an update or in one of the plugins, the appliance writes down what
happened. Here you read it, and decide whether it is sent. Addresses, names and serial numbers are taken out before
you ever see it.

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: Problem Reports** in the menu |
| What it shows | Each problem the appliance noticed: when, in which part, how often, and whether it was sent |
| What it changes | What leaves the appliance: nothing by itself, until you say otherwise |
| When to open it | A notice in OPNsense's status says that a report is waiting, or you want to report something yourself |
| How fresh it is | The appliance looks as it starts, and every five minutes. **Look now** does not wait |

## A report is waiting

![The Problem Reports page: four cards, the setting for sending, and the list of reports](../images/manual/xgs-problem-reports/page.webp)

| | | |
| --- | --- | --- |
| 1 | **Waiting** | How many reports have not been sent |
| 2 | **Problem reports** | What happens to a new one: it waits for you (*Manual*), is sent by itself (*Automatic*), or is never written (*Off*) |
| 3 | **Status** | *waiting*: not sent. A number: the issue that was opened from it, with a lock when it is in a private repository, and *seen again* beside it when it has happened since. *not sent yet*: sending was tried and failed, the reason shows when you rest on it. *dismissed*: kept here only |
| 4 | **Problem** | What went wrong, in one line. The same again is not a new row: **Times** counts it |
| 5 | **What is sent** | Opens the whole text, just as it would leave |
| 6 | **Send now**, **Dismiss** | Send this one, or keep it here and out of the count |

### 1. Read it

![What is sent: what happened, the evidence and the appliance, with every address replaced](../images/manual/xgs-problem-reports/what-is-sent.webp)

**What is sent** shows the report to its last line. Look through it: an address stands there as a word in its
place, and so does a serial number.

### 2. Send it, or do not

**Send now** opens an issue in the repository of the part it belongs to, in the project's name. You need no GitHub
account, and yours is not named. The row then has a link to the issue: there you can read the answer. On OPNsense's
Business Edition it goes elsewhere: see [Questions](#questions).

**Dismiss** sends nothing. The row stays, in case you think of it again.

## Report something yourself

![Report a problem: which part, a title, and what happened](../images/manual/xgs-problem-reports/report-a-problem.webp)

1. Press **Report a problem**, under the list.
2. Choose the part. If you do not know which, leave *os-xgs-npu*.
3. Give it a **Title**: what is wrong, in a few words.
4. Write what happened and what you had expected, and when. English is best, and any language will do.
5. **Add to the list**. It waits there like any other, and goes when you press **Send now**.

If you want an answer by e-mail, give a **Contact address** under *Sending*. It is not written into the issue, which
everybody can read.

## When somebody helps you

**Support bundle** makes one file with what a helper needs: what these pages read, the drivers' counters, the
messages of the start. No password, no certificate and no configuration is in it, and addresses are replaced. It is
sent nowhere. You download it, and decide who gets it.

## The settings

They stand under *Sending*. None of them holds until you press **Apply**.

| Setting | What it does | New install |
| --- | --- | --- |
| **Problem reports** | *Manual*: each waits for you. *Automatic*: each is sent as it is found, a repeated one once a day at most. *Off*: nothing is looked for | Manual |
| **Contact address** | An e-mail address, for questions about your reports. It may stay empty | Empty |
| **Count this appliance** | Once a day the appliance tells the project's site that it is there: a random number, its model, its release. Nothing else | Off |

## Questions

**Are my addresses in it?** No. Addresses, MACs, serial numbers and names of computers are replaced before the
report is written into the list. Read *What is sent*, and see for yourself.

**My appliance runs OPNsense's Business Edition. Where does my report go?** To a private repository of the project,
not to the public ones. The row then shows a lock and the issue's number without a link, since it cannot be opened
from outside. If you want an answer, give a **Contact address**.

**What does it notice?** An error in the log from the driver or a plugin, a page that failed, an update that did not
finish, a driver that did not start, a kernel that crashed, a restart nobody asked for.

**A report says "restart without shutdown", and I pulled the plug.** Then it is right, and harmless. Dismiss it.

**Where do OPNsense's own crashes go?** To OPNsense, under **System: Firmware: Reporter**, as always. This page is
only for the coprocessor and the plugins.

**May I switch it off?** Yes: **Problem reports** to *Off*, then **Apply**. The project then learns of a fault on your
model only when you write.

## More

- [Problem reports](../problem-reports.md): each kind of report, and every rule by which something is taken out
- [The pages, one by one](../guide/the-pages.md#xgs-problem-reports): how this page came to be as it is
