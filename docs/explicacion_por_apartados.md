# Explicación del proyecto, apartado por apartado

Documento de estudio para la defensa. Sigue la cadena de la señal de principio a fin. Para cada parte dice **qué hace**, **dónde está en el código**, **por qué se hizo así** y **qué os pueden preguntar**. Las cifras salen del código, de `results/` o de cuentas hechas con ellos. La teoría ampliada está en `docs/Guia_Proyecto_ECG_OFDM.pdf`.

```
MIT-BIH -> filtrado -> latidos de 200 muestras -> 11 bits -> [código conv. + entrelazado]
        -> BPSK/QPSK -> OFDM -> canal AWGN / Rayleigh -> FFT + ecualización -> [Viterbi]
        -> bits a mV -> z-score -> CNN 1D (+ RR) -> N / S / V / F
```

---

## 1. Los datos: MIT-BIH Arrhythmia (`ecgproc.py`)

**Qué es.** Son 48 registros de ECG de unos 30 minutos cada uno, de 47 personas. Están muestreados a 360 Hz y cuantizados a 11 bits en un rango de 10 mV, con 2 canales. Cada latido viene anotado a mano por cardiólogos: la posición del pico R y el tipo de latido.

**Las clases (norma AAMI EC57).** Los símbolos de anotación se agrupan en 4 clases (diccionario `AAMI`):

| Clase | Significado | Símbolos MIT-BIH |
|---|---|---|
| N | Normal (y bloqueos de rama) | N, L, R, e, j |
| S | Ectópico supraventricular: latido prematuro que nace en las aurículas | A, a, J, S |
| V | Ectópico ventricular: nace en los ventrículos y tiene un QRS ancho y deforme | V, E |
| F | Fusión de un latido normal y uno ventricular | F |

La clase Q se descarta porque casi no tiene latidos. También se excluyen los 4 registros con marcapasos (102, 104, 107 y 217), como se hace por convención.

**La partición inter-paciente (DS1/DS2, de Chazal 2004).** Se entrena con 22 pacientes (DS1) y se evalúa con otros 22 distintos (DS2).
- *Por qué:* si los latidos de un mismo paciente estuvieran en entrenamiento y en test, la red reconocería al paciente en vez de la arritmia. Saldrían resultados del 99 % que no sirven en la práctica. Es **fuga de datos** (Tema 2).
- La validación también se separa **por paciente**: `GroupShuffleSplit` toma el 25 % de los pacientes de DS1.

**Recuentos obtenidos** (`check_data.py`):
- DS1 (N, S, V, F) = 45854 / 944 / 3788 / 414.
- DS2 (N, S, V, F) = 44245 / 1837 / 3220 / 388.

Coinciden con la tabla publicada salvo diferencias de 14 latidos como mucho.

> **Pregunta típica:** «¿Por qué vuestros resultados son peores que los de los artículos que dan un 99 %?» Porque esos artículos suelen mezclar pacientes (partición intra-paciente). Con la partición inter-paciente, el problema es mucho más difícil y más realista.

---

## 2. Preprocesado (`preprocess` en `ecgproc.py`)

Tiene dos filtros:

1. **Paso alto Butterworth de orden 2 a 0,5 Hz.** Elimina la **deriva de la línea base**, una oscilación lenta causada por la respiración y el movimiento de los electrodos. 0,5 Hz está por debajo del ritmo cardíaco (unos 60 lpm son 1 Hz), así que no se pierde información del latido.
2. **Notch (`iirnotch`, Q = 30) a 60 Hz.** Elimina la **interferencia de la red eléctrica**. Es de 60 Hz porque los registros son de EE. UU.; en España sería de 50 Hz. Los registros que se digitalizaron al doble de velocidad tienen la interferencia en 30 Hz (lista `DOUBLE_SPEED`).

Los filtros se aplican con **fase cero** (`sosfiltfilt`): se filtra hacia delante y hacia atrás, así que la forma del QRS no se distorsiona. Esto solo se puede hacer offline. Un dispositivo real tendría que usar `causal=True`, que introduce retardo.

