# Telemonitorización de ECG de extremo a extremo (MIT-BIH + CNN 1D + enlace OFDM)

Proyecto de la asignatura **Inteligencia Artificial aplicada a Comunicaciones y Señales Biomédicas**.
Autor del repositorio: Abel Tamsamani Molina (proyecto en pareja).

> **Si eres una IA o una persona que recibe este repositorio para terminarlo, lee primero [`CONTEXT_FOR_AI.md`](CONTEXT_FOR_AI.md)**:
> contiene el estado exacto del trabajo, las decisiones tomadas, las trampas conocidas y la lista priorizada de lo que falta.
> La explicación teórica completa (con glosario y preguntas de defensa) está en [`docs/Guia_Proyecto_ECG_OFDM.pdf`](docs/Guia_Proyecto_ECG_OFDM.pdf) (y `.docx`).

---

## 1. Qué hace el proyecto

Simula un **telemonitor de ECG**: un dispositivo en el paciente filtra la señal, detecta cada latido, lo digitaliza y lo envía por un **enlace inalámbrico OFDM** a un servidor, donde una **red neuronal convolucional 1D** clasifica el latido. Se mide cómo se degrada el diagnóstico cuando el canal empeora.

**Pregunta de investigación:** ¿a partir de qué calidad de canal (Eb/N0, BER) deja de ser fiable el diagnóstico automático de arritmias, y cuánto desplaza ese umbral la codificación de canal?

```
ECG (MIT-BIH, 360 Hz)
  -> filtro paso alto 0.5 Hz + notch de red -> detección QRS -> ventana de 200 muestras por latido
  -> cuantización a 11 bits (2200 bits por latido)
  -> [código convolucional K=7 R=1/2 + entrelazado]  (opcional)
  -> BPSK/QPSK -> OFDM (IFFT 64 + prefijo cíclico 16) -> canal AWGN o Rayleigh multitrayecto (4 caminos)
  -> FFT -> ecualización (CSI perfecta) -> [desentrelazado + Viterbi suave]
  -> bits a mV -> z-score por latido -> CNN 1D (+ 5 rasgos de intervalo RR, opcional) -> clase N / S / V / F
```

Las clases son las de la norma AAMI EC57: **N** (normal), **S** (ectópico supraventricular), **V** (ectópico ventricular), **F** (fusión). La clase Q se descarta y los registros con marcapasos (102, 104, 107, 217) se excluyen. Partición **inter-paciente** DS1 (entrenamiento) / DS2 (test) de de Chazal et al. (2004).

## 2. Estado actual (15 de diciembre de 2026)

| Parte | Estado | Etiqueta |
|---|---|---|
| Simulador del enlace (`linksim.py`) | Hecho y **validado**: la BER simulada sin codificar coincide con la teoría (BPSK AWGN y Rayleigh) | verificado con simulación |
| Preprocesado, detector QRS, lectura MIT-BIH (`ecgproc.py`) | Hecho; recuentos por clase coinciden con la referencia publicada (diferencias de ≤14 latidos) | verificado con datos reales |
| CNN 1D, SVM de comparación, métricas (`cnn.py`, `run_experiment.py`) | Hecho y ejecutado con MIT-BIH real | verificado con datos reales |
| Intervalos RR como segunda entrada (`--rr`) | Hecho; mejora clara en la pasada rápida | orientativo (1 semilla) |
| **Pasada rápida** con datos reales (1 semilla, `--n_cap 3000`, rejilla de 4 dB) | Hecha: ver `results/pasada_rapida/` y la sección 6 | orientativo |
| **Corrida final** (3 semillas, rejilla fina, rango ancho para Rayleigh) | Hecha: `results/final/` (resumen en `results/final/resumen.md`) y sección 8 | verificado con datos reales |
| **Mejoras** (mitigación en el receptor y UEP, `mejoras.py`) | Hechas y evaluadas con las CNN de la corrida final: `results/final/s*/mejoras.json` | verificado con datos reales |
| Agregación de semillas (`aggregate_results.py`) | Hecha con las 3 semillas de la corrida final | – |
| Guía en PDF/Word | Hecha y actualizada con la pasada rápida; hay que **actualizar las cifras tras la corrida final** | – |
| Memoria (`Memoria.ipynb`) | Hecha y ejecutada con los resultados finales y los registros reales de MIT-BIH | – |
| Presentación | Hecha (10 min, plantilla UMA): `docs/presentacion/Presentacion_ECG_OFDM.pdf` y `.pptx` con notas del orador | – |

