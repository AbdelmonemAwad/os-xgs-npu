<!-- reviewed: 2027-01-01 -->
# XGS: Fallback Crypto

A VPN tunnel is encrypted by the coprocessor. If it does not take one, the appliance's processor has to do it. This
page chooses which of two programs it uses for that.

This page belongs to the plugin **os-fallbackcrypto**. Install it from the **Plugins** tab of
[XGS: Updates](xgs-updates.md).

> **Most owners need nothing here.** Look at [XGS: IPsec](xgs-ipsec.md) first. If your tunnels are in hardware there,
> this page changes nothing for you.

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: Fallback Crypto** in the menu |
| What it does | Chooses between *aesni*, which OPNsense comes with, and *ossl*, which can be faster |
| What it changes | The tunnels that the processor itself encrypts. *ossl only* makes encrypted disks slower as well |
| When to open it | A tunnel is not in hardware, and it is slow |
| What it costs | One choice of the three needs a restart |

## Choose

![The Fallback Crypto page: the processor, the program in use, and the choice](../images/manual/fallback-crypto/page.webp)

| | | |
| --- | --- | --- |
| 1 | **Processor** | What your processor can do. *ossl: AES-GCM with AVX* means that ossl works here |
| 2 | **Crypto providers** | What is in use now |
| 3 | **IPsec SAs** | How many tunnels there are. Two for each: one there, one back |
| 4 | **Next boot** | What will be in use after a restart |

1. Choose **ossl beside aesni** and press **Apply**. New tunnels are shared between both. No restart.
2. A tunnel that is open keeps the program it had: disconnect it and connect it again, then measure. If it is better,
   choose **ossl only**, press **Apply** and restart the appliance.
3. If it is not, go back to **aesni only**, press **Apply** and restart: *ossl* stays in use until then.

## Is it worth it?

In a virtual machine, with large packets, *ossl* carried about a fifth more than *aesni*: 4.6 to 4.7 Gbit/s against 3.8
to 4.0. **On an XGS it has not been measured yet.** So measure on yours before you keep it.

## When something is wrong

| You see | What to do |
| --- | --- |
| *ossl has no AES-GCM on this processor* | It would be slower here. Stay with *aesni only* |
| *Reboot needed* | Your choice is saved, and works after the restart |
| The disks are encrypted, and slower after *ossl only* | ossl does not do that kind of encryption. Take *ossl beside aesni* |

## More

- [XGS: IPsec](xgs-ipsec.md): which tunnels are in hardware, and why one is not
- [os-fallbackcrypto](https://github.com/AbdelmonemAwad/os-fallbackcrypto): all measurements
