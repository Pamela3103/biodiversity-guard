# Metodología del Umbral de Alerta de Deforestación

Proyecto **Biodiversity Guard**

Este documento explica y justifica cómo se define, calcula y mantiene el
**umbral de alerta** de deforestación que usa el proyecto. Está pensado tanto
para la documentación interna como para sustentar la metodología en la defensa.

La implementación de referencia es `src/calcular_umbrales.py`: su docstring y su
código mandan sobre cualquier descripción de este documento. Las cifras que
aparecen aquí provienen de ese módulo y de `dashboard/datos_dashboard.csv`.

---

## 1. Resumen

El umbral de alerta es un nivel de referencia de pérdida forestal mensual:
cuando la pérdida prevista (o la observada) de un Área Natural Protegida (ANP)
lo supera, el mes se marca para revisión. **Se calcula como el percentil 75
(p75) de la pérdida forestal mensual histórica de esa misma ANP, por separado
para temporada seca y lluviosa.** No es una salida de los modelos de ML, sino
un nivel derivado del propio comportamiento histórico de cada área.

---

## 2. Definición formal

Para cada combinación de **ANP** y **temporada**, el umbral es:

```
UMBRAL_ALERTA_HA(anp, temporada) = percentil_75( { AREA_DEFO_TOTAL de los meses
                                                    históricos de esa anp y esa
                                                    temporada } )
```

Donde:

- **Fuente de datos:** la columna `AREA_DEFO_TOTAL` del maestro histórico, es
  decir, la pérdida forestal mensual observada (en hectáreas) de cada ANP. El
  histórico usado es **anterior al período evaluado**: el umbral de 2023 se
  construye con el histórico 2019–2022 (parámetro `corte` = `2023-01-01`, que
  filtra `FECHA < corte`). Así el umbral del período evaluado se basa siempre en
  el pasado, nunca en los datos que se están evaluando.

- **Definición de temporada:** se clasifican los meses según su número:
  - **Seca:** meses de **mayo a octubre** (en el código, `MESES_SECA =
    range(5, 11)`).
  - **Lluviosa:** el resto de los meses (noviembre a abril).

  El cálculo se hace por separado para cada temporada porque la pérdida forestal
  tiene un comportamiento estacional: mezclar ambas temporadas en un único
  umbral escondería ese patrón.

- **Percentil 75 (p75):** el valor por debajo del cual quedan tres de cada
  cuatro meses históricos. En el código es `PERCENTIL_UMBRAL = 0.75`, aplicado
  con `s.quantile(0.75)` de pandas (interpolación lineal por defecto).

El resultado de `calcular_umbrales()` es una tabla con `ANP_CODI`, `TEMPORADA`,
`UMBRAL_ALERTA_HA`, `N_HIST`, `CONFIABLE` y `ORIGEN_UMBRAL`.

---

## 3. Por qué el percentil 75

La elección del p75 busca un equilibrio entre **no disparar demasiadas falsas
alarmas** y **no dejar pasar pérdidas relevantes**. La idea es simple: la
mayoría de los meses de una ANP son "normales" y no deben generar alerta; el
umbral debe situarse en el rango alto de lo que esa ANP suele perder, de modo
que solo el cuarto superior de los meses (los más altos) quede señalado para
revisión.

A continuación se compara el p75 con las alternativas razonables:

| Criterio | A favor | En contra |
|---|---|---|
| **Media** | Intuitiva, fácil de explicar. | Se distorsiona con meses extremos: un único mes de tala intensa la dispara y vuelve el umbral insensible el resto del año. |
| **Mediana / p50** | Centro robusto de la distribución. | Marcaría como alerta la mitad de los meses "normales": demasiadas falsas alarmas, la alerta deja de ser accionable. |
| **Máximo histórico** | Casi nunca genera falsas alarmas. | Solo se supera con un récord absoluto: avisa tarde o nunca, inútil para prevenir. |
| **Percentil alto (p90, p95)** | Menos falsas alarmas que el p75. | Deja pasar pérdidas relevantes: sube tanto el listón que meses claramente anómalos quedan por debajo. |
| **Percentil 75 (p75)** | Deja pasar los tres de cada cuatro meses típicos y señala el cuarto superior, que es el rango donde conviene mandar a revisar. Equilibra falsas alarmas y detección. | Es un criterio **puramente estadístico** del histórico de cada ANP (ver abajo). |

### Contra honesta del p75

El p75 es un umbral **estadístico**, derivado solo del historial de cada ANP.
Esto implica dos limitaciones que conviene declarar de forma explícita:

- **No incorpora causas ni criterios externos.** No distingue una pérdida por
  deforestación ilegal de una por fenómenos naturales, ni usa umbrales legales o
  ecológicos (por ejemplo, límites definidos por SERNANP o por el valor de
  conservación del área). Es un nivel "relativo a lo que esa ANP suele perder",
  no un nivel "ecológicamente o legalmente aceptable".

- **Depende de la calidad y cantidad del histórico.** Una ANP con histórico
  corto, con errores o con un patrón atípico tendrá un umbral menos confiable.
  Esto se gestiona explícitamente (ver secciones 6 y 7), pero es una dependencia
  real del método.

---

## 4. Reproducibilidad y trazabilidad