## 3. Estructura del repositorio

| Archivo / carpeta | Qué es |
|---|---|
| `linksim.py` | Enlace completo: cuantización (`float_to_bits`, `bits_to_float`), código convolucional K=7 (171,133) (`conv_encode`), decodificador Viterbi suave (`viterbi_decode`), clase `OFDMLink` (BPSK/QPSK, OFDM 64+16, canales AWGN y Rayleigh de 4 caminos, entrelazado solo con código), y las BER teóricas (`ber_bpsk_awgn`, `ber_bpsk_rayleigh`). |
| `ecgproc.py` | Constantes (FS=360, ventana 90+110, listas DS1/DS2, mapeo AAMI), `preprocess` (paso alto + notch, fase cero o causal), `detect_qrs` (Pan-Tompkins simplificado), `match_detections`, `extract_beats`, `rr_features` (5 rasgos RR), `load_record`, `build_dataset` (con caché `.npz`). |
| `cnn.py` | `ECGCNN` (111 876 parámetros; 112 996 con RR), `zscore` por latido, `train` (entropía cruzada ponderada, Adam, selección por macro-F1 de validación), `predict`, `metrics`. |
| `run_experiment.py` | Experimento completo: entrena en DS1 (validación por paciente), evalúa DS2 sin canal y tras el enlace para cada Eb/N0, canal y codificación; compara con PCA+SVM; imprime umbral de fiabilidad y sensibilidad por registro; guarda `resultados.json`, `cnn.pt` y 3 figuras. |
| `aggregate_results.py` | Agrega varias corridas (una por semilla) en `resumen.md` y figuras con media ± desviación. |
| `validate_link.py` | Valida el enlace contra la teoría (no necesita datos). Genera `validacion_enlace.png` y `validate_link_results.npy`. |
| `smoke_test.py` | Prueba de humo con señal **sintética** (filtros, detector QRS, lectura WFDB falsa, lectura con RR). Sus números **no son resultados**. |
| `download_data.py` / `check_data.py` | Descarga del MIT-BIH con `wfdb` / comprobación de recuentos por clase de DS1 y DS2. |
| `make_figs.py` | Regenera las figuras de la guía en `figs/` (diagrama del sistema, ondas PQRST, preprocesado, bits, probabilidad de latido erróneo, OFDM, CNN, validación). Las figuras de preprocesado y bits usan señal sintética ilustrativa. |
| `build_guide.py` + `guide_src/` | Regenera la guía (`docs/*.pdf` y `docs/*.docx`) desde una única fuente (`guide_src/content.py`). |
| `docs/` | Guía del proyecto en PDF y Word. |
| `figs/` | Figuras usadas en la guía. |
| `results/pasada_rapida/` | Salidas reales de la pasada rápida: `con_rr/` y `sin_rr/` (cada una con `resultados.json`, 3 figuras y `log.txt`). |
| `results/validate_link.log` | Salida de `validate_link.py`. |
| `validate_link_results.npy` | BER simulada para la validación (la lee `make_figs.py` y la guía). |

## 4. Instalación

Se necesita Python 3 (probado con 3.13 en Linux; el autor usa 3.14 en Windows, donde `torch` puede no tener rueda disponible: si `pip install torch` falla, usa Python 3.12 o 3.13, o Google Colab).

