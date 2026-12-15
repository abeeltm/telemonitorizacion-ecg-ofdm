# CONTEXT_FOR_AI.md — traspaso del proyecto a otra persona / otra IA

Este documento está escrito para que una IA (o una persona) que recibe el repositorio pueda **continuar sin preguntar lo básico**. Léelo entero antes de tocar nada. La visión general para humanos está en `README.md`; la teoría completa, en `docs/Guia_Proyecto_ECG_OFDM.pdf`.

Fecha del traspaso: 7 de diciembre de 2026.

> **Actualización (15 de diciembre de 2026): el proyecto está terminado.** Ya están hechas la corrida final (3 semillas, `results/final/`), las mejoras (mitigación en el receptor y UEP, `mejoras.py`), la memoria (`Memoria.ipynb`) y la presentación (`docs/presentacion/`). Las secciones 3 y 4 de este documento describen el estado al 7 de diciembre y la pasada rápida; las cifras definitivas están en el README (secciones «Resultados en un vistazo» y 8) y en la memoria.

## 1. Qué hay que entregar y para quién

Proyecto en pareja de la asignatura **Inteligencia Artificial aplicada a Comunicaciones y Señales Biomédicas** (ingeniería de telecomunicación, España). Hay que **presentarlo y defenderlo**: los dos alumnos deben poder explicar todo, incluida la parte del otro. Idioma de trabajo: **español**.

Propuesta enviada al profesor (texto original de los alumnos, resumido sin cambiar su contenido): sistema de telemonitorización de ECG de extremo a extremo. *Parte biomédica:* preprocesado (filtrado de línea base e interferencia de red, detección de QRS) y clasificación de arritmias con una CNN 1D sobre MIT-BIH Arrhythmia (PhysioNet). *Parte de comunicaciones:* simulación de la transmisión por un enlace OFDM con canal AWGN y Rayleigh, con y sin codificación de canal. *Objetivo:* analizar cómo varía la precisión del clasificador con la SNR y la BER del enlace, para determinar a partir de qué calidad de canal el diagnóstico deja de ser fiable.

Petición original del alumno: desarrollar toda la información, datos y estudios ciñéndose a la asignatura; explicar todos los términos; **no inventar ningún dato**; indicar cómo hacer las cosas con programas, enlaces y pasos; lo más práctico y visual posible; y que los alumnos tengan suficiente información para **demostrar que lo controlan**.

## 2. Reglas de trabajo (importantes)

1. **No inventes datos.** Todo número que escribas debe salir de (a) una fuente citada, (b) una ejecución reproducible del código de este repositorio, o (c) una cuenta que puedas hacer a partir de lo anterior.
2. **Etiquetas usadas en toda la documentación** (mantenlas): `[VERIFICADO]` dato de una fuente consultada; `[SIMULADO]` resultado reproducible con este código; `[DISEÑO]` decisión de los autores, razonable pero no obligatoria; `[PENDIENTE]` lo que aún no existe.
3. **Nunca presentes como resultado lo que viene de señal sintética.** `smoke_test.py` y `run_experiment.py --synthetic` solo comprueban que el código corre. (En esa prueba el clasificador saca macro-F1 = 1.0 porque las plantillas sintéticas son triviales: no significa nada.)
4. Los resultados actuales son una **pasada rápida orientativa** (1 semilla). No los presentes como finales ni afirmes diferencias pequeñas como si fueran significativas.
5. Honestidad en la defensa: mejor declarar un supuesto (CSI perfecta, RR sin errores…) que esconderlo. La guía tiene la lista en las secciones 6.7 y 8.4.
6. Convenciones de formato del autor del repositorio: el material de estudio se entrega **en PDF y en Word**; en el PDF (ReportLab) las fórmulas van **solo en ASCII** (los símbolos Unicode salen como cuadros negros); verificar que cada diagrama es correcto antes de darlo por bueno; instrucciones directas y paso a paso.

## 3. Estado exacto

**Hecho y comprobado**
- `linksim.py`: BER simulada sin codificar = teoría (BPSK AWGN y Rayleigh; QPSK Gray da la misma BER para el mismo Eb/N0). Valores en `README.md` §8 y en `validate_link_results.npy`. Además el Viterbi decodifica sin errores si no hay ruido.
- `ecgproc.py`: lee los 44 registros usados (MLII en todos), recuentos DS1 = [45854, 944, 3788, 414] y DS2 = [44245, 1837, 3220, 388] (N,S,V,F), prácticamente iguales a la tabla de referencia publicada.
- Pasada rápida con datos reales, con y sin RR (`results/pasada_rapida/`). Ver §4.