> **Pregunta típica:** «¿Un dispositivo real puede filtrar con fase cero?» No, porque necesita la señal futura. Lo declaramos como simplificación, y el código tiene la opción causal.

---

## 3. Detección de QRS (`detect_qrs`)

Es un **Pan-Tompkins simplificado**, en estos pasos:
1. Pasa-banda de 5 a 15 Hz, la banda donde está la energía del QRS.
2. Derivada, para resaltar las pendientes bruscas.
3. Cuadrado, para que todo sea positivo y realzar los picos grandes.
4. Integración en una ventana de 150 ms.
5. Umbral adaptativo: el 30 % del percentil 90 de la señal en ±5 s.
6. Refinado al máximo real y eliminación de detecciones a menos de 200 ms entre sí (periodo refractario).

**Importante para la defensa.** En el experimento principal, las posiciones de los picos R se toman de las **anotaciones** de MIT-BIH, no del detector (`use_detector=False` por defecto). El detector está implementado y probado (`smoke_test.py`), pero los resultados de clasificación suponen una detección perfecta. Así se aísla el efecto del canal, que es lo que se estudia. Hay que declararlo.

---

## 4. Segmentación y rasgos RR (`extract_beats`, `rr_features`)

- **Ventana:** 90 muestras antes del pico R y 110 después, es decir, **200 muestras (0,556 s)**. Incluye la onda P, el QRS y parte de la T.
- **Rasgos RR (opción `--rr`):** son 5 números por latido:
  - RR previo y RR siguiente.
  - Cada uno de ellos dividido entre la media local de los 10 RR anteriores.
  - Esa media local.

**Por qué hacen falta los RR.** Un latido S tiene casi **la misma forma** que uno normal. Lo que lo distingue es que llega **antes de tiempo**: RR previo corto y pausa después. Mirando solo la forma, la red no puede verlo. Por eso la sensibilidad de S sube de 0,08 a 0,53 al añadir los RR en la pasada rápida.

**Supuestos que hay que declarar:**
- Los RR **no viajan por el enlace**. Se supone que llegan sin errores.
- El RR siguiente obliga a esperar al latido siguiente. Es análisis con un latido de retardo, no tiempo real estricto.

---

## 5. Cuantización y paquete (`float_to_bits`, `bits_to_float` en `linksim.py`)

- Cada muestra se cuantiza a **11 bits en ±5 mV**, en binario natural y con el MSB primero. Es la resolución nativa de MIT-BIH.
  - Escalón (LSB) = 10 mV / 2^11 = **0,0049 mV**.
- **1 latido = 1 paquete = 200 × 11 = 2200 bits.**
- La normalización (z-score: media 0 y desviación 1 por latido) se hace **en el receptor**, después de decodificar.

**La idea clave del proyecto: no todos los bits valen lo mismo.** Un error en el **MSB** (bit más significativo) desplaza esa muestra **5 mV**, mientras que un QRS mide alrededor de 1 mV. Ese pico falso domina la desviación típica del z-score y "aplasta" el latido entero, así que la red ve basura. Un error en un bit bajo apenas se nota. Por eso la clasificación cae aunque la BER sea pequeña.

**Cuenta útil.** La probabilidad de que un paquete de 2200 bits tenga al menos un error es 1 − (1 − BER)^2200:

| BER | Paquetes con algún error |
|---|---|
| 1,97·10⁻⁴ (AWGN sin código, 8 dB) | 35 % |
| 2,48·10⁻³ (Rayleigh sin código, 20 dB) | 99,6 % |

En la pasada rápida, a 8 dB en AWGN sin código el macro-F1 solo baja de 0,619 a 0,597, porque la mayoría de esos errores caen en bits poco significativos. El MSB es 1 de cada 11 bits (200 por latido). La probabilidad de que un latido tenga algún MSB erróneo es 1 − (1 − 1,97·10⁻⁴)^200 ≈ **3,9 %**.

---

## 6. Codificación de canal (`conv_encode`, `viterbi_decode`)

