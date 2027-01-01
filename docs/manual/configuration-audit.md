<!-- reviewed: 2027-01-01 -->
# XGS: Configuration Audit

Looks through your settings for the mistakes that open a firewall: a password from the factory, a rule that lets
everything in, a login without a second factor. For each it says where to mend it.

This page belongs to the plugin **os-configaudit**. Install it from the **Plugins** tab of [XGS:
Updates](xgs-updates.md).

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: Configuration Audit** in the menu |
| What it does | Reads the configuration, gives it points, and lists what is wrong |
| What it changes | Nothing. You mend it yourself, on OPNsense's own pages |
| When to open it | After the first setup, and after each larger change |
| How fresh it is | It runs every night at 03:30, and when you press **Run now** |

## What you see

![The Configuration Audit page: the score, and each finding with its severity and a way to its page](../images/manual/configuration-audit/findings.webp)

| | | |
| --- | --- | --- |
| 1 | **Score** | Out of 100. What counts is that it grows, not that it reaches 100 |
| 2 | **High**, **Medium** | How many findings of each kind are open |
| 3 | **Finding** | What is wrong, why it matters, and what to do |
| 4 | **Object** | Which user, rule or interface is meant |
| 5 | **Open** | Goes to the page of OPNsense where you mend it |

## Work through it

1. Press **Run now**.
2. Begin with *High*. Read the finding, press **Open**, mend it, and come back.
3. Press **Run now** again. The row is gone, and the score has grown.
4. Go on with *Medium*. *Low* is good to have, and can wait.

## Something is wrong on purpose

You may have a reason. Then press **Accept** in its row, and confirm. It moves to the **Accepted** tab and costs no more
points. There press the pencil in its row, and write the reason under **Description**: in a year somebody will ask why,
and there it stands.

![The Accepted tab: two findings, each with its reason](../images/manual/configuration-audit/accepted.webp)

## The findings that most people have

| Finding | What to do |
| --- | --- |
| *A user still has the factory password* | Change it today. Everybody knows it |
| *An administrator logs in without a second factor* | **System: Access: Servers**: add a server with TOTP. **System: Access: Users**: give yourself an **OTP seed**, and scan it with your telephone. Then **System: Settings: Administration**, **Authentication**, **Server**: choose that server alone. With the local database left beside it, a password is still enough |
| *SSH lets root log in* | Make an account of your own, and switch root's login off |
| *An outside interface does not block private or bogon networks* | Tick both on the WAN's page |
| *Traffic carried in hardware is not counted in pf* | [XGS: Settings](xgs-settings.md), **Count hardware traffic in pf** |

## Questions

**Am I safe with 100 points?** You have none of the mistakes that it knows. It cannot know whether each rule is right
for you.

**Does anybody else see the result?** No. It stays on your firewall.

## More

- [os-configaudit](https://github.com/AbdelmonemAwad/os-configaudit): every check, with its points
- [XGS: Updates](xgs-updates.md): an old version is a risk too
