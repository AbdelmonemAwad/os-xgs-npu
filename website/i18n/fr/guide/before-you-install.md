---
source: docs/guide/before-you-install.md
source_reviewed: 2026-12-29
---

# Avant d'installer

*Traduction de la page [Before you install](/docs/guide/before-you-install/). En cas de différence, le texte
anglais fait foi.*

Tout ce qu'il faut savoir avant de mettre OPNsense sur un Sophos XGS avec ce projet, en une seule page.

## 1. Deux mises à jour dont chaque appareil a besoin une fois

- **os-xgs-npu 0.1.0-alpha.15 ou plus récent** (2026-11-07), la première version signée, et vérifiée avant d'être
  installée. [Comment vérifier la vôtre](/news/update-once-signed-releases/) (en anglais).
- **OPNsense 26.7.8 ou plus récent**, qui ferme PHP2Shell (2026-10-21), sur un appareil de test aussi, et juste après
  l'installation d'une image prête à l'emploi, qui part d'un OPNsense plus ancien.
  [Ce qu'est PHP2Shell](/news/update-opnsense-php2shell/) (en anglais).

Les deux, pas à pas : [mettre à jour](/docs/guide/updating/) (en anglais).

## 2. La dernière version du constructeur qu'il a eue

Le coprocesseur garde le logiciel que la dernière installation du système du constructeur y a mis ; l'installation
d'OPNsense le laisse tel quel.

| dernière version du constructeur | avec ce projet |
|---|---|
| 21 ou 22 | le mieux : les plus stables |
| 23 | prise en charge |
| 19.5 | traitée comme la version 21 ([#1397](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1397), [#1237](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1237)) |
| 19.0 ou 20 | pas encore prises en charge ([#1303](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1303)) : installez une fois la version 21 ou 22 du constructeur, avant l'image |

En savoir plus : [quelle version du constructeur il a eue en dernier](/docs/guide/step-by-step/#which-vendor-version-it-ran-last) (en anglais).

## 3. MGMT dans un sous-réseau à lui

Laissez MGMT sur son adresse par défaut, 192.168.100.1/24. Ne lui donnez jamais une adresse du sous-réseau de LAN, et ne
le mettez jamais dans un pont avec les ports en façade : la dernière interface configurée ne répondrait plus
([mesuré](/docs/measurements/subnets-check-2026-10-31/)). Plusieurs ports en façade dans un même réseau forment un seul
pont, l'adresse sur le pont.
[Pourquoi, et le reste](/docs/guide/installing/#the-first-boot-assigns-the-front-ports) (en anglais).

## 4. Votre appareil, votre décision

Rien ici n'est assorti d'une garantie, quelle qu'elle soit, et personne d'autre ne répond de ce que cela fait à votre
matériel, à votre réseau ou à vos données. Si vous l'installez, la décision et ses conséquences sont les vôtres. Essayez
une version sur un appareil que vous pouvez atteindre avant de lui confier un réseau dont vous dépendez.

## 5. Source officielle et licence

os-xgs-npu et ses plugins sont développés et testés par Abdelmonem Awad. La réutilisation du code est la bienvenue sous sa
licence BSD-2-Clause : l'avis de copyright, le texte de la licence et son exclusion de garantie accompagnent toute copie,
ainsi que toute œuvre tirée de lui ou de l'une de ses parties. Les builds issus d'autres sources ne sont pas testés par ce
projet, et un pilote noyau modifié peut arrêter un appareil ou endommager ses données : n'installez que les versions
signées de ce projet. [L'avis complet](/fr/notice/).

## 6. Ce qui n'est pas encore terminé

L'essentiel du travail est fait, et ce qui reste arrive avec les mises à jour. L'avancement, pondéré par la table de chaque
famille : [**XGS 3300 : <!-- weighed: XGS 3300 -->**](/docs/families/octeon-tx-reference/#where-this-stands) et
[**XGS 136 : <!-- weighed: XGS 136 -->**](/docs/families/armada/#where-this-stands). Ce qui manque encore à chacun est sur
[la page de comparaison](/docs/families/parity/) (en anglais), et pourquoi les chiffres ont baissé le 2026-10-22 puis sont
remontés, dans [les découvertes de ce jour-là](/docs/findings/discoveries-2026-10-22/) (en anglais).

Les autres modèles pris en charge n'ont pas encore tourné ici. Des appareils seront achetés pour les tester ; d'ici là, le
rapport du premier propriétaire de chaque modèle marqué non testé le confirme ou le corrige.