**Windows (PowerShell):**
```powershell
git clone <URL-de-tu-fork>
cd <carpeta-del-repo>
python -m venv .venv
.\.venv\Scripts\Activate.ps1      # si bloquea: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
python -m pip install -r requirements.txt
```
**Linux / macOS:**
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```
Versiones con las que se ejecutó todo en el entorno de desarrollo: numpy 2.5.3, scipy 1.18.1, scikit-learn 1.9.1, matplotlib 3.11.2, torch 2.15.0, wfdb 5.3.0.

## 5. Datos (no incluidos en el repositorio)

La base **MIT-BIH Arrhythmia Database v1.0.0** (PhysioNet, licencia Open Data Commons Attribution 1.0) no se sube al repositorio (unos 83 MB). Para obtenerla:

```bash
python download_data.py          # crea ./mitdb con los 48 registros (.dat .hea .atr)
```
o descarga el ZIP desde <https://physionet.org/content/mitdb/1.0.0/> y descomprímelo de modo que `100.dat`, `100.hea`, `100.atr`... estén directamente en la carpeta que pases a `--data_dir`. Los archivos extra (`.xws`, `.at_`, `x_mitdb/`...) se ignoran.

Comprueba la lectura (debe imprimir una línea por registro y, al final, `DS1 N,S,V,F = [45854 944 3788 414]` y `DS2 ... [44245 1837 3220 388]`):
```bash
python check_data.py             # espera los datos en ./mitdb (edita la ruta si usas otra)
```
Recuentos de la tabla de referencia publicada (BioMed Eng OnLine 13:90, 2014): DS1 = 45868 / 942 / 3787 / 415; DS2 = 44258 / 1837 / 3221 / 388. Las diferencias (≤14 latidos) probablemente vienen del tratamiento de las anotaciones en los bordes del registro; no está comprobado.

> **Caché:** `build_dataset` guarda `beats_cache_ds1.npz` y `beats_cache_ds2.npz` (y `beats_cache_rr_*` con `--rr`). **Se reutilizan aunque cambies `--data_dir` o el preprocesado: bórralos si cambias algo de `ecgproc.py`.**

## 6. Cómo reproducir los resultados, paso a paso

```bash
# 1) Validar el simulador de enlace (sin datos, ~1 min). La BER sin codificar debe caer sobre la teoría.
python validate_link.py

# 2) Prueba de humo (sin datos; solo comprueba que el código corre)
python smoke_test.py

# 3) Pasada rápida con datos reales (unos 10 min en CPU), con y sin RR
python run_experiment.py --data_dir mitdb --rr --n_cap 3000 --epochs 15 --ebn0 0 4 8 12 16 20 --also_svm --out res_rr
python run_experiment.py --data_dir mitdb       --n_cap 3000 --epochs 15 --ebn0 0 4 8 12 16 20 --also_svm --out res_sin_rr