**Pendiente (por orden de prioridad)**
1. **Corrida final** con datos reales: 3 semillas, rejilla fina y rango ancho (comandos en `README.md` §6). Motivos: la pasada rápida usa una rejilla de 4 dB (el umbral solo se conoce con esa resolución), 1 semilla y `--n_cap 3000`. Rayleigh sin codificar no alcanza la referencia en 20 dB, así que hay que llegar a 40 dB. Tiempo: en el entorno de desarrollo (2 hilos de CPU) la pasada rápida tardó ~10 min por ejecución; con 19 puntos de Eb/N0 cuenta con bastante más por semilla (no está medido).
2. `run_final.ps1` / `run_final.sh` ya lanzan las 3 semillas en `results/final/s0..s2` y ejecutan `python aggregate_results.py results/final/s0 results/final/s1 results/final/s2 --out results/final` y revisar `resumen.md` y las figuras. **Aviso:** el script solo se ha probado con las dos corridas rápidas para comprobar que corre (no tiene sentido científico mezclarlas); con las 3 semillas reales habrá que revisarlo.
3. **Actualizar la guía** con las cifras finales: en `guide_src/content.py` la sección 10.1 lee `results/pasada_rapida/con_rr/resultados.json` (cambia la ruta `_p` a un `resultados.json` final o añade una tabla con la agregación), y hay frases con cifras de la pasada rápida en 0 (caja de estado), 5.7, 7.4, 10.1 y 13. Después `python build_guide.py`.
4. **Memoria y presentación.** El guion de 14 diapositivas está en la guía, sección 11. La guía tiene 26 preguntas de defensa con respuesta (sección 12).
5. Extensiones opcionales (guía, sección 13): entrenar la CNN con latidos que han pasado por el enlace; protección desigual de los bits más significativos; estimación de canal con pilotos en vez de CSI perfecta; mitigación en el receptor (mediana/recorte antes del z-score); test de permutación y curva de aprendizaje (Tema 4). **Ninguna está ejecutada.**
6. Ideas para mejorar la referencia sin tocar el enlace (ninguna probada): validación más estable (varios pacientes o validación cruzada por paciente), más épocas, ajuste de pesos de clase.

## 4. Resultados de la pasada rápida (reales, orientativos)

Comando: `run_experiment.py --rr --n_cap 3000 --epochs 15 --ebn0 0 4 8 12 16 20 --also_svm` (y lo mismo sin `--rr`), semilla 0, DS2 con N limitado a 3000.

| Referencia sin canal (DS2) | Sin RR | Con RR |
|---|---|---|
| CNN macro-F1 | 0.462 | 0.619 |
| PCA+SVM macro-F1 | 0.507 | 0.627 |
| CNN sensibilidad N/S/V/F | 0.80 / 0.08 / 0.88 / 0.15 | 0.72 / 0.53 / 0.93 / 0.35 |

- Sin RR, la clase S falla porque un latido S tiene la misma forma que uno normal y solo se distingue por llegar antes de tiempo (información de RR). El registro 232 aporta 1382 de los 1837 S de DS2: sensibilidad de S en ese registro 0.00 sin RR y 0.48 con RR.
- **No afirmes que la CNN supera al SVM**: con RR están empatados y sin RR el SVM es mejor.
- Enlace (con RR; macro-F1 de la CNN): constante en 0.619 mientras BER ≲ 1e-5; cae hacia 0.24 con BER ~ 1e-2. Umbrales (tol 0.02, rejilla de 4 dB): AWGN sin código 12 dB (a 8 dB cae 0.022, justo sobre la tolerancia), AWGN con código 4 dB, Rayleigh sin código no se alcanza (máx. 20 dB; BER 2.5e-3), Rayleigh con código 8 dB.
- Hipótesis de la guía (7.4): H1 apoyada, H2 consistente, H3 (caída en acantilado) ni confirmada ni refutada (faltan puntos en la transición), H4 sin probar, H5 indeterminada.

