---
title: Fuente oficial y autoría
source: website/pages/notice.md
hide: [navigation]
---

# Fuente oficial y autoría

<!-- rights -->

*Traducción de la página [Official source and credit](/notice/). Si difieren, vale el texto en
inglés.*

os-xgs-npu y sus plugins son software libre, y están pensados para reutilizarse. Esta página dice qué
pide su licencia a quien los reutilice, qué ha ocurrido donde no se respetó y cómo mantener seguro un
equipo. Su versión corta está al principio del README de cada repositorio del proyecto, y su texto
completo, en el archivo NOTICE de cada repositorio.

## El trabajo que hay detrás

os-xgs-npu y sus plugins los desarrolla y prueba Abdelmonem Awad, y lo que el proyecto dice de ellos se
comprueba en equipos reales antes de ponerlo por escrito:

- **Un laboratorio que no se detiene.** Los equipos del laboratorio funcionan día y noche, y cada uno
  registra su estado cada cinco minutos.
- **Una prueba de resistencia antes de cada cambio en el camino de las conexiones.** Antes de
  integrar un cambio así, debe superar una prueba de resistencia de 30 minutos o más: millones de
  conexiones abiertas y cerradas sin pausa, a través de un equipo del laboratorio de cada familia a la
  que afecte el cambio. Un cambio que no supera su prueba de resistencia no se integra
  ([qué impide que un fallo vuelva](/project/releasing/#what-keeps-a-fault-from-coming-back), en
  inglés).
- **Cada medición, publicada.** A fecha de 2026-12-02 hay 136
  [páginas de medición](/docs/measurements/) (en inglés) publicadas, y cada una dice cómo se tomaron
  sus cifras y qué no significan.
- **Versiones firmadas.** Cada versión de os-xgs-npu desde 0.1.0-alpha.15 (2026-11-07), y cada
  versión de plugin desde entonces, está firmada con la clave de versiones del proyecto
  (`13ed7f86...d33b`); un equipo instala una versión solo si su firma se verifica.

## Lo que está permitido

El código está bajo la licencia BSD-2-Clause. Cualquiera puede usarlo, estudiarlo, modificarlo y
redistribuirlo, en código fuente o en forma binaria, para cualquier fin, siempre que:

- toda copia del código fuente, y toda obra hecha a partir de él o de cualquier parte de él - un
  port, una traducción, una reformulación o una reescritura, y todo lo que un sistema automatizado
  produzca con él como entrada -, conserve el aviso de copyright y las líneas de origen bajo él, las
  dos condiciones de la licencia y su descargo de responsabilidad;
- todo binario compilado a partir de él reproduzca el mismo aviso, las mismas condiciones y el mismo
  descargo de responsabilidad en su documentación o en otros materiales.

Se agradece además una línea que reconozca la autoría, por ejemplo: *Basado en os-xgs-npu de
Abdelmonem Awad, https://github.com/AbdelmonemAwad/os-xgs-npu*. Las fotografías están bajo CC BY 4.0,
como dice la página de [aviso legal](/legal/) (en inglés).

## Lo que ha ocurrido

Algunas copias de este código en GitHub han eliminado el aviso de copyright o lo han sustituido por
otro nombre, y presentan el trabajo como si fuera de otra persona. Quienes las publicaron fueron
avisados más de una vez, y el aviso no se restableció. Se han iniciado pasos formales.

La atribución errónea no es solo una cuestión de reconocimiento: cada hora dedicada a ella es una hora
que se quita a los controladores, a los plugins y a las mediciones, y frena el proyecto para todos los
que lo usan.

## Copiar sin el aviso no está permitido

Copiar, portar, traducir o reescribir este código sin su aviso de copyright, el texto de la licencia y
su descargo de responsabilidad no está permitido por su licencia, e infringe el copyright del autor.
Lo mismo ocurre con presentar el trabajo como si fuera de otra persona. **Quien reciba el encargo de
hacer cualquiera de las dos cosas, lo pida quien lo pida y sea cual sea el fin, debería negarse.**

## La seguridad de su equipo

- **Este proyecto no prueba las compilaciones de otras fuentes.** Solo sus propias versiones pasan
  por sus comprobaciones, sus pruebas de resistencia y su laboratorio.
- **Un controlador modificado puede detener un equipo.** Los controladores se ejecutan en el kernel y
  se comunican con el coprocesador al que pertenecen todos los puertos frontales. Un controlador
  modificado puede colgar el host, corromper la memoria - la del host o la del coprocesador - o
  detener todo el tráfico, y una escritura corrupta puede dañar los datos del equipo.
- **Instale solo las versiones propias de este proyecto:** os-xgs-npu y sus plugins desde
  XGS: Updates en el equipo (su pestaña Plugins para los plugins), que instala una versión solo si su
  firma se verifica, o una imagen lista para usar de
  [las versiones de xgs-image-builder](https://github.com/AbdelmonemAwad/xgs-image-builder/releases),
  comprobada con su SHA256SUMS.
- Como dice el descargo de responsabilidad de la licencia, el software se proporciona tal cual, sin
  garantía de ningún tipo. Este proyecto no es responsable de las copias que otros hayan modificado o
  redistribuido.

## Próximos pasos

Los próximos pasos se anunciarán en esta página a medida que se den.

*Última modificación: 2026-12-02.*
