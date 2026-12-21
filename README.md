# Telemonitorización de ECG de extremo a extremo (MIT-BIH + CNN 1D + enlace OFDM)

Proyecto de la asignatura **Inteligencia Artificial aplicada a Comunicaciones y Señales Biomédicas**.

**Autores:** Abel Tamsamani Molina y Alejandro Vargas Salvatierra.

## Resultados en un vistazo

**Pregunta:** ¿a partir de qué calidad de canal deja de ser fiable el diagnóstico automático de arritmias cuando el ECG viaja por un enlace OFDM, y cuánto ayuda la codificación de canal?

Umbral de fiabilidad (menor Eb/N0 con el que el macro-F1 de la CNN no cae más de 0,02 respecto a la clasificación sin canal; media de 3 semillas):

| Canal | Sin código | Sin código + mitigación | UEP (3012 bits/latido) | Código completo (4412 bits/latido) |
|---|---|---|---|---|
| AWGN | 8,0 dB | 4,7 dB | 3,7 dB | 3,0 dB |
| Rayleigh | 29,3 dB* | 14,7 dB | 9,3 dB | 6,0 dB |

\* 30,7 dB en la corrida de las mejoras (otra realización del ruido).

- **Lo que manda es la BER:** el diagnóstico es igual que sin canal hasta BER ≈ 10⁻⁵ y se desploma entre 10⁻⁴ y 10⁻², porque un solo error en un bit alto destruye el latido tras el z-score.
- **La codificación es imprescindible:** ahorra 5 dB en AWGN y unos 23 dB en Rayleigh.
- **Proteger solo los bits altos (UEP)** consigue el 86–87 % de esa ganancia con un 32 % menos de bits. La **mitigación en el receptor** baja el umbral sin código un 40–50 % (de 8 a 4,7 dB en AWGN y de 30,7 a 14,7 dB en Rayleigh) sin enviar ningún bit más.
- **Sin canal**, el macro-F1 de referencia en el test inter-paciente es 0,525 ± 0,043 (CNN) y 0,522 ± 0,075 (PCA+SVM). Con canal, el PCA+SVM se degrada menos que la CNN.

**Entregables:**
- Memoria: [`Memoria.ipynb`](Memoria.ipynb).
- Presentación: [`docs/presentacion/Presentacion_ECG_OFDM.pdf`](docs/presentacion/Presentacion_ECG_OFDM.pdf), y la versión [`.pptx`](docs/presentacion/Presentacion_ECG_OFDM.pptx) con notas del orador.
- Explicación por apartados para la defensa: [`docs/explicacion_por_apartados.md`](docs/explicacion_por_apartados.md).
- Paquete de entrega (zip con la presentación, la memoria en HTML y en Jupyter, el código y los resultados): [`entrega/Entrega_ECG_OFDM.zip`](entrega/Entrega_ECG_OFDM.zip), con su [`LEEME_ENTREGA.md`](entrega/LEEME_ENTREGA.md).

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

## 2. Qué está hecho

| Parte | Estado |
|---|---|
| Simulador del enlace (`linksim.py`) | **Validado**: la BER simulada sin codificar coincide con la teoría (BPSK en AWGN y Rayleigh). |
| Preprocesado, detector QRS y lectura de MIT-BIH (`ecgproc.py`) | Recuentos por clase iguales a la referencia publicada (diferencias de 14 latidos como mucho). Detector QRS: Se 0,988 y PPV 0,999 en DS2. |
| CNN 1D, PCA+SVM y métricas (`cnn.py`, `run_experiment.py`) | Ejecutados con MIT-BIH real. |
| Pasada rápida (1 semilla, rejilla de 4 dB) | `results/pasada_rapida/`. Orientativa; sirvió para fijar la corrida final. |
| **Corrida final** (3 semillas, 19 valores de Eb/N0 hasta 40 dB) | `results/final/` (resumen agregado en `results/final/resumen.md`). |
| **Mejoras**: mitigación en el receptor y UEP (`mejoras.py`) | Evaluadas con las mismas CNN de la corrida final: `results/final/s*/mejoras.json`. |
| **Memoria** (`Memoria.ipynb`) | Ejecutada con los resultados finales y los registros reales de MIT-BIH. |
| **Presentación** (10 min, plantilla de la UMA) | `docs/presentacion/` (PDF y PowerPoint con notas del orador). |
| Guía teórica (`docs/Guia_Proyecto_ECG_OFDM.pdf` y `.docx`) | Teoría, glosario, 29 preguntas de defensa con respuesta y resultados finales (secciones 10.2 y 10.3). |

## 3. Estructura del repositorio