## 5. Decisiones de diseño y su motivo

| Decisión | Valor | Motivo / comentario |
|---|---|---|
| Evaluación | Inter-paciente DS1/DS2 (de Chazal 2004); validación **por paciente** (`GroupShuffleSplit`) | Evita fuga de datos (el mismo paciente en entrenamiento y test). |
| Métrica principal | macro-F1 (y sensibilidad por clase, exactitud balanceada, matriz de confusión) | DS2 tiene 89 % de latidos N: la exactitud engaña. |
| Clases | N, S, V, F; Q descartada; sin registros 102, 104, 107, 217 | Q casi no tiene latidos; los registros con marcapasos se excluyen por convención. |
| Ventana | 90 muestras antes y 110 después del R (200 muestras = 0.556 s a 360 Hz) | Incluye P, QRS y parte de T. |
| Filtros | Paso alto Butterworth orden 2 a 0.5 Hz; notch (`iirnotch`, Q=30) a 60 Hz (30 Hz en los registros digitalizados al doble de velocidad); fase cero (`sosfiltfilt`) | Los registros MIT-BIH son de EE. UU. (60 Hz); en España sería 50 Hz. |
| Cuantización | 11 bits en ±5 mV, binario natural, MSB primero | Resolución nativa del MIT-BIH. |
| Normalización | z-score por latido **en el receptor** | El dispositivo transmite los mV sin cálculo; consecuencia: un MSB erróneo domina la desviación típica y aplasta el latido. |
| Paquete | 1 latido = 2200 bits | Con código: 2·(2200+6) = 4412 bits. |
| Código | Convolucional K=7, R=1/2, (171,133) octal, Viterbi suave, entrelazador aleatorio fijo solo con código | Estándar tipo Wi-Fi 802.11. |
| OFDM | 64 subportadoras con datos, CP 16, ecualización de un coeficiente (MRC), CSI perfecta | Simplificación declarada. |
| Canal Rayleigh | 4 caminos, perfil exponencial, canal nuevo por símbolo OFDM | Peor caso de desvanecimiento rápido. |
| Eb/N0 | Sobre bits de información; sin cobrar el CP (costaría 0.97 dB) | Convención habitual; permite comparar con y sin código. |
| CNN | 111 876 parámetros; pérdida ponderada; Adam 1e-3; 15–25 épocas; mejor macro-F1 de validación | Red pequeña a propósito (pocos latidos de clases raras). |
| RR (`--rr`) | 5 rasgos; **no viajan por el enlace**; el RR siguiente exige esperar al latido siguiente (análisis offline) | Sin RR la referencia es floja en S. Supuesto a declarar. |
| Umbral de fiabilidad | Menor Eb/N0 desde el que macro-F1 ≥ referencia − 0.02 hasta el final | **No hay umbral normativo**: es nuestro criterio; la guía recomienda mostrar la sensibilidad a la tolerancia (0.01/0.02/0.05) y añadir un criterio por clase (V). |

## 6. Trampas conocidas (no las repitas)

