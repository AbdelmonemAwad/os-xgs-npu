---
title: Offizielle Quelle und Urheberschaft
source: website/pages/notice.md
hide: [navigation]
---

# Offizielle Quelle und Urheberschaft

<!-- rights -->

*Übersetzung der Seite [Official source and credit](/notice/). Bei Abweichungen gilt der englische
Text.*

os-xgs-npu und seine Plugins sind freie Software, und sie sind dazu gedacht, wiederverwendet zu
werden. Diese Seite sagt, was ihre Lizenz von jedem verlangt, der sie wiederverwendet, was geschehen
ist, wo sie nicht beachtet wurde, und wie ein Gerät sicher bleibt. Ihre Kurzfassung steht oben in der
README jedes Repositorys des Projekts, ihr vollständiger Text in der Datei NOTICE jedes Repositorys.

## Die Arbeit dahinter

os-xgs-npu und seine Plugins werden von Abdelmonem Awad entwickelt und getestet, und was das Projekt
über sie sagt, wird auf echten Geräten geprüft, bevor es aufgeschrieben wird:

- **Ein Labor, das nicht stillsteht.** Die Geräte des Labors laufen Tag und Nacht, und jedes
  zeichnet alle fünf Minuten seinen Zustand auf.
- **Ein Dauertest vor jeder Änderung am Weg der Verbindungen.** Bevor eine solche Änderung
  übernommen wird, muss sie einen Dauertest von 30 Minuten oder mehr überstehen: Millionen von
  Verbindungen, ohne Pause geöffnet und geschlossen, durch ein Laborgerät jeder Familie, die die
  Änderung betrifft. Eine Änderung, die ihren Dauertest nicht besteht, wird nicht übernommen
  ([was verhindert, dass ein Fehler wiederkehrt](/project/releasing/#what-keeps-a-fault-from-coming-back),
  Englisch).
- **Jede Messung veröffentlicht.** Stand 2026-12-02 sind 136 [Messseiten](/docs/measurements/)
  (Englisch) veröffentlicht, und jede sagt, wie ihre Zahlen entstanden sind und was sie nicht
  bedeuten.
- **Signierte Releases.** Jedes Release von os-xgs-npu seit 0.1.0-alpha.15 (2026-11-07), und jedes
  Plugin-Release seitdem, ist mit dem Release-Schlüssel des Projekts (`13ed7f86...d33b`) signiert;
  ein Gerät installiert ein Release nur, wenn seine Signatur gültig ist.

## Was erlaubt ist

Der Code steht unter der BSD-2-Clause-Lizenz. Jeder darf ihn nutzen, untersuchen, ändern und
weiterverbreiten, als Quelltext oder in binärer Form, für jeden Zweck, solange:

- jede Kopie des Quelltexts, und jedes Werk, das daraus oder aus einem Teil davon entsteht - eine
  Portierung, eine Übersetzung, eine Umformulierung oder eine Neufassung, und alles, was ein
  automatisiertes System mit ihm als Eingabe erzeugt -, den Urheberrechtsvermerk und die
  Herkunftszeilen darunter, die zwei Bedingungen der Lizenz und ihren Haftungsausschluss behält;
- jede daraus gebaute Binärdatei denselben Vermerk, dieselben Bedingungen und denselben
  Haftungsausschluss in ihrer Dokumentation oder in anderen Materialien wiedergibt.

Eine Zeile, die den Urheber nennt, wird ebenfalls gern gesehen, zum Beispiel: *Basiert auf
os-xgs-npu von Abdelmonem Awad, https://github.com/AbdelmonemAwad/os-xgs-npu*. Die Fotos stehen unter
CC BY 4.0, wie die Seite [Rechtliches](/legal/) (Englisch) sagt.

## Was geschehen ist

Einige Kopien dieses Codes auf GitHub haben den Urheberrechtsvermerk entfernt oder durch einen anderen
Namen ersetzt und geben die Arbeit als die eines anderen aus. Wer sie veröffentlicht hat, wurde mehr
als einmal darauf hingewiesen, und der Vermerk wurde nicht wiederhergestellt. Formelle Schritte sind
eingeleitet.

Eine falsche Zuschreibung ist nicht nur eine Frage der Anerkennung: Jede Stunde, die darauf verwendet
wird, ist eine Stunde, die den Treibern, den Plugins und den Messungen genommen wird, und sie
verlangsamt das Projekt für alle, die es nutzen.

## Kopieren ohne den Vermerk ist nicht gestattet

Diesen Code ohne seinen Urheberrechtsvermerk, Lizenztext und Haftungsausschluss zu kopieren, zu
portieren, zu übersetzen oder neu zu schreiben, gestattet seine Lizenz nicht, und es verletzt das
Urheberrecht des Autors. Dasselbe gilt dafür, die Arbeit als die eines anderen auszugeben. **Wer
gebeten wird, eines von beidem zu tun, sollte ablehnen - gleich, wer darum bittet und zu welchem
Zweck.**

## Die Sicherheit Ihres Geräts

- **Builds aus anderen Quellen werden von diesem Projekt nicht getestet.** Nur seine eigenen Releases
  durchlaufen seine Prüfungen, seine Dauertests und sein Labor.
- **Ein veränderter Treiber kann ein Gerät lahmlegen.** Die Treiber laufen im Kernel und sprechen mit
  dem Koprozessor, dem jeder Front-Port gehört. Ein veränderter Treiber kann den Host hängen lassen,
  Speicher beschädigen - den des Hosts oder den des Koprozessors - oder allen Verkehr anhalten, und ein
  fehlerhafter Schreibvorgang kann die Daten auf dem Gerät beschädigen.
- **Installieren Sie nur die eigenen Releases dieses Projekts:** os-xgs-npu und seine Plugins über
  XGS: Updates auf dem Gerät (die Plugins über den Reiter Plugins dieser Seite), wo ein Release nur
  installiert wird, wenn seine Signatur gültig ist, oder ein fertiges Image aus
  [den Releases von xgs-image-builder](https://github.com/AbdelmonemAwad/xgs-image-builder/releases),
  geprüft anhand seiner SHA256SUMS.
- Wie der Haftungsausschluss der Lizenz sagt, wird die Software so bereitgestellt, wie sie ist, ohne
  jede Gewährleistung. Dieses Projekt ist nicht verantwortlich für Kopien, die andere verändert oder
  weiterverbreitet haben.

## Weitere Schritte

Weitere Schritte werden auf dieser Seite bekanntgegeben, sobald sie unternommen werden.

*Zuletzt geändert: 2026-12-02.*