# 4) Corrida final: 3 semillas, rejilla fina y rango ancho (Rayleigh sin codificar necesita >20 dB) + agregación.
#    Un solo comando; guarda todo en results/final/ (s0, s1, s2 con su log.txt, y resumen.md + figuras medias).
.\run_final.ps1            # Windows (PowerShell)
bash run_final.sh          # Linux / macOS / Colab
#    (Equivale a lanzar run_experiment.py --rr --n_cap 3000 --epochs 15 --also_svm
#     --ebn0 0 2 3 4 5 6 7 8 9 10 12 14 16 20 24 28 32 36 40 con --seed 0, 1 y 2,
#     y después aggregate_results.py results/final/s0 results/final/s1 results/final/s2 --out results/final)
```
Tiempo estimado de la corrida final: unos 20 min por semilla (≈1 h en total) con 2 hilos de CPU. Es una extrapolación de los tiempos por punto de la pasada rápida (unos 2 s sin código y unos 18 s con código), no una medida; en otro PC puede variar.

La explicación de cada parte del proyecto, pensada para la defensa, está en [`docs/explicacion_por_apartados.md`](docs/explicacion_por_apartados.md).

**Mejoras evaluadas** (después de la corrida final, con las mismas CNN ya entrenadas): mitigación en el receptor (filtro de Hampel simplificado antes del z-score) y protección desigual de errores (código convolucional solo en los 4 bits altos de cada muestra: 3012 bits por latido frente a 4412). Código en `mejoras.py`; se lanzan con `ejecutar_mejoras.bat` (Windows), `.\run_mejoras.ps1` o `bash run_mejoras.sh`, y escriben `results/final/s*/mejoras.json`.

**Memoria:** [`Memoria.ipynb`](Memoria.ipynb), en la raíz. Lee los resultados de `results/`: usa `results/final/` si existe y, si no, la pasada rápida (y lo avisa). Tras la corrida final basta con abrirla y hacer *Kernel → Restart & Run All*: todas las tablas, figuras y conclusiones se recalculan solas.
(En PowerShell, las líneas largas se pueden partir con el acento grave `` ` `` al final.)

### Opciones de `run_experiment.py`

| Opción | Por defecto | Significado |
|---|---|---|
| `--data_dir` | `mitdb` | Carpeta con los registros WFDB. |
| `--cache` | `beats_cache` | Prefijo de los `.npz` con los latidos ya segmentados. |
| `--out` | `resultados` | Carpeta de salida. |
| `--epochs` | 25 | Épocas de entrenamiento de la CNN. |
| `--n_cap` | sin límite | Máximo de latidos **N** en test (solo para ir rápido; ver aviso abajo). |
| `--ebn0` | 0 2 … 20 | Lista de Eb/N0 en dB. |
| `--mod` | `bpsk` | `bpsk` o `qpsk`. |
| `--tol` | 0.02 | Caída admisible de macro-F1 respecto a la referencia sin canal para definir el umbral. |
| `--seed` | 0 | Semilla (cambia entrenamiento, partición de validación y realizaciones de ruido/canal). |
| `--rr` | desactivado | Añade 5 rasgos de intervalo RR (CNN y SVM). |
| `--val_size` | 0.25 | Fracción de **pacientes** de DS1 usada para validación. |
| `--also_svm` | desactivado | Compara con PCA(15) + SVM-RBF sobre las mismas señales recibidas. |
| `--synthetic` | desactivado | Solo prueba de humo con datos sintéticos. |

> **Aviso con `--n_cap`:** reduce solo los latidos N de DS2. La sensibilidad por clase y la exactitud balanceada no cambian, pero **la precisión (PPV) y la exactitud global sí**. Para cifras finales de esas dos métricas, ejecuta sin `--n_cap`.

## 7. Cómo funciona (lo esencial)

- **Cuantización:** 11 bits en el rango ±5 mV (4.88 µV por nivel; formato nativo del MIT-BIH: 11 bits sobre 10 mV). Binario natural, MSB primero. Un error en el MSB desplaza la muestra 5 mV, varias veces el pico R; por eso incluso BER pequeñas estropean latidos (con BER = 1e-4, el 20 % de los paquetes de 2200 bits tiene algún error).
- **Código:** convolucional K=7, tasa 1/2, generadores (171,133) octal, 6 bits de cola, Viterbi de decisión suave; entrelazador pseudoaleatorio fijo (solo con código).
- **OFDM:** 64 subportadoras (todas con datos), CP de 16, un coeficiente de ecualización por subportadora (combinación de máxima razón).
- **Canales:** AWGN; Rayleigh de 4 caminos con perfil exponencial (`decay=1.5`) y energía total 1, una realización independiente por símbolo OFDM.
- **Definición de Eb/N0:** sobre bits de información, sin cobrar el prefijo cíclico: `Es/N0 = Eb/N0 · k · Rc`.
- **Clasificador:** 3 bloques Conv1D (16, 32, 64 filtros; k = 7, 5, 3) + BN + ReLU + MaxPool 2, Flatten (1600), Dropout 0.3, Linear 64, Linear 4. Pérdida: entropía cruzada con pesos `N/(4·n_c)`. Adam 1e-3, lotes de 256. Se conserva la época de mejor macro-F1 en validación.
- **Entrenamiento:** con ECG limpio de DS1 (solo cuantizado a 11 bits). **Test:** DS2, tras el enlace. El z-score por latido se hace en el receptor, después de decodificar.
- **Umbral de fiabilidad (decisión de diseño, no una norma):** menor Eb/N0 desde el cual el macro-F1 de la CNN se mantiene a menos de `--tol` (0.02) de la referencia sin canal.
- **Intervalos RR (`--rr`):** `[RR previo, RR siguiente, previo/medio_local, siguiente/medio_local, medio_local]` (medio_local = media de los 10 RR previos). Supuesto: los RR salen de los instantes de llegada de los paquetes y **no pasan por el enlace** (se suponen sin errores).