- **`--n_cap` y PPV/exactitud:** reducir los N de test cambia PPV y exactitud global, no la sensibilidad por clase. El script lo avisa.
- **Caché `.npz` obsoleta:** se reutiliza aunque cambie `--data_dir` o el preprocesado. Bórrala (`beats_cache*`) si cambias `ecgproc.py`. El modo `--rr` usa archivos distintos (`beats_cache_rr_*`).
- **Validación ruidosa:** `--val_size 0.25` son unos pocos pacientes (decenas de latidos S y F); el macro-F1 de validación oscila entre épocas. La clase F de entrenamiento viene casi toda del registro 208 y la de test del 213.
- **Umbral dependiente de rejilla y tolerancia:** con rejilla de 4 dB el resultado puede cambiar al afinar; no lo cites como valor exacto.
- **Interpretación de "0 errores":** significa que no se observó ningún bit erróneo en los bits simulados (BER por debajo de ~1e-6 en la validación), no BER exactamente cero.
- **Explicación de la mejora de la codificación en Rayleigh** (diversidad en frecuencia + entrelazado): es la explicación de la teoría; no se ha aislado en la simulación.
- **Estimaciones de tiempo** de la guía (9.7): hechas con 2 hilos de CPU en el entorno de desarrollo; el PC de cada uno dará otras.
- **Python 3.14 en Windows:** puede que `torch` no tenga rueda; usar 3.12/3.13 o Colab.
- **PowerShell:** `pip` puede no estar en el PATH; usar `python -m pip`. Para activar el entorno virtual puede hacer falta `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
- **PhysioNet** estaba bloqueado desde el entorno donde se desarrolló el código (error 403): los datos reales los aportó el alumno desde su PC. Si tu entorno tampoco puede descargarlos, pide los registros al alumno (basta con `.dat`, `.hea` y `.atr` de los 44 registros de DS1 y DS2).

## 7. Mapa del código (para modificarlo con seguridad)

- `ecgproc.py` → `load_record(path, record, use_detector=False, causal=False, return_rr=False)` elige el canal **por nombre** (MLII; el registro 114 tiene los canales intercambiados), preprocesa, toma las posiciones de las anotaciones (o del detector con `use_detector=True`), mapea símbolos a AAMI y recorta ventanas; descarta latidos cuya ventana se sale del registro. `build_dataset(...)` concatena registros y guarda la caché. Para cambiar la ventana: `PRE`, `POST`.
- `cnn.py` → `ECGCNN(n_in=200, n_classes=4, p=0.3, n_rr=0)`. Con `n_rr>0` las características RR pasan por `Linear(n_rr,16)+ReLU` y se concatenan tras el Flatten; la estandarización de RR usa estadísticos **solo de entrenamiento** (buffers `rr_mu`, `rr_sd`). `train(...)` devuelve el modelo con mejor macro-F1 de validación.
- `linksim.py` → `OFDMLink(nfft=64, ncp=16, mod="bpsk", coded=False, channel="awgn", ntaps=4, decay=1.5, seed=0).transmit(bits, ebn0_db, rng)` recibe una matriz (paquetes × bits) y devuelve los bits decodificados. Con código solo se usa entrelazado y Viterbi; el receptor usa `z = Y * conj(H)` como valor suave.
- `run_experiment.py` → `quant()` (cuantiza ida y vuelta), `through_link()` (transmite en trozos de 250 latidos), `main()` (datos → entrenamiento → referencia → barrido). Imprime sensibilidad por registro de DS2 y el umbral de fiabilidad; guarda `resultados.json` con `reference`, `reference_svm`, `rows` (una fila por canal/codificación/Eb/N0 con BER, SNR de la señal ECG, métricas, matriz de confusión y macro-F1 del SVM) y `args`.
- `guide_src/content.py` → fuente única de la guía (bloques `H1/H2/H3/P/UL/OL/T/IMG/CODE/BOX/PB`); `build_guide.py` ejecuta contenido → PDF (ReportLab) → Word (docx-js).

## 8. Cómo verificar que todo sigue bien tras tus cambios

1. `python validate_link.py` → la BER sin codificar debe seguir sobre la teoría.
2. `python smoke_test.py` → debe detectar los 73 latidos sintéticos sin falsos positivos, reducir el tono de 60 Hz en decenas de dB y leer el registro WFDB falso (también con `return_rr=True`).
3. `python check_data.py` → recuentos de DS1/DS2 como en el README.
4. `python run_experiment.py --synthetic --epochs 3 --ebn0 4 12 --also_svm --out /tmp/x` (y con `--rr`) → solo prueba que el pipeline corre.
5. Antes de entregar la guía: abrir el PDF y el Word generados y comprobar tablas y figuras.

## 9. Contexto de la asignatura (para justificar decisiones en la defensa)

Temario con el que conecta el proyecto: **Tema 2** (fundamentos de ciencia de datos: normalización con parámetros aprendidos solo en entrenamiento, fuga de datos); **Tema 3** (maldición de la dimensionalidad, regla de Peduzzi: 942 latidos S / 200 variables = 4.7 < 10; PCA; ingeniería de características); **Tema 4** (validación, métricas multiclase, matriz de confusión, test de permutación); **Tema 5** (no supervisado); **Tema 6** (SVM, ensembles); y el notebook de introducción a PyTorch (tensores, autograd, descenso de gradiente: lo que hace `loss.backward()` y `opt.step()` en `cnn.py`).

## 10. Referencias principales

Ver `README.md` §11 y la sección 14 de la guía (con todos los enlaces y DOI).