El cálculo del umbral es **reproducible y verificable**. Calcular el p75 del
histórico 2019–2022 reproduce exactamente los umbrales validados que figuran en
`dashboard/datos_dashboard.csv`:

- **40 de 40** combinaciones ANP × temporada coinciden (20 ANP × 2 temporadas).
- El **error máximo** es del orden de `1e-15 ha`, es decir, cero en la práctica
  (atribuible solo a la aritmética de punto flotante).

Esta comprobación está automatizada en la función `verificar()` del módulo y se
ejecuta con:

```
.venv/bin/python src/calcular_umbrales.py --verificar
```

El comando compara, para cada ANP y temporada, el umbral recalculado contra el
valor validado del dashboard, e informa el número de coincidencias y el error
máximo. Que la verificación pase significa que cualquier persona puede
reconstruir los umbrales publicados a partir del maestro histórico, sin
depender de un cálculo "a mano" ni de valores cargados manualmente.

---

## 5. Actualización con datos nuevos

El dashboard **recalcula el umbral desde el histórico** cada vez que se cargan
datos nuevos, en lugar de arrastrar un valor fijo. Hay dos modos de recálculo:

- **Todo el histórico** (opción por defecto, `ventana_meses = None`): usa todos
  los meses disponibles de cada ANP y temporada. Con esta opción, el recálculo
  **reproduce exactamente los valores validados**: se ha comprobado que el
  `EXCESO_HA` resultante es idéntico y que el `TIPO_ALERTA` coincide en 240 de
  240 filas con el original. Es la opción recomendada cuando se quiere
  consistencia con la metodología validada.

- **Ventana móvil** (`ventana_meses = 36` o `24`): usa solo los últimos 36 o 24
  meses de histórico, de modo que el umbral **se adapta a lo reciente**. Es útil
  cuando el comportamiento de un área ha cambiado (por ejemplo, un nuevo frente
  de deforestación) y se prefiere que el umbral refleje la dinámica actual en
  lugar de todo el historial.

**Qué conviene:** para preservar y defender los valores validados, usar *todo el
histórico*. Para análisis de sensibilidad o para detectar cambios recientes de
régimen, usar la *ventana móvil*, asumiendo que con menos meses el umbral es más
inestable (ver sección 6). La ventana móvil es una herramienta de exploración,
no el modo por defecto.

En ambos casos el umbral del período evaluado se calcula sobre histórico
anterior al período (parámetro `corte`), de modo que la evaluación nunca usa
información del propio mes que se está juzgando.

---

## 6. Comportamiento con poco histórico

Cada umbral viaja acompañado de dos campos que indican cuánta evidencia lo
sustenta:

- **`N_HIST`**: número de meses históricos usados para calcular ese umbral. En
  los datos validados (2019–2022), `N_HIST = 24` por combinación ANP × temporada
  (6 meses por temporada × 4 años).

- **`CONFIABLE`**: es `True` cuando `N_HIST >= MINIMO_MESES`, con
  `MINIMO_MESES = 12`. Por debajo de 12 meses, el umbral **se calcula igual**
  pero se marca `CONFIABLE = False` (poco confiable). No se descarta ni se
  oculta: se usa y se avisa.

Casos límite:

- **Sin ningún mes de histórico:** no se asigna umbral, queda `NaN`. Sin datos
  no se fabrica un valor.

- **Histórico corto:** se verificó el comportamiento con una ventana de 8 meses
  de una sola temporada. En ese escenario `N_HIST` cae a valores como **1, 2 o
  6** y **todas** las combinaciones quedan marcadas como poco confiables. La
  razón es estadística: con pocas observaciones, el p75 es inestable, un solo
  mes puede mover mucho el percentil. Por eso el sistema no oculta el umbral ni
  inventa un valor: lo calcula, lo marca como poco confiable y **avisa al
  usuario en el dashboard**, dejando la decisión informada en manos de quien
  interpreta.

El principio de diseño es: **transparencia sobre la incertidumbre**. Es
preferible mostrar un umbral poco confiable y señalarlo como tal, que
esconderlo (se perdería información) o fabricar uno (se daría una falsa
sensación de solidez).

---

## 7. Limitaciones y trabajo futuro

- **Umbral puramente estadístico, sin criterio ecológico ni legal.** El p75
  refleja lo que cada ANP suele perder, no lo que es ecológicamente o legalmente
  aceptable. Incorporar umbrales de SERNANP o criterios de valor de conservación
  permitiría complementar el criterio estadístico con uno normativo.

- **Sensibilidad en ANP con histórico corto.** Las áreas con pocos meses de
  datos producen umbrales inestables (ya marcados como poco confiables). A
  medida que se acumule más histórico, estos umbrales ganarán estabilidad;
  mientras tanto deben interpretarse con cautela.

- **Estacionalidad gruesa (dos temporadas).** La partición seca/lluviosa es una
  aproximación de dos bloques. Una estacionalidad más fina (por mes, o con un
  modelo estacional explícito) podría captar mejor los patrones intra-temporada.

- **Criterio único de percentil.** El p75 es un valor fijo acordado por el
  equipo. Un trabajo futuro podría evaluar umbrales adaptativos por ANP (según
  su variabilidad) o combinar el p75 con la señal de los modelos de riesgo para
  afinar el equilibrio entre falsas alarmas y detección.