## 8. Resultados

### 8.1 Corrida final (3 semillas, N limitado a 3000, rejilla fina hasta 40 dB)

Referencia sin canal (DS2, con RR): macro-F1 de la CNN **0.525 ± 0.043** (semillas: 0.537 / 0.468 / 0.571); PCA+SVM 0.522 ± 0.075. La referencia varía bastante entre semillas (y la pasada rápida, con la semilla 0 en otro ordenador, dio 0.619): el entrenamiento no es reproducible bit a bit entre máquinas y la validación tiene muy pocos latidos S y F.

Umbral de fiabilidad de la CNN (tol 0.02; cada semilla respecto a su propia referencia):

| Caso | Umbral por semilla (dB) | Media |
|---|---|---|
| AWGN sin código | 8, 8, 8 | 8.0 |
| AWGN con código | 3, 3, 3 | 3.0 |
| Rayleigh sin código | 32, 28, 28 | 29.3 |
| Rayleigh con código | 6, 6, 6 | 6.0 |

El PCA+SVM se degrada menos con el canal que la CNN (umbrales más bajos en los cuatro casos; ver la tabla 9.3 de la memoria).

**Mejoras** (umbral medio de las 3 semillas; mismas CNN y mismo test; otra realización del ruido):

| Canal | Sin código | + mitigación | UEP (3012 bits) | UEP + mitigación | Código completo (4412 bits) |
|---|---|---|---|---|---|
| AWGN | 8.0 | 4.7 | 3.7 | 3.7 | 3.0 |
| Rayleigh | 30.7 | 14.7 | 9.3 | 9.0 | 6.0 |

### 8.2 Pasada rápida (orientativa: 1 semilla, N limitado a 3000, rejilla de 4 dB)

Referencia sin canal (DS2, CNN):

| | macro-F1 | exactitud balanceada | sensibilidad N / S / V / F |
|---|---|---|---|
| Sin RR | 0.462 | 0.481 | 0.80 / 0.08 / 0.88 / 0.15 |
| Con RR | 0.619 | 0.633 | 0.72 / 0.53 / 0.93 / 0.35 |

PCA+SVM: macro-F1 0.507 sin RR y 0.627 con RR. **Con RR la CNN y el SVM quedan empatados; sin RR el SVM es mejor.**

El registro 232 aporta 1382 de los 1837 latidos S de DS2: sin RR su sensibilidad de S fue 0.00, con RR 0.48.

Umbral de fiabilidad con RR (tol 0.02, resolución de 4 dB): AWGN sin código 12 dB (a 8 dB la pérdida es 0.022, justo sobre la tolerancia); AWGN con código 4 dB; Rayleigh sin código no se alcanza hasta 20 dB (BER 2.5e-3); Rayleigh con código 8 dB. La forma exacta de la transición calidad-BER no se puede afirmar con uno o dos puntos en esa zona.