| Archivo / carpeta | Qué es |
|---|---|
| `Memoria.ipynb` | Memoria del proyecto. Lee `results/` (la corrida final si existe) y recalcula todas las tablas, figuras y conclusiones. |
| `linksim.py` | Enlace completo: cuantización (`float_to_bits`, `bits_to_float`), código convolucional K=7 (171,133) (`conv_encode`), Viterbi suave (`viterbi_decode`), clase `OFDMLink` (BPSK/QPSK, OFDM 64+16, AWGN y Rayleigh de 4 caminos, entrelazado solo con código) y BER teóricas (`ber_bpsk_awgn`, `ber_bpsk_rayleigh`). |
| `ecgproc.py` | Constantes (FS=360, ventana 90+110, listas DS1/DS2, mapeo AAMI), `preprocess` (paso alto + notch, fase cero o causal), `detect_qrs` (Pan-Tompkins simplificado), `match_detections`, `extract_beats`, `rr_features` (5 rasgos RR), `load_record`, `build_dataset` (con caché `.npz`). |
| `cnn.py` | `ECGCNN` (111 876 parámetros; 112 996 con RR), `zscore` por latido, `train` (entropía cruzada ponderada, Adam, selección por macro-F1 de validación), `predict`, `metrics`. |
| `run_experiment.py` | Experimento: entrena en DS1 (validación por paciente), evalúa DS2 sin canal y tras el enlace para cada Eb/N0, canal y codificación; compara con PCA+SVM; guarda `resultados.json`, `cnn.pt` y 3 figuras. |
| `mejoras.py` | Las dos mejoras: `mitigar` (filtro de Hampel simplificado antes del z-score) y `UEPLink` (código convolucional solo en los bits altos de cada muestra). |
| `run_mejoras.py` | Evalúa las mejoras con la CNN ya entrenada de una corrida final y el mismo conjunto de test; escribe `mejoras.json`. |
| `run_final.ps1` / `run_final.sh` | Corrida final completa: 3 semillas + agregación en `results/final/`. |
| `run_mejoras.ps1` / `run_mejoras.sh` | Evaluación de las mejoras para las 3 semillas. |
| `ejecutar_todo.bat` / `ejecutar_mejoras.bat` | Lanzadores de doble clic para Windows (ver sección 6). |
| `aggregate_results.py` | Agrega varias corridas (una por semilla) en `resumen.md` y figuras con media ± desviación. |
| `validate_link.py` | Valida el enlace contra la teoría (no necesita datos). Genera `validate_link_results.npy`. |
| `smoke_test.py` | Prueba de humo con señal **sintética**. Sus números **no son resultados**. |
| `download_data.py` / `check_data.py` | Descarga de MIT-BIH con `wfdb` / comprobación de los recuentos por clase de DS1 y DS2. |
| `make_figs.py`, `build_guide.py`, `guide_src/` | Figuras y guía teórica (ver sección 10). |
| `requirements.txt` / `requirements-memoria.txt` / `requirements-docs.txt` | Dependencias del experimento / de la memoria (pandas, Jupyter) / de la guía. |
| `results/final/` | Corrida final: `s0`, `s1` y `s2` (cada una con `resultados.json`, `mejoras.json`, figuras y logs) y `resumen.md` con las figuras medias. |
| `results/pasada_rapida/` | Pasada rápida: `con_rr/` y `sin_rr/`. |
| `docs/` | Guía teórica (PDF y Word), `explicacion_por_apartados.md` y `presentacion/`. |
| `figs/` | Figuras de la guía. |
| `entrega/` | Paquete de entrega (`Entrega_ECG_OFDM.zip`) y su `LEEME_ENTREGA.md`. |
| `CONTEXT_FOR_AI.md` | Notas de traspaso del proceso de desarrollo (decisiones y trampas conocidas). |

## 4. Instalación

Se necesita **Python 3.10–3.13**. En Windows, PyTorch todavía no se instala con Python 3.14: si `pip install torch` falla, instala Python 3.13.

**Windows, la vía rápida:** doble clic en `ejecutar_todo.bat`. Busca un Python compatible, crea el entorno `.venv`, instala las dependencias, descarga MIT-BIH, comprueba los datos y lanza la corrida final. Ver la sección 6.

**Windows (PowerShell), a mano:**
```powershell
git clone https://github.com/abeeltm/telemonitorizacion-ecg-ofdm.git
cd telemonitorizacion-ecg-ofdm
python -m venv .venv
.\.venv\Scripts\Activate.ps1      # si lo bloquea: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
python -m pip install -r requirements.txt
```
**Linux / macOS:**
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```
Versiones con las que se ejecutaron la corrida final, las mejoras y la memoria (Windows 11): Python 3.13, numpy 2.5.5, scipy 1.18.1, scikit-learn 1.10.0, matplotlib 3.11.2, torch 2.15.0 (CPU), wfdb 6.3.0 y pandas 3.1.2.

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

**Windows con doble clic:**
1. `ejecutar_todo.bat`: entorno, datos y corrida final (3 semillas). En el PC donde se ejecutó tardó unos 25 min por semilla, alrededor de 1 h 15 min en total, sin contar la instalación.
2. `ejecutar_mejoras.bat`: evalúa las mejoras con las redes ya entrenadas (entre 15 y 23 min por semilla) y después ejecuta la memoria, que queda guardada con todas sus salidas.

**Paso a paso (cualquier sistema):**
```bash
# 1) Validar el simulador de enlace (sin datos, ~1 min). La BER sin codificar debe caer sobre la teoría.
python validate_link.py

# 2) Prueba de humo (sin datos; solo comprueba que el código corre)
python smoke_test.py

