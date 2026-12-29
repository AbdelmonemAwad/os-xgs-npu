---
source: docs/guide/before-you-install.md
source_reviewed: 2026-12-29
---

# Vor der Installation

*Übersetzung der Seite [Before you install](/docs/guide/before-you-install/). Bei Abweichungen gilt der
englische Text.*

Alles, was man wissen sollte, bevor OPNsense mit diesem Projekt auf eine Sophos XGS kommt, auf einer Seite.

## 1. Zwei Updates, die jedes Gerät einmal braucht

- **os-xgs-npu 0.1.0-alpha.15 oder neuer** (2026-11-07), das erste Release, das signiert ist und vor der
  Installation geprüft wird. [So prüfen Sie Ihres](/news/update-once-signed-releases/) (Englisch).
- **OPNsense 26.7.8 oder neuer**, das PHP2Shell schließt (2026-10-21) - auch auf einem Testgerät und direkt nach
  der Installation eines fertigen Images, das mit einem älteren OPNsense beginnt.
  [Was PHP2Shell ist](/news/update-opnsense-php2shell/) (Englisch).

Beides Schritt für Schritt: [Aktualisieren](/docs/guide/updating/) (Englisch).

## 2. Welche Herstellerversion zuletzt lief

Der Koprozessor behält die Software, die die letzte Installation des Herstellersystems dort abgelegt hat; die
Installation von OPNsense lässt sie, wie sie ist.

| letzte Herstellerversion | mit diesem Projekt |
|---|---|
| 21 oder 22 | am besten: am stabilsten |
| 23 | unterstützt |
| 19.5 | wird wie Version 21 behandelt ([#1397](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1397), [#1237](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1237)) |
| 19.0 oder 20 | noch nicht unterstützt ([#1303](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1303)): vor dem Image einmal Herstellerversion 21 oder 22 installieren |

Mehr: [Welche Herstellerversion zuletzt lief](/docs/guide/step-by-step/#which-vendor-version-it-ran-last) (Englisch).

## 3. MGMT in einem eigenen Subnetz

Lassen Sie MGMT auf seiner Standardadresse 192.168.100.1/24. Geben Sie ihm nie eine Adresse aus dem Subnetz von LAN
und nehmen Sie es nie in eine Bridge mit den vorderen Ports: Die zuletzt eingerichtete Schnittstelle würde nicht mehr
antworten ([gemessen](/docs/measurements/subnets-check-2026-10-31/)). Mehrere vordere Ports in einem Netz sind eine
Bridge, mit der Adresse auf der Bridge.
[Warum, und der Rest](/docs/guide/installing/#the-first-boot-assigns-the-front-ports) (Englisch).

## 4. Ihr Gerät, Ihre Entscheidung

Nichts hier trägt irgendeine Garantie, und niemand sonst haftet für das, was es mit Ihrer Hardware, Ihrem Netz oder
Ihren Daten macht. Wenn Sie es installieren, sind die Entscheidung und ihre Folgen Ihre. Probieren Sie ein Release auf
einem Gerät aus, an das Sie herankommen, bevor Sie ihm ein Netz anvertrauen, auf das Sie angewiesen sind.

## 5. Offizielle Quelle und Lizenz

os-xgs-npu und seine Plugins werden von Abdelmonem Awad entwickelt und getestet. Die Wiederverwendung des Codes ist
unter seiner BSD-2-Clause-Lizenz willkommen: Der Urheberrechtsvermerk, der Lizenztext und sein Haftungsausschluss
bleiben bei jeder Kopie und bei jedem Werk, das daraus oder aus einem Teil davon entsteht. Builds aus anderen Quellen
werden von diesem Projekt nicht getestet, und ein veränderter Kerneltreiber kann ein Gerät lahmlegen oder seine Daten
beschädigen: Installieren Sie nur die signierten Releases dieses Projekts.
[Der vollständige Hinweis](/de/notice/).

## 6. Was noch nicht fertig ist

Der größte Teil der Arbeit ist getan, der Rest kommt mit Updates. Der Fertigstellungsgrad, gewichtet nach der Tabelle
jeder Familie: [**XGS 3300: <!-- weighed: XGS 3300 -->**](/docs/families/octeon-tx-reference/#where-this-stands) und
[**XGS 136: <!-- weighed: XGS 136 -->**](/docs/families/armada/#where-this-stands). Was ihnen jeweils noch fehlt, steht auf
[der Vergleichsseite](/docs/families/parity/) (Englisch), und warum die Werte am 2026-10-22 sanken und zurückkamen, bei
[den Entdeckungen dieses Tages](/docs/findings/discoveries-2026-10-22/) (Englisch).

Die übrigen unterstützten Modelle liefen hier noch nicht. Geräte davon werden zum Testen gekauft; bis dahin bestätigt
oder berichtigt der Bericht des ersten Besitzers jedes als ungetestet markierte Modell.
