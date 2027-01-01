<!-- reviewed: 2027-01-01 -->
# XGS: IPsec

Which of your tunnels the coprocessor encrypts, which the firewall's own processor does, and why. The tunnels
themselves are made where they always are, under **VPN: IPsec**.

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: IPsec** in the menu |
| What it shows | Every association of every tunnel, who encrypts it, and what each of your proposals means for the coprocessor |
| What it changes | Nothing. The engine is switched on the IPsec tab of **XGS: Settings** |
| When to open it | A tunnel is slower than it should be, or before you choose its encryption |
| What the engine takes | ESP in tunnel mode, with AES-GCM or with AES-CBC and SHA, and keys of 128, 192 or 256 bits |

## Is my tunnel encrypted by the coprocessor?

### 1. The engine is on

![The Status tab of XGS: IPsec: the engine on, the associations in it, how many were installed since the boot, and how many it did not take](../images/manual/xgs-ipsec/status.webp)

| | | |
| --- | --- | --- |
| 1 | **IPsec engine** | *On*, and under it *in the coprocessor*. If it says *Off*, the firewall's own processor does all of it |
| 2 | **Associations** | How many the engine holds now. A tunnel has two: one encrypts, one decrypts |
| 3 | **Installed** | How many it was given since the boot. It grows with every renewal of the keys |
| 4 | **Not taken** | Offers the engine left to the firewall. The Associations tab says why |

An amber line under the cards says that the engine was switched on or off, and waits for a reboot.

### 2. The tunnel is in it

![The Associations tab: a row for each direction of each tunnel, and who encrypts it](../images/manual/xgs-ipsec/associations.webp)

| | | |
| --- | --- | --- |
| 1 | **Direction**, **Tunnel** | Two rows for each tunnel, one for each way |
| 2 | **Encrypted by** | *hardware*: the coprocessor does it. *kernel*: the firewall's own processor does |
| 3 | **Why in the kernel** | The reason, where the coprocessor does not do it |
| 4 | **Counted** | What went through, and in grey the packets of it that the coprocessor carried |

## A tunnel stays in the kernel

It works all the same: it is only slower, and costs the firewall's processor. The column names the reason:

| Why in the kernel | What to do |
| --- | --- |
| IPsec in the engine is off | Switch it on: **XGS: Settings**, tab **IPsec**. Then reboot |
| cipher ...: the engine takes AES-GCM-16 and AES-CBC | Choose AES-GCM with a tag of 16 bytes, at both ends |
| HMAC ...: the engine takes SHA-1, SHA-256, SHA-384 and SHA-512 | Choose SHA-256, at both ends |
| mode ...: the engine takes tunnel mode only | Set the child's mode to *Tunnel* |
| its local address is on ..., not on a front port | The tunnel has to end on an address of the front port itself: not of a VLAN on it, not of MGMT, not of a loopback |
| not in the driver list of offers | It was made before the driver had started, or so many came after it that it is no longer among the last sixteen the driver remembers. Disconnect the tunnel, connect it again, and look here at once |

The other reasons are rare, and say in themselves what has to change. After a change, connect the tunnel again under
**VPN: IPsec: Status Overview**, and look here once more.

## Choose the encryption before you build the tunnel

![The Encryption profile tab: each connection with its proposals, and who would encrypt each one](../images/manual/xgs-ipsec/profile.webp)

| | | |
| --- | --- | --- |
| 1 | **ESP proposals** | What you allowed for this tunnel. Beside each stands what the engine makes of it |
| 2 | **Encrypted by** | *depends on the peer*: some of your proposals fit, and the other end chooses. Leave only those that fit |

If you may choose freely: **AES-256 in GCM mode with a tag of 16 bytes**. The Diffie-Hellman group is free, for
it plays no part in this.

## The Counters tab

What the engine did: frames encrypted, frames decrypted, associations taken and declined. Each line says what it
counts, with the driver's own name for it beside that in smaller type, for a search in a log. Those at zero are hidden
until you tick **show the ones at zero**. A counter that *should stay at 0* and does not belongs in a
[report](xgs-problem-reports.md).

## Questions

**Does the other end need an XGS as well?** No. It is ordinary IPsec, and the other end does not notice.

**The tunnel is up, and there are 0 associations here.** The engine is off, or the tunnel ends on an address that
is not on a front port. The Associations tab lists those in the kernel too, with the reason.

**Are the keys safe in there?** They are made by the firewall as always, and handed over inside the appliance. They
do not leave it.

**I switched the engine, and nothing happened.** The driver has to know it before the first tunnel comes up. It
takes effect at the next reboot.

## More

- [XGS: Settings](xgs-settings.md): the engine's own switch, and four more settings for tunnels
- [What was measured](../guide/measured.md)
- [The pages, one by one](../guide/the-pages.md#xgs-ipsec): how this page came to be as it is