- **Código convolucional K = 7, tasa 1/2, generadores (171, 133) en octal.** Es el mismo de Wi-Fi (IEEE 802.11a/g).
  - Por cada bit de información salen 2 bits codificados.
  - Se añaden 6 bits de cola a cero para cerrar el trellis en el estado 0.
  - Paquete codificado = 2 · (2200 + 6) = **4412 bits**.
- **Entrelazado:** una permutación aleatoria fija (semilla 1234), solo cuando hay código. Reparte por el paquete los errores que llegan en ráfaga, por ejemplo cuando una subportadora cae en un desvanecimiento. El decodificador ve errores sueltos, que corrige mucho mejor.
- **Viterbi de decisión suave:** usa el valor real recibido (z) en lugar de decidir antes 0 o 1. Busca en el trellis de 64 estados el camino con mayor métrica. Decidir en suave da unos 2 dB más que decidir en duro (dato de la teoría; no se ha medido aquí).

**Cómo se comparan las curvas con y sin código.** Se usa Eb/N0 por **bit de información**: con código, cada símbolo lleva la mitad de energía útil (Es/N0 = Eb/N0 · k · Rc, en `ebn0_to_n0`). Así la comparación es justa: el código "paga" su redundancia.

---

## 7. Modulación y OFDM (`OFDMLink.transmit`)

1. **Modulación:**
   - BPSK: bit 0 → +1, bit 1 → −1. k = 1 bit por símbolo.
   - QPSK: un bit en la parte real y otro en la imaginaria, dividido entre √2. k = 2.
   - Con mapeo Gray, QPSK tiene la **misma BER por bit** que BPSK para el mismo Eb/N0.
2. **OFDM:**
   - Se agrupan 64 símbolos (uno por subportadora) y se hace una **IFFT de 64 puntos** (unitaria, ×√N).
   - Se añade un **prefijo cíclico de 16 muestras**: se copian las 16 últimas al principio.
   - Para qué sirve el CP:
     - Absorbe el eco del canal multitrayecto, siempre que el CP sea al menos tan largo como la dispersión del canal (4 caminos → 3 muestras ≤ 16).
     - Hace que la convolución con el canal sea **circular**. Así, en frecuencia, cada subportadora solo se multiplica por un número complejo: Y_k = H_k · X_k + ruido.
3. **Número de símbolos OFDM por paquete (BPSK):**
   - Sin código: 2200 / 64 → **35 símbolos** (se rellena con ceros).
   - Con código: 4412 / 64 → **69 símbolos**.

**Coste del CP.** Se transmiten 80 muestras para 64 útiles. Eso son 10·log10(64/80) = **0,97 dB** de energía que no se cobra en Eb/N0. Es la convención habitual y hay que declararla.

---

## 8. Canal y receptor

- **AWGN:** el canal solo suma ruido gaussiano complejo de varianza N0.
- **Rayleigh multitrayecto:**
  - **4 caminos** con perfil de potencia exponencial (decay 1,5).
  - Cada camino es una gaussiana compleja, de modo que su módulo sigue una distribución Rayleigh.
  - Se genera un **canal nuevo en cada símbolo OFDM** (desvanecimiento rápido, el peor caso).
  - Es selectivo en frecuencia: unas subportadoras salen bien y otras caen en un "valle".
- **Receptor:**
  1. Quita el CP y hace la FFT.
  2. Ecualiza con un coeficiente por subportadora: **z = Y · conj(H)**, que es combinación de máxima razón (MRC). Pondera cada subportadora por |H|², así que las que caen en un valle cuentan poco para el Viterbi.
  3. Con **CSI perfecta**: el receptor conoce H exacto. En un sistema real se estima con pilotos, y la estimación añade error. Hay que declararlo.

**Teoría con la que se valida (`validate_link.py`):**

| Caso | Fórmula de la BER |
|---|---|
| AWGN | Q(√(2·Eb/N0)) |
| Rayleigh | ½·(1 − √(γ/(1+γ))), con γ = Eb/N0 lineal |

La BER simulada sin código coincide con ambas (`results/validate_link.log`). Con esto se demuestra que el simulador está bien.

**Por qué Rayleigh es tan malo sin código.** En Rayleigh, la BER cae solo como 1/(4γ): 10 dB más de Eb/N0 reducen la BER unas 10 veces. En AWGN la caída es exponencial. Según la teoría:

| Eb/N0 en Rayleigh | BER teórica |
|---|---|
| 20 dB | 2,5·10⁻³ |
| 40 dB | 2,5·10⁻⁵ |

El código + entrelazado recupera **diversidad en frecuencia**: los bits de un mismo trozo de información acaban en subportadoras distintas, y no todas se desvanecen a la vez. Esa es la explicación de la teoría; en la simulación no se ha aislado.

---

## 9. La CNN 1D (`cnn.py`)

**Arquitectura** (entrada: 1 canal × 200 muestras):

| Capa | Salida | Parámetros |
|---|---|---|
| Conv1d(1→16, k=7) + BatchNorm + ReLU + MaxPool(2) | 16 × 100 | 128 + 32 |
| Conv1d(16→32, k=5) + BN + ReLU + MaxPool(2) | 32 × 50 | 2592 + 64 |
| Conv1d(32→64, k=3) + BN + ReLU + MaxPool(2) | 64 × 25 | 6208 + 128 |
| Flatten → Dropout(0,3) → Linear(1600→64) + ReLU | 64 | 102 464 |
| Dropout(0,3) → Linear(64→4) | 4 clases | 260 |
| **Total** | | **111 876** |

Con RR, los 5 rasgos pasan por Linear(5→16) + ReLU y se concatenan tras el Flatten. El total sube a **112 996** parámetros.

**Qué hace cada pieza:**
- **Convoluciones:** filtros que se aprenden. Detectan patrones locales: pendientes del QRS, la onda P, un QRS ancho…
- **BatchNorm:** normaliza las activaciones y estabiliza el entrenamiento.
- **ReLU:** la no linealidad.
- **MaxPool:** reduce a la mitad y da algo de invariancia a pequeños desplazamientos.
- **Dropout:** apaga neuronas al azar al entrenar, contra el sobreajuste.

**Entrenamiento (`train`):**
- **Entropía cruzada ponderada**, con peso por clase = total / (4 · n_clase). Hace falta porque DS1 tiene un 90 % de N: sin pesos, la red diría "N" siempre y acertaría el 90 %.
- **Adam** con lr = 1e-3, lotes de 256 y 15 épocas en la ejecución final.
- Se guarda el modelo de la época con **mejor macro-F1 de validación**, una forma de *early stopping*.
- `loss.backward()` calcula los gradientes por autograd y `opt.step()` actualiza los pesos (notebook de introducción a PyTorch).
- La red es pequeña a propósito, porque hay pocos latidos de las clases raras. Por la regla de Peduzzi, 942 latidos S / 200 variables = 4,7 < 10 (Tema 3).

---

## 10. Comparación con PCA + SVM

Se usa como referencia clásica para comprobar si la CNN aporta algo (Temas 3 y 6):
- Se reducen los 200 valores a **15 componentes principales (PCA)**, más los 5 RR si se usan.
- Encima va un **SVM de núcleo RBF** con C = 10 y pesos de clase equilibrados.
- Se entrena con un máximo de 2000 latidos por clase para que no tarde.

> **Resultado honesto:** con RR, la CNN y el SVM empatan (0,619 frente a 0,627). Sin RR, el SVM es mejor (0,507 frente a 0,462). **No digáis que la CNN es mejor.** Lo que sí podéis decir es que, con pocos datos y latidos tan cortos, un modelo clásico bien diseñado compite con una red, y que lo que más mejora el resultado es la **información de ritmo (RR)**, no el modelo.

---

## 11. Métricas

- **Macro-F1 (métrica principal):** se calcula el F1 de cada clase y se hace la media sin ponderar. Las clases raras (S, F) cuentan igual que N.
- **¿Por qué no la exactitud?** DS2 tiene un 89 % de latidos N. Un clasificador que siempre diga "N" sacaría un 89 % de exactitud y no detectaría ninguna arritmia.
- **Sensibilidad (recall) por clase:** de los latidos que son V, cuántos detecta.
- **PPV (precisión):** de los que dice que son V, cuántos lo son.
- **Exactitud equilibrada:** la media de las sensibilidades.
- **Matriz de confusión:** se guarda en `resultados.json`.
- **`--n_cap 3000`:** en test solo se usan 3000 de los 44245 latidos N, para ir más rápido. **No cambia la sensibilidad por clase**, pero **sí cambia el PPV y la exactitud**. Por eso esas dos métricas no se dan como finales.

