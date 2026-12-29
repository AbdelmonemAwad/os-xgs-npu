---
source: docs/guide/before-you-install.md
source_reviewed: 2026-12-29
---

# Antes de instalar

*Traducción de la página [Before you install](/docs/guide/before-you-install/). Si difieren, vale el texto en
inglés.*

Todo lo que conviene saber antes de poner OPNsense en un Sophos XGS con este proyecto, en una sola página.

## 1. Dos actualizaciones que cada equipo necesita una vez

- **os-xgs-npu 0.1.0-alpha.15 o posterior** (2026-11-07), la primera versión firmada y comprobada antes de
  instalarse. [Cómo comprobar la suya](/news/update-once-signed-releases/) (en inglés).
- **OPNsense 26.7.8 o posterior**, que cierra PHP2Shell (2026-10-21), también en un equipo de pruebas y justo después de
  instalar una imagen lista para usar, que parte de un OPNsense más antiguo.
  [Qué es PHP2Shell](/news/update-opnsense-php2shell/) (en inglés).

Las dos, paso a paso: [actualizar](/docs/guide/updating/) (en inglés).

## 2. La última versión del fabricante que tuvo

El coprocesador conserva el software que dejó en él la última instalación del sistema del fabricante; instalar OPNsense
lo deja como está.

| última versión del fabricante | con este proyecto |
|---|---|
| 21 o 22 | lo mejor: las más estables |
| 23 | compatible |
| 19.5 | se trata como la versión 21 ([#1397](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1397), [#1237](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1237)) |
| 19.0 o 20 | todavía no compatibles ([#1303](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1303)): instale una vez la versión 21 o 22 del fabricante, antes de la imagen |

Más: [qué versión del fabricante tuvo por última vez](/docs/guide/step-by-step/#which-vendor-version-it-ran-last) (en inglés).

## 3. MGMT en una subred propia

Deje MGMT en su dirección predeterminada, 192.168.100.1/24. No le dé nunca una dirección de la subred de LAN ni lo ponga
en un puente con los puertos frontales: la última interfaz configurada dejaría de responder
([medido](/docs/measurements/subnets-check-2026-10-31/)). Varios puertos frontales en una misma red son un solo puente, con
la dirección en el puente. [Por qué, y el resto](/docs/guide/installing/#the-first-boot-assigns-the-front-ports) (en inglés).

## 4. Su equipo, su decisión

Nada de esto lleva garantía de ningún tipo, y nadie más responde de lo que haga a su hardware, su red o sus datos. Si lo
instala, la decisión y sus consecuencias son suyas. Pruebe una versión en un equipo al que pueda acceder antes de
confiarle una red de la que dependa.

## 5. Fuente oficial y licencia

os-xgs-npu y sus plugins los desarrolla y prueba Abdelmonem Awad. Reutilizar el código es bienvenido bajo su licencia
BSD-2-Clause: el aviso de copyright, el texto de la licencia y su descargo de responsabilidad acompañan a toda copia, y a
toda obra hecha a partir de él o de cualquier parte de él. Este proyecto no prueba las compilaciones de otras fuentes, y un
controlador del kernel modificado puede detener un equipo o dañar sus datos: instale solo las versiones firmadas de este
proyecto. [El aviso completo](/es/notice/).

## 6. Lo que aún no está completo

La mayor parte del trabajo está hecha, y lo que falta llega con las actualizaciones. El avance, ponderado por la tabla de
cada familia: [**XGS 3300: <!-- weighed: XGS 3300 -->**](/docs/families/octeon-tx-reference/#where-this-stands) y
[**XGS 136: <!-- weighed: XGS 136 -->**](/docs/families/armada/#where-this-stands). Lo que le falta a cada uno está en
[la página de comparación](/docs/families/parity/) (en inglés), y por qué las cifras bajaron el 2026-10-22 y volvieron a
subir, en [los descubrimientos de ese día](/docs/findings/discoveries-2026-10-22/) (en inglés).

Los demás modelos compatibles todavía no se han probado aquí. Se comprarán equipos de ellos para probarlos; hasta entonces,
el informe de su primer propietario confirma o corrige cada modelo marcado como no probado.