# 3) Pasada rápida con datos reales (opcional; unos 10 min en CPU), con y sin RR
python run_experiment.py --data_dir mitdb --rr --n_cap 3000 --epochs 15 --ebn0 0 4 8 12 16 20 --also_svm --out res_rr
python run_experiment.py --data_dir mitdb       --n_cap 3000 --epochs 15 --ebn0 0 4 8 12 16 20 --also_svm --out res_sin_rr

# 4) Corrida final: 3 semillas, rejilla fina y rango ancho (Rayleigh sin codificar necesita >20 dB) + agregación
.\run_final.ps1            # Windows (PowerShell)
bash run_final.sh          # Linux / macOS / Colab
#    (equivale a run_experiment.py --rr --n_cap 3000 --epochs 15 --also_svm
#     --ebn0 0 2 3 4 5 6 7 8 9 10 12 14 16 20 24 28 32 36 40 con --seed 0, 1 y 2,
#     y después aggregate_results.py results/final/s0 results/final/s1 results/final/s2 --out results/final)

# 5) Mejoras con las CNN de la corrida final (escribe results/final/s*/mejoras.json)
.\run_mejoras.ps1          # Windows (PowerShell)
bash run_mejoras.sh        # Linux / macOS / Colab

# 6) Memoria: abrir Memoria.ipynb y hacer Restart & Run All, o sin abrirla:
pip install -r requirements-memoria.txt
jupyter nbconvert --to notebook --execute --inplace Memoria.ipynb
```
La memoria usa `results/final/` si existe y, si no, la pasada rápida (y lo avisa). Con la carpeta `mitdb` presente, sus figuras de señal se hacen con registros reales; sin ella, con un ECG sintético ilustrativo.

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

## 9. Limitaciones y supuestos

- CSI perfecta y sincronización perfecta; canal independiente por símbolo OFDM; sin pilotos ni bandas de guarda.
- Un solo canal ECG (MLII), cuatro clases, MIT-BIH pequeño (47 pacientes) y antiguo (1975-79).
- CNN entrenada sin errores de canal. El detector QRS propio es una versión didáctica; el experimento principal usa las posiciones de las anotaciones.
- La clase F tiene pocos latidos y casi todos de pocos pacientes (208 en entrenamiento, 213 en test): su sensibilidad es muy ruidosa. La validación por paciente tiene pocos latidos S y F, así que la selección de época es ruidosa.
- Variabilidad del entrenamiento: con 3 semillas, el macro-F1 de referencia va de 0,468 a 0,571 y no es reproducible bit a bit entre ordenadores. Los umbrales se miden respecto a la referencia de cada semilla y salen prácticamente iguales en las tres.
- **No es un dispositivo médico ni una validación clínica.**

## 10. Regenerar la guía

```bash
pip install -r requirements-docs.txt     # reportlab, pillow
npm install docx                         # y tener Node.js instalado
python build_guide.py                    # escribe docs/Guia_Proyecto_ECG_OFDM.pdf y .docx
```
`guide_src/content.py` es la **única fuente** del texto (formato propio: bloques `H1/H2/P/UL/OL/T/IMG/CODE/BOX`); los dos renderizadores (`render_pdf.py` con ReportLab y `render_docx.js` con docx-js) leen el mismo JSON. El PDF usa **solo ASCII en las fórmulas** (las fuentes por defecto de ReportLab no dibujan bien muchos símbolos Unicode). Las tablas de resultados de la guía se calculan solas: la 10.1 desde `results/pasada_rapida/con_rr/`, y la 10.2 y la 10.3 desde `results/final/`.

## 11. Referencias

- Moody GB, Mark RG. *The impact of the MIT-BIH Arrhythmia Database.* IEEE Eng Med Biol 20(3):45-50, 2001. <https://physionet.org/content/mitdb/1.0.0/>
- Goldberger AL et al. *PhysioBank, PhysioToolkit, and PhysioNet.* Circulation 101(23):e215-e220, 2000.
- de Chazal P, O'Dwyer M, Reilly RB. *Automatic classification of heartbeats using ECG morphology and heartbeat interval features.* IEEE TBME 51(7):1196-1206, 2004.
- Pan J, Tompkins WJ. *A Real-Time QRS Detection Algorithm.* IEEE TBME BME-32(3):230-236, 1985.
- Kiranyaz S, Ince T, Gabbouj M. *Real-Time Patient-Specific ECG Classification by 1-D Convolutional Neural Networks.* IEEE TBME, 2016.
- Evaluación inter-paciente: arXiv 1810.04121. Recuentos DS1/DS2: BioMed Eng OnLine 13:90 (2014).
- Documentación de `wfdb`: <https://wfdb.readthedocs.io/>

## 12. Licencia

El código y los documentos de este repositorio se distribuyen bajo la **licencia MIT** (ver [`LICENSE`](LICENSE)), © 2026 Abel Tamsamani Molina y Alejandro Vargas Salvatierra.
Los datos de MIT-BIH **no se incluyen**: tienen su propia licencia (Open Data Commons Attribution 1.0) y su cita obligatoria (sección 11).