---

## 12. El barrido del enlace y el umbral de fiabilidad (`run_experiment.py`)

**Proceso:**
1. **Referencia:** se clasifica DS2 cuantizado a 11 bits pero sin canal. Es el mejor resultado posible.
2. **Barrido:** para cada canal (AWGN, Rayleigh), cada caso (con y sin código) y cada Eb/N0:
   - Se transmiten los latidos por el enlace en bloques de 250 paquetes.
   - Se mide la BER.
   - Se reconstruyen los mV y se clasifica con la misma red, **ya entrenada sin canal**.
   - Se guardan el macro-F1, la matriz de confusión y la "SNR del ECG": la potencia de la señal entre la potencia del error introducido por el canal.
3. **Umbral de fiabilidad** (criterio propio, **no es una norma**): el menor Eb/N0 a partir del cual el macro-F1 se mantiene ≥ referencia − 0,02 en todos los puntos siguientes.

**Las 3 figuras que genera:**
- BER frente a Eb/N0, con la teoría superpuesta.
- Macro-F1 frente a Eb/N0.
- Macro-F1 frente a BER. Es la figura clave: muestra que lo que importa es la BER, venga del canal que venga.

---

## 13. Resultados de la pasada rápida (orientativos, 1 semilla)

| Caso (con RR) | Umbral (rejilla de 4 dB) | Lectura |
|---|---|---|
| AWGN sin código | 12 dB | A 8 dB, BER ≈ 2·10⁻⁴ y el F1 se queda justo fuera (−0,022) |
| AWGN con código | 4 dB | El código ahorra unos 8 dB |
| Rayleigh sin código | No se alcanza en 20 dB | BER 2,5·10⁻³ a 20 dB, F1 = 0,45 |
| Rayleigh con código | 8 dB | El código + entrelazado lo hace utilizable |

**Conclusión de la pasada rápida.** El diagnóstico aguanta igual que sin canal mientras la BER sea de 10⁻⁵ o menos, y se hunde (F1 ≈ 0,24) con una BER de alrededor de 10⁻².

---

## 14. Qué cambia en la ejecución final y por qué

| | Pasada rápida | Ejecución final |
|---|---|---|
| Semillas | 1 | **3** (0, 1, 2), para dar media ± desviación |
| Rejilla de Eb/N0 | cada 4 dB (0–20) | **cada 1 dB entre 2 y 10 dB, y más espaciada después, hasta 40 dB** (19 puntos) |
| Rango | hasta 20 dB | **hasta 40 dB**, porque Rayleigh sin código no llegaba al umbral |

Con la rejilla de 4 dB, el umbral solo se conoce con ±4 dB de error. Con una sola semilla, no se sabe si una diferencia de 0,01 es real o es ruido.

**Cómo se lanza:** `run_final.ps1` (Windows) o `run_final.sh` (Linux/macOS). Ver el README, apartado 6.

---

## 15. Supuestos y limitaciones que debéis decir vosotros

1. Posiciones de los picos R tomadas de las anotaciones, no del detector.
2. CSI perfecta y sincronización perfecta en el receptor.
3. Energía del CP no cobrada en Eb/N0 (0,97 dB).
4. Rasgos RR sin errores de canal y con un latido de retardo.
5. Una sola derivación (MLII), una base de datos pequeña y antigua (años 70-80) y registros de EE. UU. (60 Hz).
6. Clase F inestable: la F de entrenamiento viene casi toda del registro 208 y la de test del 213. Clase S de test dominada por el registro 232 (1382 de 1837 latidos).
7. Umbral de fiabilidad = criterio propio (tolerancia de 0,02), no una norma clínica.
8. Es un trabajo académico, **no un dispositivo médico**.