Figuras y registros completos: `results/pasada_rapida/con_rr/` y `.../sin_rr/`.

**Validación del enlace** (BPSK, simulado frente a teoría; `validate_link.py`): AWGN sin codificar 0/2/4/6/8 dB = 7.88e-2 / 3.74e-2 / 1.25e-2 / 2.49e-3 / 1.91e-4 (teoría 7.86e-2 / 3.75e-2 / 1.25e-2 / 2.39e-3 / 1.91e-4). Rayleigh sin codificar 0/2/4/6/8 dB = 0.1458 / 0.1097 / 0.0777 / 0.0532 / 0.0352 (teoría 0.146 / 0.108 / 0.0771 / 0.0530 / 0.0355). A 0 dB el código empeora la BER (efecto umbral).

## 9. Limitaciones y supuestos (hay que declararlos en la memoria)

- CSI perfecta y sincronización perfecta; canal independiente por símbolo OFDM; sin pilotos ni bandas de guarda.
- Un solo canal ECG (MLII), cuatro clases, MIT-BIH pequeño (47 pacientes) y antiguo (1975-79).
- CNN entrenada sin errores de canal. El detector QRS propio es una versión didáctica; el experimento principal usa las posiciones de las anotaciones.
- La clase F tiene pocos latidos y casi todos de pocos pacientes (208 en entrenamiento, 213 en test): su sensibilidad es muy ruidosa. La validación por paciente tiene pocos latidos S y F, así que la selección de época es ruidosa.
- Resultados con 1 semilla: las diferencias pequeñas entre CNN y SVM pueden ser ruido.
- **No es un dispositivo médico ni una validación clínica.**

## 10. Regenerar la guía

```bash
pip install -r requirements-docs.txt     # reportlab, pillow
npm install docx                         # y tener Node.js instalado
python build_guide.py                    # escribe docs/Guia_Proyecto_ECG_OFDM.pdf y .docx
```
`guide_src/content.py` es la **única fuente** del texto (formato propio: bloques `H1/H2/P/UL/OL/T/IMG/CODE/BOX`); los dos renderizadores (`render_pdf.py` con ReportLab y `render_docx.js` con docx-js) leen el mismo JSON. El PDF usa **solo ASCII en las fórmulas** (las fuentes por defecto de ReportLab no dibujan bien muchos símbolos Unicode). La tabla 10.1 de la guía se calcula sola desde `results/pasada_rapida/con_rr/resultados.json`.

## 11. Referencias

- Moody GB, Mark RG. *The impact of the MIT-BIH Arrhythmia Database.* IEEE Eng Med Biol 20(3):45-50, 2001. <https://physionet.org/content/mitdb/1.0.0/>
- Goldberger AL et al. *PhysioBank, PhysioToolkit, and PhysioNet.* Circulation 101(23):e215-e220, 2000.
- de Chazal P, O'Dwyer M, Reilly RB. *Automatic classification of heartbeats using ECG morphology and heartbeat interval features.* IEEE TBME 51(7):1196-1206, 2004.
- Pan J, Tompkins WJ. *A Real-Time QRS Detection Algorithm.* IEEE TBME BME-32(3):230-236, 1985.
- Kiranyaz S, Ince T, Gabbouj M. *Real-Time Patient-Specific ECG Classification by 1-D Convolutional Neural Networks.* IEEE TBME, 2016.
- Evaluación inter-paciente: arXiv 1810.04121. Recuentos DS1/DS2: BioMed Eng OnLine 13:90 (2014).
- Documentación de `wfdb`: <https://wfdb.readthedocs.io/>

## 12. Licencia

Este repositorio **no incluye aún un archivo de licencia**; añade el que corresponda antes de reutilizar o redistribuir el código. Los datos del MIT-BIH tienen su propia licencia (ODC-By 1.0) y su cita obligatoria (arriba).
