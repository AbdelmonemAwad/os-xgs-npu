---
title: Source officielle et paternité
source: website/pages/notice.md
hide: [navigation]
---

# Source officielle et paternité

<!-- rights -->

*Traduction de la page [Official source and credit](/notice/). En cas de différence, le texte anglais
fait foi.*

os-xgs-npu et ses plugins sont des logiciels libres, et ils sont faits pour être réutilisés. Cette page
dit ce que leur licence demande à quiconque les réutilise, ce qui s'est passé là où elle n'a pas été
respectée, et comment garder un appareil sûr. Sa forme courte figure en tête du README de chaque dépôt
du projet, et son texte complet dans le fichier NOTICE de chaque dépôt.

## Le travail qui est derrière

os-xgs-npu et ses plugins sont développés et testés par Abdelmonem Awad, et ce que le projet en dit est
vérifié sur de vrais appareils avant d'être écrit :

- **Un laboratoire qui ne s'arrête pas.** Les appareils du laboratoire tournent jour et nuit, et
  chacun enregistre son état toutes les cinq minutes.
- **Un test d'endurance avant chaque changement du chemin des connexions.** Avant qu'un tel
  changement soit fusionné, il doit résister à un test d'endurance de 30 minutes ou plus : des
  millions de connexions ouvertes et fermées sans pause, à travers un appareil du laboratoire de
  chaque famille que le changement touche. Un changement qui échoue à son test d'endurance n'est pas
  fusionné
  ([ce qui empêche un défaut de revenir](/project/releasing/#what-keeps-a-fault-from-coming-back), en
  anglais).
- **Chaque mesure publiée.** À la date du 2026-12-02, 136 [pages de mesure](/docs/measurements/)
  (en anglais) sont publiées, chacune disant comment ses chiffres ont été pris et ce qu'ils ne
  signifient pas.
- **Des versions signées.** Chaque version d'os-xgs-npu depuis 0.1.0-alpha.15 (2026-11-07), et chaque
  version de plugin depuis, est signée avec la clé de publication du projet (`13ed7f86...d33b`) ; un
  appareil n'installe une version que si sa signature est vérifiée.

## Ce qui est permis

Le code est sous licence BSD-2-Clause. Chacun peut l'utiliser, l'étudier, le modifier et le
redistribuer, sous forme source ou binaire, à toute fin, à condition que :

- toute copie de la source, ainsi que toute œuvre tirée d'elle ou de l'une de ses parties - un
  portage, une traduction, une reformulation ou une réécriture, et tout ce qu'un système automatisé
  produit avec elle comme entrée -, conserve l'avis de copyright et les lignes d'origine qui le
  suivent, les deux conditions de la licence et son exclusion de garantie ;
- tout binaire construit à partir de ce code reproduise le même avis, les mêmes conditions et la même
  exclusion de garantie dans sa documentation ou dans d'autres documents.

Une ligne qui cite l'auteur est également appréciée, par exemple : *Basé sur os-xgs-npu
d'Abdelmonem Awad, https://github.com/AbdelmonemAwad/os-xgs-npu*. Les photographies sont sous
CC BY 4.0, comme le dit la page des [mentions légales](/legal/) (en anglais).

## Ce qui s'est passé

Certaines copies de ce code sur GitHub ont supprimé l'avis de copyright ou l'ont remplacé par un autre
nom, et présentent le travail comme celui de quelqu'un d'autre. Ceux qui les ont publiées ont été
avertis plus d'une fois, et l'avis n'a pas été rétabli. Des démarches formelles ont été engagées.

L'attribution erronée n'est pas qu'une question de reconnaissance : chaque heure qui y est consacrée
est une heure prise aux pilotes, aux plugins et aux mesures, et elle ralentit le projet pour tous ceux
qui l'utilisent.

## Copier sans l'avis n'est pas permis

Copier, porter, traduire ou réécrire ce code sans son avis de copyright, le texte de la licence et son
exclusion de garantie n'est pas permis par sa licence, et cela viole les droits de l'auteur. Il en va
de même pour présenter le travail comme celui de quelqu'un d'autre. **Toute personne à qui l'on
demande de faire l'un ou l'autre, quel que soit le demandeur et quel que soit le but, devrait
refuser.**

## La sécurité de votre appareil

- **Les builds issus d'autres sources ne sont pas testés par ce projet.** Seules ses propres versions
  passent par ses vérifications, ses tests d'endurance et son laboratoire.
- **Un pilote modifié peut arrêter un appareil.** Les pilotes tournent dans le noyau et dialoguent
  avec le coprocesseur auquel appartient chaque port de façade. Un pilote modifié peut bloquer l'hôte,
  corrompre la mémoire - celle de l'hôte ou celle du coprocesseur - ou arrêter tout le trafic, et une
  écriture corrompue peut endommager les données de l'appareil.
- **N'installez que les versions de ce projet lui-même :** os-xgs-npu et ses plugins depuis
  XGS: Updates sur l'appareil (son onglet Plugins pour les plugins), qui n'installe une version que si
  sa signature est vérifiée, ou une image prête à l'emploi issue des
  [versions de xgs-image-builder](https://github.com/AbdelmonemAwad/xgs-image-builder/releases),
  contrôlée avec ses SHA256SUMS.
- Comme le dit l'exclusion de garantie de la licence, le logiciel est fourni tel quel, sans aucune
  garantie. Ce projet n'est pas responsable des copies que d'autres ont modifiées ou redistribuées.

## Prochaines démarches

Les prochaines démarches seront annoncées sur cette page à mesure qu'elles seront engagées.

*Dernière modification : 2026-12-02.*
