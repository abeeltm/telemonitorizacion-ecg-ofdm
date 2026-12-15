# -*- coding: utf-8 -*-
"""Contenido de la guia (una sola fuente para Word y PDF). Matematica en ASCII."""
import json, re
import numpy as np
from linksim import ber_bpsk_awgn, ber_bpsk_rayleigh

B = []
def H1(t): B.append(dict(t="h1", x=t))
def H2(t): B.append(dict(t="h2", x=t))
def H3(t): B.append(dict(t="h3", x=t))
def P(t): B.append(dict(t="p", x=t))
def UL(items): B.append(dict(t="ul", x=items))
def OL(items): B.append(dict(t="ol", x=items))
def T(head, rows, w=None, small=False): B.append(dict(t="table", head=head, rows=rows, w=w, small=small))
def IMG(path, cm, cap): B.append(dict(t="img", p=path, cm=cm, cap=cap))
def CODE(x): B.append(dict(t="code", x=x))
def BOX(title, x, kind="info"): B.append(dict(t="box", title=title, x=x, kind=kind))
def PB(): B.append(dict(t="pb"))

# ======================================================================= PORTADA
B.append(dict(t="cover",
    title="Telemonitorización de ECG de extremo a extremo",
    sub="Guía completa del proyecto: de la señal del corazón a la fiabilidad del diagnóstico a través de un enlace OFDM",
    meta=["Asignatura: Inteligencia Artificial aplicada a Comunicaciones y Señales Biomédicas",
          "Equipo: Abel Tamsamani Molina y Alejandro Vargas Salvatierra",
          "Versión del 15 de diciembre de 2026 (con los resultados finales)"]))
PB()

# ======================================================================= 0
H1("0. Cómo leer esta guía")
P("Esta guía está escrita como si fuese vuestro profesor y quisiera que la hicierais tal cual: explica cada concepto desde cero, dice **qué hay que hacer, en qué orden y con qué programa**, y da el código ya escrito y probado. Su objetivo es doble: que el proyecto salga, y que en la defensa podáis demostrar que **entendéis lo que habéis hecho** (por eso incluye glosario, preguntas de defensa con respuesta razonada y un guion de presentación).")
P("Una regla de oro del proyecto: **no se inventa ningún dato**. Para que siempre sepáis de dónde sale cada afirmación, en toda la guía se usan estas etiquetas:")
T(["Etiqueta", "Significa", "Ejemplo"],
  [["[VERIFICADO]", "Dato de una fuente que consulté (se cita al final, sección 14).", "MIT-BIH tiene 48 registros, a 360 Hz y 11 bits."],
   ["[SIMULADO]", "Resultado de una simulación mía, reproducible con el código adjunto. No depende de datos clínicos.", "La BER simulada del enlace coincide con la teoría."],
   ["[DISEÑO]", "Decisión nuestra, razonable pero no obligatoria. Hay que justificarla en la defensa.", "Ventana de 200 muestras por latido."],
   ["[PENDIENTE]", "Resultado que no existe todavía. En esta versión ya no queda ninguno: todos los resultados están en la sección 10.", "-"]],
  w=[0.17, 0.45, 0.38])
BOX("Estado de los resultados (15 de diciembre de 2026)",
    "**El proyecto está terminado.** La **corrida final** con el MIT-BIH real (3 semillas, 19 valores de Eb/N0 entre 0 y 40 dB, carpeta `results/final`) está en la sección 10.2 y las **dos mejoras** (mitigación en el receptor y protección desigual de errores) en la 10.3. La **pasada rápida** (1 semilla, rejilla de 4 dB, sección 10.1) se conserva como orientativa: sirvió para preparar la corrida final, pero **las cifras que valen son las de 10.2 y 10.3**, que son también las de la memoria (`Memoria.ipynb`) y la presentación (`docs/presentacion/`). Importante: **los números del apartado 9.4 (prueba de humo) vienen de señal sintética y no son resultados**.", "warn")

H2("Resumen en diez líneas")
OL(["Vamos a simular un **telemonitor de ECG**: un dispositivo en el paciente que filtra la señal, detecta cada latido, lo digitaliza y lo envía por un enlace inalámbrico OFDM a un servidor, donde una red neuronal lo clasifica.",
    "La parte biomédica usa la base de datos **MIT-BIH Arrhythmia** (PhysioNet), el filtrado de línea base y red, un detector de QRS y una **CNN 1D** que clasifica cada latido en cuatro clases AAMI (N, S, V, F).",
    "La parte de comunicaciones simula un enlace **OFDM** (64 subportadoras, prefijo cíclico de 16) con canal **AWGN** y **Rayleigh multitrayecto**, con y sin **código convolucional** (K=7, tasa 1/2) decodificado con Viterbi.",
    "Se entrena la CNN con ECG limpio del conjunto DS1 y se prueba con DS2 (otros pacientes) **después de pasar por el enlace** a distintos Eb/N0.",
    "Se mide la BER del enlace y se relaciona con la calidad del diagnóstico (macro-F1, sensibilidad por clase, matriz de confusión).",
    "El resultado central es una curva **calidad del diagnóstico vs BER/Eb/N0** y un **umbral de fiabilidad**: a partir de qué calidad de canal el diagnóstico deja de ser fiable.",
    "Un latido ocupa 2200 bits (200 muestras x 11 bits): por eso incluso BER pequeñas lo estropean. A BER = 1e-4 ya hay un 20 % de latidos con algún bit erróneo (cálculo exacto en 7.3).",
    "Un bit del extremo alto (MSB) mal recibido vale 5 mV de error, unas cuatro o cinco veces el pico R del latido de ejemplo (~1.1 mV): hay que explicar cómo afecta y cómo se podría proteger.",
    "Se compara la CNN con un clasificador clásico (PCA + SVM) para conectar el proyecto con el temario (Temas 3 y 6). Como opción (`--rr`) se añaden 5 rasgos de intervalo RR, que mejoran sobre todo la clase S: en la corrida final su sensibilidad media pasa a 0.26, frente a 0.08 sin RR en la pasada rápida (sección 5.7).",
    "Todo lo que es decisión nuestra (umbrales, tamaños, supuestos del canal) se declara como tal: en la defensa vale más reconocer un supuesto que esconderlo."])
PB()

# ======================================================================= 1
H1("1. El proyecto en una página")
H2("1.1 Pregunta de investigación")
P("**¿A partir de qué calidad de canal (SNR / Eb/N0, BER) deja de ser fiable el diagnóstico automático de arritmias cuando el ECG viaja por un enlace OFDM, y cuánto desplaza ese umbral la codificación de canal?**")
P("Fijaos en que la pregunta tiene dos mitades que se tocan en un solo punto: el **bit**. La parte de comunicaciones decide cuántos bits llegan mal; la parte biomédica decide cuánto daño hace cada bit mal. Todo el proyecto consiste en medir esa conexión.")
H2("1.2 Esquema de bloques")
IMG("figs/fig_sistema.png", 16.5, "Figura 1. Cadena completa del sistema. Azul: procesado; verde: enlace OFDM; rojo: canal. Cada bloque se explica en las secciones 4 a 7.")
H2("1.3 Entregables y reparto propuesto")
T(["Bloque", "Qué contiene", "Quién lo lidera (propuesta [DISEÑO])"],
  [["A. Biomédica", "Lectura MIT-BIH, filtrado, detección QRS, segmentación, CNN, métricas, baseline PCA+SVM", "Persona 1"],
   ["B. Comunicaciones", "Cuantización, código convolucional, OFDM, canales AWGN/Rayleigh, BER, validación contra teoría", "Persona 2"],
   ["C. Experimento conjunto", "Barrido de Eb/N0, curvas, umbral de fiabilidad, análisis de errores, conclusiones", "Ambos"],
   ["D. Memoria y presentación", "Documento + diapositivas (guion en la sección 11) + defensa", "Ambos"]],
  w=[0.2, 0.55, 0.25])
P("Aunque lideréis bloques distintos, **los dos tenéis que poder explicar todo**: en la defensa suelen preguntar a cada uno por la parte del otro. Por eso la sección 12 mezcla preguntas de las dos mitades.")
H2("1.4 Dónde encaja con el temario de la asignatura")
P("Esta tabla relaciona el proyecto con el material que ya tenéis (Temas 1 a 6 y los notebooks). Sirve para decir en la defensa: \"esto lo hemos hecho porque en el Tema X se explica que...\".")
T(["Tema / notebook", "Idea del curso", "Dónde aparece en el proyecto"],
  [["Tema 2 y notebook de normalización", "Escalar con parámetros aprendidos solo en entrenamiento; estandarizar (z-score)", "z-score por latido en el receptor (4.5). Ojo al data leakage: la partición se hace por paciente."],
   ["Tema 3 (maldición de la dimensionalidad, Peduzzi)", "Más dimensiones exigen más datos: regla de 10 eventos por variable", "Cada latido es un punto en R^200. La clase S tiene 942 latidos en DS1: 942/200 = 4.7 eventos por variable, por debajo de 10 (5.4)."],
   ["Tema 3 (PCA, LDA)", "Reducir dimensión conservando la varianza; estandarizar antes de PCA", "Baseline PCA(15) + SVM; PCA para visualizar latidos (5.6)."],
   ["Tema 4 (validación)", "Test independiente, validación cruzada, métricas multiclase, matriz de confusión, test de permutación", "Partición por paciente DS1/DS2, macro-F1, recall por clase, test de permutación opcional (5.5, 8)."],
   ["Tema 5 (no supervisado)", "Agrupar sin etiquetas", "Opcional: agrupar latidos del mismo paciente (extensión, 13)."],
   ["Tema 6 (SVM)", "Margen máximo, kernel RBF, ensembles", "Baseline SVM-RBF frente a la CNN (5.6)."],
   ["Notebook Intro PyTorch", "Tensores, autograd, descenso de gradiente", "Es la base de lo que hace cnn.py al entrenar (5.3)."]],
  w=[0.24, 0.34, 0.42], small=True)
PB()

# ======================================================================= 2
H1("2. Fundamentos biomédicos: del corazón a la señal")
H2("2.1 Qué mide un electrocardiograma")
P("Cada latido empieza con un impulso eléctrico que recorre el corazón. El ECG registra, con electrodos en la piel, la **diferencia de potencial** que produce esa actividad eléctrica a lo largo del tiempo. Una derivación (lead) es un par de puntos de medida; en el MIT-BIH la señal principal es la **MLII** (derivación II modificada, con los electrodos puestos en el pecho).")
IMG("figs/fig_pqrst.png", 11, "Figura 2. Latido normal. Esquema ilustrativo generado por nosotros (no es un registro real); sirve para identificar las ondas.")
T(["Onda", "Qué representa (fisiología general)", "Por qué nos importa"],
  [["P", "Activación (despolarización) de las aurículas", "Su ausencia o forma rara orienta hacia latidos que no nacen en el nodo sinusal."],
   ["Complejo QRS", "Activación de los ventrículos; es lo más rápido y de mayor amplitud", "Es lo que detecta el detector de QRS; un QRS ancho suele indicar latido ventricular."],
   ["T", "Recuperación (repolarización) de los ventrículos", "Su forma/polaridad ayuda a distinguir clases."],
   ["Intervalo RR", "Tiempo entre dos picos R consecutivos", "Un latido prematuro llega antes de lo esperado (feature clásica; nuestra CNN solo ve la forma, ver 5.7)."]],
  w=[0.16, 0.4, 0.44])
H2("2.2 Qué es una arritmia y qué clases vamos a distinguir")
P("Una **arritmia** es un ritmo cardíaco anómalo. En vez de clasificar decenas de tipos de latido, la industria sigue la norma **ANSI/AAMI EC57** que agrupa los latidos en cinco clases [VERIFICADO: de Chazal et al. 2004; mapeo en la tabla de abajo]. Nosotros usamos cuatro (la quinta, Q, tiene solo 15 latidos en los registros que usamos y se descarta [DISEÑO]).")
T(["Clase AAMI", "Nombre", "Símbolos MIT-BIH incluidos [VERIFICADO]", "Idea intuitiva"],
  [["N", "Normal / no ectópico", "N, L, R, e, j", "Latido que nace en el nodo sinusal (incluye bloqueos de rama L y R, que AAMI agrupa aquí)."],
   ["S", "Ectópico supraventricular (SVEB)", "A, a, J, S", "Latido prematuro que nace por encima de los ventrículos (aurículas/unión)."],
   ["V", "Ectópico ventricular (VEB)", "V, E", "Latido que nace en el ventrículo: prematuro, QRS ancho y de forma rara."],
   ["F", "Fusión", "F", "Mezcla de un latido normal y uno ventricular."],
   ["Q (descartada)", "Desconocido / con marcapasos", "/, f, Q", "Latidos con marcapasos o inclasificables."]],
  w=[0.12, 0.2, 0.2, 0.48], small=True)
BOX("Por qué la clasificación AAMI importa para la clínica",
    "Los latidos V y S son los **ectópicos**: son los que un cardiólogo quiere que el sistema no se pierda (alta sensibilidad). Pero son pocos frente a los normales. Esto crea el problema central de las métricas: un clasificador que dijese siempre \"normal\" tendría una exactitud altísima y sería inútil. Lo cuantificamos en 3.4.", "info")
PB()

# ======================================================================= 3
H1("3. La base de datos MIT-BIH Arrhythmia")
H2("3.1 Qué es [VERIFICADO]")
UL(["**48 registros** de unos 30 minutos, de **47 sujetos**, grabados en el Beth Israel Hospital (Boston) entre 1975 y 1979, con **dos canales** por registro.",
    "Digitalizados a **360 muestras por segundo y canal**, con **11 bits de resolución sobre un rango de 10 mV** (de ahí viene nuestra cuantización a 11 bits).",
    "Unas **110 000 anotaciones** de latido, revisadas por al menos dos cardiólogos independientes y con las discrepancias resueltas por consenso.",
    "Dos grupos: **23 registros (100 a 124)** elegidos al azar de unas 4000 grabaciones Holter de 24 h, y **25 registros (200 a 234)** elegidos a propósito por contener arritmias raras pero importantes.",
    "Es de libre acceso en PhysioNet (licencia Open Data Commons Attribution v1.0) y fue el primer conjunto estándar disponible para evaluar detectores de arritmias.",
    "El canal superior es la **MLII** en la mayoría de registros; en 102 y 104 es V5, y el registro 114 tiene las señales intercambiadas (nuestro código elige el canal por nombre, no por posición)."])
H2("3.2 Cosas del registro que hay que conocer (y que caen en preguntas)")
T(["Característica [VERIFICADO]", "Consecuencia en nuestro proyecto"],
  [["Filtro analógico de 0.1 a 100 Hz antes de digitalizar", "La señal ya viene limitada en banda; aun así hay deriva de línea base de baja frecuencia."],
   ["Interferencia de red de **60 Hz** (EEUU), que en los registros digitalizados al doble de velocidad aparece en **30 Hz y múltiplos**", "El notch del preprocesado va a 60 Hz (a 30 Hz en esos registros: 112, 115 a 124, 205, 220, 223, 230 a 234). En España la red es de 50 Hz: si grabáis vuestro ECG, el notch va a 50."],
   ["Artefactos de baja frecuencia de la cinta (0.04 a 0.5 Hz aproximadamente)", "Justifican el filtro paso alto de 0.5 Hz."],
   ["Cuatro registros con marcapasos: **102, 104, 107, 217**", "Se excluyen (como en de Chazal et al.), quedan 44 registros."],
   ["Etiquetas de latido colocadas en el máximo local de la señal filtrada", "Podemos centrar la ventana en la anotación sin desplazamientos."]],
  w=[0.5, 0.5], small=True)
H2("3.3 Partición inter-paciente DS1 / DS2 (lo más importante del protocolo)")
P("Si se mezclan latidos de todos los pacientes y se reparten al azar entre entrenamiento y test, **el mismo paciente aparece en los dos lados** y el modelo puede aprender 'cómo es el latido de este señor' en vez de 'cómo es un latido ventricular'. Es **fuga de datos (data leakage)**, el error que el Tema 4 os enseña a evitar, y da cifras irreales. La norma AAMI recomienda evaluar en modo **inter-paciente**, es decir, con pacientes distintos en entrenamiento y test [VERIFICADO: arXiv 1810.04121].")
P("La partición estándar es la de de Chazal et al. (IEEE TBME 2004): los 44 registros sin marcapasos se dividen en dos grupos de 22 [VERIFICADO]:")
T(["Conjunto", "Registros"],
  [["DS1 (entrenamiento y validación)", "101, 106, 108, 109, 112, 114, 115, 116, 118, 119, 122, 124, 201, 203, 205, 207, 208, 209, 215, 220, 223, 230"],
   ["DS2 (test, nunca se toca para entrenar)", "100, 103, 105, 111, 113, 117, 121, 123, 200, 202, 210, 212, 213, 214, 219, 221, 222, 228, 231, 232, 233, 234"]],
  w=[0.3, 0.7], small=True)
P("Dentro de DS1 hay que separar además un subconjunto de **validación** (para elegir época de parada, hiperparámetros...). Se hace también **por paciente** (GroupShuffleSplit en el código) para no reintroducir la fuga.")
H2("3.4 Cuántos latidos hay de cada clase [VERIFICADO]")
T(["Conjunto", "N", "S", "V", "F", "Q", "Total"],
  [["DS1", "45 868", "942", "3 787", "415", "8", "51 020"],
   ["DS2", "44 258", "1 837", "3 221", "388", "7", "49 711"]],
  w=[0.16, 0.14, 0.14, 0.14, 0.14, 0.12, 0.16])
P("Fuente: tabla 1 de un artículo de BioMedical Engineering Online (2014) que aplica la partición de de Chazal. Los recuentos dependen de cómo cada trabajo trate las anotaciones, así que **vuestro script imprimirá sus propios recuentos: contrastadlos con esta tabla y explicad cualquier diferencia pequeña** (por ejemplo, latidos del borde del registro que no caben en la ventana).")
BOX("Por qué NO basta con la exactitud (accuracy)",
    "En DS2, los latidos N son 44 258 de 49 711, es decir un **89.03 %** [cálculo sobre cifras verificadas]. Un clasificador que respondiese 'normal' a todo tendría un 89.03 % de exactitud y sensibilidad **cero** para S, V y F. Por eso el proyecto reporta **sensibilidad (recall) por clase, macro-F1 y matriz de confusión**, y usa pesos de clase al entrenar.", "warn")
PB()

# ======================================================================= 4
H1("4. Preprocesado de la señal ECG")
P("Objetivo: que la señal que llega al clasificador (y al enlace) contenga solo lo que importa para decidir el tipo de latido. Los pasos están en `ecgproc.py`. Este es el orden [DISEÑO]: filtrar, detectar los QRS, recortar una ventana por latido, cuantizar, transmitir, y solo en el receptor normalizar.")
IMG("figs/fig_preproc.png", 16.5, "Figura 3. Ilustración con una señal SINTÉTICA a la que se añadió deriva de línea base (0.25 Hz), interferencia de 60 Hz y ruido. A la derecha, la densidad espectral de potencia antes y después. No son datos clínicos.")
H2("4.1 Eliminar la línea base (deriva)")
P("La **línea base** es la oscilación lenta (respiración, movimiento del electrodo, artefactos de la cinta) sobre la que 'flota' el ECG. Es de muy baja frecuencia, así que se elimina con un **filtro paso alto**: nosotros usamos un Butterworth de orden 2 con frecuencia de corte de 0.5 Hz [DISEÑO; es un valor habitual y queda por encima de los artefactos de cinta de 0.04 a 0.5 Hz del MIT-BIH].")
H2("4.2 Eliminar la interferencia de red")
P("La red eléctrica induce un tono puro en la señal (60 Hz en el MIT-BIH, 50 Hz en España). Se elimina con un **filtro notch** (rechaza-banda muy estrecho): `iirnotch` con Q = 30, lo que da un ancho de unos 2 Hz alrededor de 60 Hz [DISEÑO]. En los registros digitalizados a doble velocidad el tono está en 30 Hz [VERIFICADO], y el código lo tiene en cuenta.")
BOX("Filtrado de fase cero vs causal (pregunta típica)",
    "Con `sosfiltfilt` se filtra hacia delante y hacia atrás: **fase cero**, sin retardo ni deformación de fase, válido para análisis offline como el nuestro. Un dispositivo real en tiempo real solo puede usar filtros **causales** (`sosfilt`), que introducen retardo de fase. El código admite `causal=True`; usarlo es una extensión interesante.", "info")
H2("4.3 Detectar los complejos QRS (algoritmo de Pan-Tompkins)")
P("Para que el dispositivo pueda enviar 'un latido por paquete' necesita saber dónde está cada latido. El algoritmo clásico es el de **Pan y Tompkins (1985)** [VERIFICADO]: ")
OL(["**Paso banda 5 a 15 Hz**: se queda con la energía típica del QRS y reduce la de las ondas P y T, el ruido muscular y la deriva (banda recomendada en el artículo).",
    "**Derivada**: resalta las pendientes rápidas, que son las del QRS.",
    "**Elevar al cuadrado**: hace todo positivo y exagera las amplitudes grandes.",
    "**Integración en ventana móvil de unos 150 ms**: convierte cada QRS en un 'bulto' suave.",
    "**Umbral adaptativo**: se decide qué bultos son latidos y cuáles ruido, ajustando el umbral a lo largo del tiempo."])
P("Pan y Tompkins comunicaron un 99.3 % de QRS detectados en su evaluación [VERIFICADO, vía Wikipedia/artículo]. **Nuestra versión (`detect_qrs`) es una implementación didáctica simplificada**: umbral por percentil en ventanas de 10 s. Para el experimento principal usamos las posiciones de las anotaciones del MIT-BIH (práctica estándar para aislar el efecto del clasificador), y el detector propio se usa para (a) evaluar su sensibilidad y PPV frente a las anotaciones con `match_detections` y (b) la opción `use_detector=True`. Si el detector propio os da peores números de los esperados, alternativas robustas: `wfdb.processing.xqrs_detect` o `neurokit2`.")
H2("4.4 Segmentar: una ventana por latido")
P("Para cada pico R se recorta una ventana de **90 muestras antes y 110 después** (200 muestras = 0.556 s a 360 Hz) [DISEÑO]. Incluye la onda P (que suele estar unos 150 ms antes del R), el QRS y parte de la T. Es una decisión vuestra: ventanas mayores contienen más información pero más bits por paquete.")
H2("4.5 Normalizar: z-score por latido (y en el receptor)")
P("Antes de entrar en la CNN, cada latido se normaliza a media 0 y desviación típica 1 (`zscore` en `cnn.py`). Es la estandarización del Tema 2 aplicada a **cada ventana**. Dos motivos: (1) quita diferencias de amplitud entre pacientes y electrodos; (2) estabiliza el entrenamiento. Se hace **en el receptor, después de decodificar** [DISEÑO], porque así el dispositivo envía los mV sin más cálculo. Esto tiene una consecuencia fina que veremos en 7.4: un solo bit erróneo de gran peso puede dominar la desviación típica y aplastar el resto del latido.")
BOX("Pregunta típica del curso: ¿por qué en PCA se estandariza y aquí PCA solo centra?",
    "El Tema 3 manda estandarizar (z-score) las variables antes de PCA cuando tienen **unidades y escalas distintas** (edad, presión, peso...). Aquí las 200 variables son la misma magnitud (mV) en instantes distintos: estandarizar cada muestra por separado amplificaría el ruido de las zonas planas. Por eso se normaliza el **latido completo** (z-score por ventana) y PCA solo centra los datos, como en las eigenfaces.", "info")
PB()

# ======================================================================= 5
H1("5. Clasificación de latidos con una CNN 1D")
H2("5.1 Idea nuclear")
P("Una **red neuronal convolucional 1D** desliza pequeños filtros aprendibles a lo largo de la señal buscando patrones locales (una subida brusca, un QRS ancho, una T invertida) y los combina capa a capa hasta decidir la clase. Evita diseñar a mano las características (ingeniería de características del Tema 3): la red **las aprende**.")
H2("5.2 Piezas de la red, una por una")
T(["Pieza", "Qué hace", "Intuición / fórmula"],
  [["Convolución 1D", "Un filtro de k pesos w se desliza por la señal: y[t] = sum_k w[k]*x[t+k] + b", "Cada filtro es un 'detector de forma'. Pesos compartidos en todo el tiempo: pocos parámetros y detecta el patrón sea cual sea su posición."],
   ["Batch Normalization (BN)", "Normaliza las activaciones por lotes y las reescala con dos parámetros aprendidos", "Estabiliza y acelera el entrenamiento."],
   ["ReLU", "f(z) = max(0, z)", "No linealidad simple; sin ella apilar capas sería solo una convolución."],
   ["MaxPool 2", "Se queda con el máximo de cada par de valores", "Reduce a la mitad la longitud y da tolerancia a pequeños desplazamientos."],
   ["Dropout", "Apaga al azar una fracción de neuronas al entrenar (p = 0.3)", "Reduce el sobreajuste (overfitting)."],
   ["Capa lineal + softmax", "Combina todo en 4 números y los convierte en probabilidades", "softmax(z_c) = exp(z_c) / sum_j exp(z_j)"]],
  w=[0.2, 0.4, 0.4], small=True)
IMG("figs/fig_cnn.png", 16.5, "Figura 4. Arquitectura usada en cnn.py [DISEÑO]. Las dimensiones salen de aplicar tres bloques con MaxPool 2: 200 -> 100 -> 50 -> 25 muestras.")
T(["Capa", "Parámetros", "Cuenta"],
  [["Conv1 (1->16, k=7)", "128", "1*16*7 + 16"], ["BN1", "32", "2*16"], ["Conv2 (16->32, k=5)", "2 592", "16*32*5 + 32"], ["BN2", "64", "2*32"],
   ["Conv3 (32->64, k=3)", "6 208", "32*64*3 + 64"], ["BN3", "128", "2*64"], ["Lineal 1600->64", "102 464", "1600*64 + 64"], ["Lineal 64->4", "260", "64*4 + 4"],
   ["TOTAL", "111 876", "coincide con el recuento de PyTorch"]],
  w=[0.35, 0.2, 0.45], small=True)
P("Son unos 112 mil parámetros [SIMULADO: contados con PyTorch sobre nuestro modelo]. Es una red pequeña a propósito: más parámetros no ayudan con tan pocos latidos de las clases raras.")
H2("5.3 Cómo se entrena (y qué relación tiene con el notebook de PyTorch)")
UL(["**Pérdida**: entropía cruzada ponderada, L = - sum_c w_c * y_c * log(p_c), con w_c = N / (4*n_c) (más peso a las clases con pocos latidos) [DISEÑO].",
    "**Optimizador**: Adam, tasa de aprendizaje 1e-3, lotes de 256, hasta 25 épocas [DISEÑO].",
    "**Selección de modelo**: nos quedamos con la época de mayor macro-F1 en validación (parada temprana), evitando sobreajuste al entrenamiento.",
    "**Autograd**: lo que vimos en el notebook de PyTorch (calcular gradientes y dar un paso de descenso) es exactamente lo que hacen `loss.backward()` y `opt.step()`.",
    "**Datos de entrenamiento**: latidos de DS1 cuantizados a 11 bits (como los que viajarán por el enlace) pero **sin errores de canal** [DISEÑO]. Entrenar con canal ruidoso es una extensión (13)."])
H2("5.4 Métricas (Tema 4: métricas multiclase)")
T(["Métrica", "Fórmula", "Qué responde"],
  [["Exactitud", "(aciertos) / (total)", "Engañosa con clases desbalanceadas (ver 3.4)."],
   ["Sensibilidad (recall) de la clase c", "TP_c / (TP_c + FN_c)", "De los latidos de clase c, cuántos detecto. Es la que más importa clínicamente para S y V."],
   ["Precisión (PPV) de la clase c", "TP_c / (TP_c + FP_c)", "De los que digo que son c, cuántos lo son."],
   ["F1 de la clase c", "2 * PPV * recall / (PPV + recall)", "Media armónica de las dos anteriores."],
   ["macro-F1", "media simple del F1 de las 4 clases", "Todas las clases pesan igual: nuestra métrica principal [DISEÑO]."],
   ["Exactitud balanceada", "media simple de los recalls", "Insensible a cuántos N haya en test."]],
  w=[0.25, 0.3, 0.45], small=True)
P("La **matriz de confusión** (filas = clase real, columnas = clase predicha) dice no solo cuántos errores hay sino **cuáles**: por ejemplo, si los S se confunden con N (esperable: su forma es muy parecida).")
BOX("Cuidado si submuestreáis los N en el test",
    "El script permite `--n_cap` para ir rápido (reduce solo los latidos N de DS2). La **sensibilidad por clase y la exactitud balanceada no cambian**, pero la **precisión (PPV) y la exactitud global sí**, porque dependen de cuántos N hay. El script lo avisa al ejecutarse. Para los números finales de la memoria, ejecutad sin `--n_cap`.", "warn")
H2("5.5 Comprobaciones de cordura que impresionan en la defensa")
UL(["**Test de permutación (Tema 4)**: barajad las etiquetas de entrenamiento y reentrenad; el resultado debe caer al nivel del azar. Si no, hay fuga de información.",
    "**Curva de aprendizaje (Tema 4)**: entrenad con 10 %, 25 %, 50 %, 100 % de DS1 y mirad si el macro-F1 en validación sigue subiendo (¿faltan datos?).",
    "**Línea base trivial**: un clasificador que siempre dice N. Vuestro modelo tiene que batirlo claramente en macro-F1 (no en exactitud)."])
H2("5.6 Baseline clásico: PCA + SVM (conexión con los Temas 3 y 6)")
P("Con `--also_svm` el experimento entrena además un **PCA a 15 componentes + SVM con kernel RBF** (pesos de clase balanceados, entrenado con un máximo de 2000 latidos por clase para que sea rápido [DISEÑO]) y lo evalúa sobre **exactamente las mismas señales recibidas** que la CNN. Así la comparación es justa y permite responder: ¿la CNN es más o menos robusta al canal que un método clásico? **Resultado (sección 10.2): sin canal rinden igual, pero el PCA+SVM se degrada menos con el canal.** El script imprime la varianza explicada por los 15 componentes (en la prueba con señal sintética salió 0.96, valor sin significado clínico).")
H2("5.7 Qué literatura conviene citar [VERIFICADO]")
UL(["**de Chazal, O'Dwyer, Reilly (2004), IEEE TBME 51(7):1196-1206.** Origen de la partición DS1/DS2 y de la clasificación AAMI con 44 registros. Para la clase SVEB comunican, en su segundo conjunto, sensibilidad 75.9 %, valor predictivo positivo 38.5 % y tasa de falsos positivos 4.7 %. Muestra que **la clase S es difícil** incluso con rasgos diseñados a mano y datos RR.",
    "**Kiranyaz, Ince, Gabbouj (2016), IEEE TBME, DOI 10.1109/TBME.2015.2468589.** CNN 1D adaptativa y específica por paciente para clasificación y monitorización ECG en tiempo real; fusiona extracción de características y clasificación en una sola red.",
    "Trabajos recientes con CNN 1D en MIT-BIH comunican exactitudes cercanas al 99 %. **Cuidado al comparar**: esas cifras dependen mucho del protocolo (mezclar pacientes o no) y de la métrica; con latidos de pacientes mezclados y exactitud global se obtienen números mucho mejores que con DS1/DS2 y macro-F1. En la defensa explicad por qué vuestros números pueden ser menores y por qué son los honestos."])
BOX("Limitación importante de nuestro clasificador (y cómo se mide)",
    "Sin RR, la CNN solo ve la **forma del latido** (200 muestras) y no los intervalos RR (distancia al latido anterior y siguiente), que son las características que más ayudan a distinguir S de N porque estos latidos llegan antes de lo esperado. En la pasada rápida **sin RR** la sensibilidad de S fue 0.08 y la del registro 232 (1382 latidos S, el 75 % de los S de DS2) fue 0.00. Con la opción `--rr` (5 rasgos: RR previo, RR siguiente, sus cocientes con la media local de 10 latidos y esa media) el macro-F1 de referencia pasó de 0.462 a 0.619 y la sensibilidad de S de 0.08 a 0.53 [SIMULADO sobre MIT-BIH real; 1 semilla]. En la **corrida final** (3 semillas, con RR) la referencia es más baja y variable: macro-F1 0.525 ± 0.043 y sensibilidad de S entre 0.21 y 0.31 (sección 10.2). **Supuesto [DISEÑO]**: los RR se calculan con los instantes de llegada de los paquetes y **no viajan por el enlace**, así que se suponen sin errores (un `post-RR` exige esperar al latido siguiente: es análisis offline).", "info")
PB()

# ======================================================================= 6
H1("6. La parte de comunicaciones: el enlace OFDM")
P("Aquí está el simulador (`linksim.py`). Lo explicamos en el orden en que viaja un paquete (= un latido de 2200 bits).")
H2("6.1 Digitalización: de mV a bits")
P("Cada muestra se cuantiza a **11 bits** en el rango de -5 a +5 mV: **2048 niveles de 4.88 microvoltios** (10 mV / 2048) [VERIFICADO el formato 11 bits sobre 10 mV del MIT-BIH; la elección del rango centrado en 0 tras filtrar es [DISEÑO]]. Los bits van en binario natural, **MSB primero**. El error máximo de cuantización es medio nivel, 2.44 microvoltios [SIMULADO: comprobado en el código].")
H2("6.2 Codificación de canal (opcional): código convolucional K=7, tasa 1/2")
P("La **codificación de canal** añade redundancia controlada para que el receptor pueda detectar y corregir errores. Usamos el código convolucional clásico de **longitud de restricción K = 7, tasa 1/2 y generadores (171, 133) en octal**, el código estándar en OFDM tipo Wi-Fi 802.11 [VERIFICADO: aparece con K=7 y generadores (171,133) en las fuentes de OFDM consultadas, sección 14]:")
UL(["**Tasa 1/2**: por cada bit de información salen 2 bits codificados. Cuesta el doble de ancho de banda/tiempo a cambio de fiabilidad.",
    "**K = 7**: cada salida depende del bit actual y los 6 anteriores; el codificador tiene 2^6 = 64 estados.",
    "**Generadores 171 y 133 (octal)**: dos polinomios que dicen qué bits pasados se suman (XOR) para dar cada salida.",
    "Se añaden **6 bits de cola a cero** para que el codificador termine en el estado 0 (pérdida despreciable: 6 de 2206).",
    "**Decodificación de Viterbi de decisión suave**: busca el camino más probable por el diagrama de estados usando los valores reales recibidos (no solo 0/1). Es la decodificación de máxima verosimilitud para este código."])
H2("6.3 Entrelazado")
P("En un canal con desvanecimiento, los errores llegan en **ráfagas** (cuando una subportadora cae en un 'agujero'). Un código convolucional corrige mal las ráfagas pero bien los errores sueltos. El **entrelazador** (permutación pseudoaleatoria fija de los bits del paquete) reparte la ráfaga en bits separados tras desentrelazar. Solo se usa con codificación [DISEÑO].")
H2("6.4 Modulación: BPSK y QPSK")
P("Cada bit (BPSK) o par de bits (QPSK) se convierte en un **símbolo complejo**. BPSK: bit 0 -> +1, bit 1 -> -1. QPSK con mapeo Gray: dos bits en parte real e imaginaria, normalizado a energía de símbolo Es = 1. Para el mismo Eb/N0, BPSK y QPSK (Gray) tienen la misma BER; QPSK transmite el doble de bits por símbolo [validado en 10].")
H2("6.5 OFDM: por qué y cómo")
P("En un canal inalámbrico la señal llega por varios caminos (rebotes) con retardos distintos. Si se transmite un símbolo muy corto y rápido, los ecos se solapan con el siguiente (**interferencia entre símbolos**, ISI) y hay que ecualizar de forma compleja. **OFDM** reparte los datos en muchas **subportadoras** lentas y ortogonales (aquí 64): cada símbolo es largo comparado con la dispersión de retardo y cada subportadora ve un canal casi plano, que se corrige con **un solo coeficiente complejo por subportadora**.")
UL(["**IFFT de 64 puntos**: convierte los 64 símbolos de frecuencia en 64 muestras en el tiempo. Ese es el 'modulador' OFDM; la FFT del receptor lo deshace.",
    "**Prefijo cíclico (CP) de 16 muestras**: copia de las 16 últimas muestras del símbolo puesta delante. Absorbe los ecos (si el canal dura menos que el CP, no hay ISI) y hace que la convolución lineal del canal parezca circular, lo que convierte el canal en una simple multiplicación por H_k en cada subportadora.",
    "Resultado en frecuencia: **Y_k = H_k * X_k + W_k**, con H_k la respuesta del canal en la subportadora k y W_k ruido."])
IMG("figs/fig_ofdm.png", 16.5, "Figura 5. Izquierda: estructura temporal de un símbolo (CP de 16 + 64 muestras = 80). Derecha: respuesta en frecuencia |H_k| de tres realizaciones del canal Rayleigh de 4 caminos del simulador: hay subportadoras buenas y malas (selectividad en frecuencia).")
H2("6.6 Los dos canales")
T(["Canal", "Modelo", "Cuándo es realista"],
  [["AWGN", "Solo se suma ruido blanco gaussiano; H_k = 1", "Enlace con visión directa y sin multitrayecto; referencia 'ideal'."],
   ["Rayleigh multitrayecto", "4 caminos complejos gaussianos con perfil de potencia exponencial (energía total normalizada a 1). Una realización independiente por símbolo OFDM [DISEÑO]. Desvanecimiento Rayleigh: sin camino directo dominante.", "Interiores o entornos urbanos sin visión directa (paciente en casa o en movimiento)."]],
  w=[0.18, 0.5, 0.32], small=True)
H2("6.7 Receptor y supuestos")
P("En el receptor se quita el CP, se hace la FFT y se **ecualiza**: como Y_k = H_k X_k + W_k, se multiplica por conj(H_k), lo que equivale a la combinación de máxima razón (pondera cada subportadora por |H_k|^2, así las subportadoras buenas pesan más que las malas). Sin codificación se decide el bit por el signo; con codificación esos valores reales entran en el Viterbi.")
BOX("Supuestos declarados del simulador [DISEÑO] (cada uno es una pregunta de defensa)",
    "(1) **CSI perfecta**: el receptor conoce H_k exactamente (en la práctica se estima con símbolos piloto: extensión). (2) El canal es **independiente en cada símbolo OFDM** (desvanecimiento rápido; en un canal lento sería por paquete). (3) La energía del prefijo cíclico **no se cobra** en Eb/N0, convención habitual (cobrarla costaría 10*log10(80/64) = 0.97 dB). (4) Sincronización perfecta. (5) Los 64 subportadores llevan datos (sin pilotos ni bandas de guarda). (6) Eb/N0 se define sobre bits de información, ignorando los 6 bits de cola y el relleno.", "warn")
H2("6.8 SNR, Es/N0 y Eb/N0: cuál usar y cómo se convierten")
T(["Magnitud", "Definición", "Para qué"],
  [["SNR (Es/N0)", "Energía por símbolo / densidad de potencia de ruido", "Lo que mide el receptor en el canal."],
   ["Eb/N0", "Energía por bit de información / densidad de ruido", "Permite comparar con y sin codificación y con distintas modulaciones en igualdad de condiciones."],
   ["Conversión", "Es/N0 = Eb/N0 * k * Rc  (en dB: Es/N0 = Eb/N0 + 10*log10(k*Rc))", "k = bits por símbolo (BPSK 1, QPSK 2); Rc = tasa del código (1/2 con codificación, 1 sin ella)."]],
  w=[0.18, 0.47, 0.35], small=True)
P("En el simulador Es = 1, así que N0 = 1 / (Es/N0). Os recomiendo **usar Eb/N0 en el eje horizontal** (es lo justo para comparar codificado frente a no codificado) y decir en la memoria cómo se convierte a SNR del canal.")
H2("6.9 Teoría de BER que debéis saber")
T(["Caso (BPSK coherente)", "BER teórica", "Comentario"],
  [["AWGN", "Pb = Q( sqrt(2*Eb/N0) )", "Cae muy deprisa (exponencialmente) con Eb/N0. Q(x) es la cola de la gaussiana: Q(x) = 0.5*erfc(x/sqrt(2))."],
   ["Rayleigh (llano), media sobre el desvanecimiento", "Pb = 0.5 * ( 1 - sqrt( g/(1+g) ) ), con g = Eb/N0 medio en lineal", "Cae solo como 1/(4g): decenas de dB más de potencia para la misma BER que en AWGN. Es el precio del desvanecimiento."]],
  w=[0.25, 0.4, 0.35], small=True)
P("Esa fórmula de Rayleigh vale también para cada subportadora de OFDM con ecualización perfecta, porque cada una ve un coeficiente complejo gaussiano [SIMULADO: lo comprobamos en la sección 10].")
PB()

# ======================================================================= 7
H1("7. El puente: de los bits al diagnóstico")
H2("7.1 Qué viaja y cuánto pesa")
P("Cada latido se envía como un paquete independiente de **200 muestras x 11 bits = 2200 bits** [DISEÑO]. Con codificación se transmiten 2 x (2200 + 6) = 4412 bits, que con BPSK ocupan 69 símbolos OFDM de 64 subportadoras. Sin codificación, 2200 bits son 35 símbolos OFDM (se rellena el último).")
H2("7.2 No todos los bits pesan igual")
P("En binario natural, el bit más significativo (MSB) vale 5 mV y el menos significativo 4.88 microvoltios. Un error en el MSB desplaza esa muestra 5 mV, **unas cuatro o cinco veces el pico R del latido ilustrativo** (~1.1 mV), mientras que un error en el LSB es invisible.")
IMG("figs/fig_bits.png", 16.5, "Figura 6. Izquierda: error (en mV, escala logarítmica) que produce el fallo de cada bit. Centro: un solo bit erróneo en una muestra de un latido SINTÉTICO. Derecha: el mismo latido tras el z-score del receptor; el pico erróneo de 5 mV domina la desviación típica y aplasta el latido real (el pico R baja de unos 4.7 a unos 2.4). Ilustración con señal sintética.")
H2("7.3 Cuántos latidos se estropean para una BER dada (cálculo exacto)")
P("Si cada bit falla de forma independiente con probabilidad BER, la probabilidad de que un paquete de n = 2200 bits tenga **al menos un error** es 1 - (1 - BER)^2200. Esto responde por qué las curvas de calidad del diagnóstico caen en BER que parecen minúsculas:")
rows = []
for b in (1e-6, 1e-5, 1e-4, 1e-3, 1e-2):
    rows.append([f"{b:.0e}", f"{(1-(1-b)**2200)*100:.2f} %", f"{2200*b:.3f}"])
T(["BER", "P(latido con al menos 1 bit erróneo)", "Errores medios por latido"], rows, w=[0.2, 0.5, 0.3])
IMG("figs/fig_pbeat.png", 9.5, "Figura 7. Probabilidad de que un latido de 2200 bits llegue con algún bit erróneo en función de la BER (cálculo, no simulación).")
P("Pero **tener un bit erróneo no implica clasificar mal**: si cae en un bit de poco peso no pasa nada, y si cae en uno de mucho peso sí. Medir esa relación es justo el experimento.")
H2("7.4 Hipótesis a contrastar (NO son resultados)")
OL(["**H1**: la codificación convolucional desplaza el umbral de fiabilidad varios dB hacia Eb/N0 más bajos, tanto en AWGN como en Rayleigh.",
    "**H2**: en Rayleigh sin codificar, la BER decae tan despacio con Eb/N0 que el diagnóstico no se vuelve fiable en el rango simulado, o solo a Eb/N0 muy altos.",
    "**H3**: la curva calidad-vs-BER tiene forma de **acantilado** (cae de golpe en un rango estrecho de BER) porque cada paquete tiene 2200 bits y los errores en bits altos son muy destructivos.",
    "**H4**: el z-score en el receptor empeora el efecto de un MSB erróneo (Figura 6); un filtro de mediana o el recorte de valores fuera de rango en el receptor podría mitigarlo.",
    "**H5**: la CNN y el PCA+SVM degradan de forma distinta; no sabemos cuál es más robusta."])
P("**Resultado con la corrida final y las mejoras [SIMULADO sobre MIT-BIH real, 3 semillas]** (detalle en 10.2 y 10.3):")
UL(["**H1 apoyada**: el código baja el umbral de 8 a 3 dB en AWGN (-5 dB) y de 29.3 a 6 dB en Rayleigh (unos -23 dB).",
    "**H2 apoyada**: en Rayleigh sin código el umbral está en 29.3 dB (32, 28 y 28 dB según la semilla).",
    "**H3 consistente**: el macro-F1 es igual que sin canal hasta BER del orden de 1e-5 y cae en el intervalo de 1e-4 a 1e-2; el 56 % de la caída total ocurre entre dos intervalos de una década de BER.",
    "**H4 apoyada**: sin código, la mitigación en el receptor baja el umbral de 8 a 4.7 dB en AWGN y de 30.7 a 14.7 dB en Rayleigh.",
    "**H5**: sin canal la CNN y el PCA+SVM rinden igual, pero **el PCA+SVM se degrada menos** con el canal (umbral más bajo en los cuatro casos)."])
P("Estas hipótesis se escriben **antes** de ver los resultados. Cuando tengáis los datos, decid con claridad cuáles se confirman y cuáles no: refutar una hipótesis es un resultado perfectamente válido.")
PB()

# ======================================================================= 8
H1("8. Diseño del experimento")
H2("8.1 Factores y variables")
T(["Elemento", "Valores [DISEÑO]"],
  [["Canal", "AWGN, Rayleigh multitrayecto (4 caminos)"],
   ["Codificación", "Sin codificar; convolucional K=7 tasa 1/2 con Viterbi suave"],
   ["Modulación", "BPSK (principal); QPSK (comprobación; misma BER para el mismo Eb/N0)"],
   ["Eb/N0", "0 a 20 dB en pasos de 2 dB (ampliar o afinar donde esté el acantilado)"],
   ["Clasificadores", "CNN 1D (principal) y PCA(15)+SVM-RBF (baseline)"],
   ["Datos", "Entrenamiento y validación: DS1 (por paciente). Test: DS2, nunca usado para decidir nada"],
   ["Repeticiones", "Mínimo 3 semillas (`--seed`) para dar media y desviación; cambia el entrenamiento y las realizaciones de ruido/canal"]],
  w=[0.2, 0.8], small=True)
H2("8.2 Qué se mide en cada punto")
UL(["**BER** medida a la salida del receptor (tras decodificar), sobre todos los bits de información transmitidos.",
    "**SNR de la señal ECG** reconstruida: 10*log10( energía de la señal / energía del error ) frente a la señal cuantizada sin canal. Es un cociente del mismo tipo que el PSNR del notebook de compresión de imágenes del Tema 3 (el PSNR usa el valor pico en vez de la energía): mide cuánto se ha deteriorado la señal.",
    "**macro-F1, exactitud balanceada, sensibilidad por clase, matriz de confusión** del clasificador sobre los latidos recibidos.",
    "**Referencia sin canal**: mismo test pero solo con cuantización a 11 bits (BER = 0). Es el máximo alcanzable y la línea contra la que se mide la degradación."])
H2("8.3 Definición del umbral de fiabilidad")
P("No existe un umbral normativo que yo pueda citar para 'diagnóstico fiable'. **Es una decisión de diseño que tenéis que definir y justificar**. La definición implementada es: *el menor Eb/N0 a partir del cual el macro-F1 se mantiene a menos de `tol` de la referencia sin canal* (por defecto tol = 0.02, parámetro `--tol`). Recomendaciones:")
UL(["Mostrad la **sensibilidad a la elección**: repetid con tol = 0.01, 0.02 y 0.05 y comprobad si cambia mucho el umbral. Si el curva es un acantilado (H3), cambiará poco, y eso es un hallazgo.",
    "Añadid un criterio **clínico** además del global: por ejemplo, que la sensibilidad de la clase V no caiga más de cierto valor respecto a la referencia. Justificad el valor (los V son los que no se puede perder un médico).",
    "Decid explícitamente que el umbral es **de simulación y no una recomendación clínica**."])
H2("8.4 Amenazas a la validez (hay que decirlas vosotros antes de que pregunten)")
UL(["MIT-BIH es pequeño (47 pacientes) y antiguo (1975-1979); los resultados no se generalizan sin más a otros dispositivos o poblaciones.",
    "Se usa **un solo canal** (MLII) y solo cuatro clases; la clase F tiene pocos latidos y su sensibilidad será muy ruidosa.",
    "El canal es simulado con supuestos favorables (CSI perfecta, sincronización perfecta, ver 6.7). El rendimiento real sería peor.",
    "La CNN se entrena sin errores de canal; entrenar con ellos podría mejorar la robustez (extensión).",
    "Un solo modelo por semilla; con pocas repeticiones, las diferencias pequeñas entre CNN y SVM pueden ser ruido. Dad desviaciones.",
    "**Esto no es un dispositivo médico ni una validación clínica.**"])
PB()

# ======================================================================= 9
H1("9. Guía paso a paso (lo práctico)")
P("Todo está en la carpeta `proyecto_ecg_ofdm` que acompaña a esta guía. Los comandos son para **Windows (PowerShell)**; en Linux/macOS cambia solo la activación del entorno.")
H2("9.1 Instalar lo necesario")
T(["Programa", "Para qué", "Enlace"],
  [["Python 3", "Lenguaje (usad una versión que PyTorch soporte; comprobadlo en la página de PyTorch)", "https://www.python.org/downloads/"],
   ["Visual Studio Code (opcional)", "Editor cómodo con terminal integrada", "https://code.visualstudio.com/"],
   ["PyTorch", "Red neuronal (la instalación por defecto con pip sirve; con CPU basta)", "https://pytorch.org/get-started/locally/"],
   ["wfdb (paquete Python)", "Leer los registros y anotaciones de PhysioNet", "https://wfdb.readthedocs.io/"],
   ["MIT-BIH Arrhythmia Database", "Los datos", "https://physionet.org/content/mitdb/1.0.0/"],
   ["Google Colab (alternativa sin instalar)", "Si vuestro PC es lento o no queréis instalar nada", "https://colab.research.google.com/"]],
  w=[0.28, 0.45, 0.27], small=True)
H2("9.2 Preparar el entorno")
CODE("cd C:\\IA.BIOMEDICA\\proyecto_ecg_ofdm\npython -m venv .venv\n.\\.venv\\Scripts\\Activate.ps1\npip install -r requirements.txt")
P("Si PowerShell bloquea la activación del entorno, ejecutad una vez `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` y repetid. Comprobad la instalación con `python -c \"import torch, wfdb, scipy; print('ok')\"`.")
H2("9.3 Comprobar que el simulador de enlace es correcto (no necesita datos)")
CODE("python validate_link.py")
P("Tarda del orden de un minuto en mi entorno [SIMULADO]. Genera `validacion_enlace.png` y `validate_link_results.npy`. Las curvas de BER sin codificar tienen que caer sobre la línea negra teórica. **Si no lo hacen, algo está mal y no sigáis.** Esta figura va a la memoria como validación del simulador.")
H2("9.4 Prueba de humo (código funcionando de punta a punta)")
CODE("python smoke_test.py")
P("Genera un ECG sintético con deriva y 60 Hz, lo filtra, detecta los QRS, escribe un registro WFDB falso y lo vuelve a leer. En mi ejecución detectó los 73 latidos sin falsos positivos y redujo el tono de 60 Hz en decenas de dB [SIMULADO, señal sintética]. Sirve solo para saber que vuestra instalación funciona.")
H2("9.5 Descargar el MIT-BIH")
CODE("python download_data.py")
P("Crea la carpeta `mitdb` con los 48 registros (archivos .dat, .hea y .atr cada uno). Alternativa manual: en la página de PhysioNet del enlace anterior hay un botón para descargar el ZIP; descomprimidlo en `mitdb`. Los registros pesan unos 1.9 MB cada uno (el .dat) según el listado de PhysioNet.")
H2("9.6 Comprobar los datos")
CODE("python check_data.py")
P("Imprime una línea por registro (canal usado, latidos y reparto por clase) y al final el total de DS1 y de DS2. **Comparadlo con la tabla de 3.4** (N 45 868, S 942, V 3 787, F 415). Pequeñas diferencias son normales; grandes diferencias indican un problema (por ejemplo, el canal equivocado).")
H2("9.7 Primera pasada rápida y corrida completa")
CODE("# primera pasada (para depurar), con y sin intervalos RR:\npython run_experiment.py --data_dir mitdb --rr --n_cap 3000 --epochs 15 --ebn0 0 4 8 12 16 20 --also_svm --out res_rr\npython run_experiment.py --data_dir mitdb --n_cap 3000 --epochs 15 --ebn0 0 4 8 12 16 20 --also_svm --out res_sin_rr\n\n# corrida final (para la memoria), una por semilla, con rejilla fina:\npython run_experiment.py --data_dir mitdb --rr --n_cap 3000 --epochs 15 --also_svm --seed 0 --out res_final_s0 `\n    --ebn0 0 2 3 4 5 6 7 8 9 10 12 14 16 20 24 28 32 36 40\n(repetir con --seed 1 --out res_final_s1 y --seed 2 --out res_final_s2)")
P("El acento grave (`) al final de la primera línea es la continuación de línea de PowerShell; en Linux/macOS usad la barra invertida.")
P("**Atajo**: `run_final.ps1` (Windows) o `run_final.sh` (Linux/macOS) lanzan las tres semillas y la agregación de una vez, con la salida en `results/final/s0`, `s1` y `s2`. En Windows basta con hacer doble clic en `ejecutar_todo.bat` (prepara el entorno, descarga los datos y lanza la corrida final) y después en `ejecutar_mejoras.bat` (evalúa las mejoras y ejecuta la memoria).")
P("**Cuánto tarda (estimación orientativa [SIMULADO])**: en mi equipo de 2 hilos de CPU, una época con 32 000 latidos tarda unos 6 s, y simular 1000 latidos por el enlace Rayleigh tarda unos 0.3 s sin codificar y unos 3 s con Viterbi. Extrapolando al test completo de DS2 (unos 49 700 latidos), cada punto codificado cuesta del orden de 2.5 minutos y la barrida de 11 valores de Eb/N0 en los 4 casos, alrededor de una hora solo en el enlace; el predictor SVM y la CNN añaden tiempo, así que contad entre una y dos horas. Con `--n_cap 3000` es aproximadamente una sexta parte. Vuestro ordenador dará otros tiempos. **Tiempo medido en la corrida final real** (Windows, CPU, `--n_cap 3000`, 19 valores de Eb/N0): unos 25 minutos por semilla, alrededor de 1 h 15 min las tres; la evaluación de las mejoras, entre 15 y 23 minutos por semilla.")
H2("9.8 Qué produce y cómo leerlo")
T(["Archivo en la carpeta de resultados", "Qué es", "Cómo usarlo"],
  [["resultados.json", "Todas las métricas por punto, matrices de confusión, referencia", "Fuente de todas las tablas de la memoria."],
   ["fig1_ber_vs_ebn0.png", "BER vs Eb/N0 por canal, con y sin codificar, frente a la teoría", "Validación + resultado del enlace."],
   ["fig2_f1_vs_ebn0.png", "macro-F1 vs Eb/N0 (CNN y PCA+SVM), con la referencia y el umbral", "Dónde se vuelve fiable el diagnóstico según Eb/N0."],
   ["fig3_f1_vs_ber.png", "macro-F1 vs BER: la figura clave del proyecto", "Responde a 'a partir de qué calidad de canal deja de ser fiable'."],
   ["cnn.pt", "Pesos de la CNN entrenada", "Para reusar el modelo sin reentrenar."]],
  w=[0.27, 0.4, 0.33], small=True)
P("Al final de la ejecución el script imprime el **umbral de fiabilidad** por canal y codificación. Vuestro trabajo analítico empieza ahí: ¿cuadra con las hipótesis de 7.4?, ¿qué clases fallan primero?, ¿cómo cambia la matriz de confusión al bajar el Eb/N0?")
H2("9.9 Problemas frecuentes")
T(["Síntoma", "Causa probable", "Solución"],
  [["`FileNotFoundError` al leer un registro", "Ruta de `--data_dir` incorrecta o descarga incompleta", "Comprobad que existen `mitdb\\100.dat`, `.hea` y `.atr`; repetid `download_data.py`."],
   ["No hay conexión a PhysioNet", "Red de la universidad o proxy", "Descargad el ZIP a mano desde el navegador."],
   ["`ModuleNotFoundError`", "Entorno virtual sin activar", "Activad `.venv` y reinstalad `requirements.txt`."],
   ["Memoria insuficiente en el enlace", "Lote demasiado grande", "Bajad `chunk` en `through_link` (250 por defecto)."],
   ["Todo da la misma clase", "Entrenamiento sin pesos o pocas épocas", "Mirad el reparto por clase impreso y el macro-F1 de validación por época."],
   ["Macro-F1 de referencia muy bajo en S", "Esperable: S se parece a N y la CNN no ve intervalos RR", "No es un fallo; usad `--rr` (sección 5.7), como en la corrida final."]],
  w=[0.3, 0.33, 0.37], small=True)
H2("9.10 Cómo modificar el experimento")
UL(["Modulación: `--mod qpsk`.", "Rango de Eb/N0: `--ebn0 0 3 6 9 12 15 18`.", "Tolerancia del umbral: `--tol 0.05`.",
    "Número de épocas: `--epochs`. Semilla: `--seed`.", "Filtros causales: `causal=True` en `load_record`.", "Detector propio en vez de anotaciones: `use_detector=True` en `load_record`."])
PB()

# ======================================================================= 10
H1("10. Lo que ya está comprobado: el simulador del enlace")
P("Estos son **resultados reales de simulación** [SIMULADO], obtenidos con `validate_link.py` (BPSK, enlace OFDM de 64 subportadoras y CP de 16, bits aleatorios; no dependen de ningún dato clínico). Comparan la BER simulada sin codificar con la fórmula teórica de 6.9, y muestran el efecto de la codificación.")
res = np.load("validate_link_results.npy", allow_pickle=True).item()
e = np.arange(0, 16, 2)
def f(v):
    if v is None or (isinstance(v, float) and np.isnan(v)): return "no medida"
    if v == 0: return "0 errores"
    return f"{v:.2e}"
rows = []
for i, v in enumerate(e[:6]):
    rows.append([f"{v}", f"{ber_bpsk_awgn(v)[0]:.2e}", f(res[('awgn','bpsk',False)][i]), f(res[('awgn','bpsk',True)][i]),
                 f"{ber_bpsk_rayleigh(v):.2e}", f(res[('rayleigh','bpsk',False)][i]), f(res[('rayleigh','bpsk',True)][i])])
T(["Eb/N0 (dB)", "AWGN teoría", "AWGN simulada", "AWGN con código", "Rayleigh teoría", "Rayleigh simulada", "Rayleigh con código"], rows, small=True)
P("\"0 errores\" significa que no se observó ningún bit erróneo entre los bits simulados (BER por debajo de aproximadamente 1e-6), no que la BER sea exactamente cero.")
IMG("figs/fig_validacion.png", 16.5, "Figura 8. Validación del simulador. Línea negra: teoría BPSK sin codificar. Círculos: simulación sin codificar (BPSK y QPSK caen sobre la teoría). Cuadrados: con código convolucional.")
P("Qué se lee aquí (y qué decir en la defensa):")
UL(["**La BER simulada sin codificar coincide con la teoría** en AWGN (por ejemplo 7.88e-02 simulada frente a 7.86e-02 teórica a 0 dB) y en Rayleigh (0.1458 frente a 0.1464 a 0 dB). Esa coincidencia es la prueba de que el simulador está bien construido.",
    "**La codificación gana mucho**: en AWGN a 4 dB la BER pasa de 1.25e-02 a 1.33e-05; en Rayleigh a 8 dB pasa de 3.5e-02 (simulada, teoría 3.55e-02) a 1.95e-06. La mejora en Rayleigh es especialmente grande y se atribuye a que el entrelazado y el código aprovechan la **diversidad en frecuencia** del canal selectivo (explicación de teoría; no se ha aislado el efecto en la simulación).",
    "**A 0 dB la codificación empeora**: AWGN 0.160 con código frente a 0.0788 sin código; Rayleigh 0.355 frente a 0.146. Es el **efecto umbral** del código: por debajo de cierto Eb/N0, el decodificador recibe demasiados errores y se equivoca más que sin código. Además, al codificar con tasa 1/2 y fijar Eb/N0, cada bit codificado recibe la mitad de energía.",
    "BPSK y QPSK (Gray) dan la misma BER para el mismo Eb/N0, como predice la teoría."])
H2("10.1 Resultados de la pasada rápida (MIT-BIH real, 1 semilla) [SIMULADO]")
P("Calculados con `run_experiment.py --rr --n_cap 3000 --epochs 15 --ebn0 0 4 8 12 16 20 --also_svm` (CNN con RR; el registro completo de salida está en `results/pasada_rapida/con_rr/log.txt`). **Son orientativos**: 1 semilla, test con N limitado a 3000 latidos y rejilla de 4 dB, así que el umbral solo se conoce con esa resolución. **Las cifras definitivas son las de la corrida final (10.2).**")
import json as _j, os as _o
_p = "results/pasada_rapida/con_rr/resultados.json"
if _o.path.exists(_p):
    _r = _j.load(open(_p)); _ref = _r["reference"]["macro_f1"]; _tol = 0.02; _rows = []
    for _ch, _nm in (("awgn", "AWGN"), ("rayleigh", "Rayleigh")):
        for _c, _cn in ((False, "sin código"), (True, "con código")):
            _pts = sorted([x for x in _r["rows"] if x["channel"] == _ch and x["coded"] == _c], key=lambda x: x["ebn0"])
            _ok = [x["macro_f1"] >= _ref - _tol for x in _pts]
            _i = next((k for k in range(len(_pts)) if all(_ok[k:])), None)
            if _i is None:
                _rows.append([f"{_nm} {_cn}", f"{_ref:.3f}", "no se alcanza (máx. 20 dB)", f"{_pts[-1]['ber']:.1e} a 20 dB", f"{_pts[-1]['recall'][2]:.2f} a 20 dB", f"{_pts[-1]['recall'][1]:.2f} a 20 dB"])
            else:
                _x = _pts[_i]
                _rows.append([f"{_nm} {_cn}", f"{_ref:.3f}", f"{_x['ebn0']:.0f} dB", "0 errores" if _x["ber"] == 0 else f"{_x['ber']:.1e}", f"{_x['recall'][2]:.2f}", f"{_x['recall'][1]:.2f}"])
    T(["Caso", "Referencia sin canal (macro-F1)", "Eb/N0 umbral (tol 0.02)", "BER en el umbral", "Recall V en el umbral", "Recall S en el umbral"], _rows, small=True)
P("Lectura prudente: (1) la **codificación mueve el umbral** (AWGN: 4 dB con código frente a 12 dB sin él, y a 8 dB sin código la pérdida es de 0.022, justo por encima de la tolerancia; Rayleigh: 8 dB con código y sin código no se alcanza en 20 dB, con BER 2.5e-03 a 20 dB, lo que concuerda con la teoría 1/(4g)). (2) El macro-F1 se mantiene en la referencia mientras la BER sea del orden de 1e-5 y cae hacia 0.24 en BER del orden de 1e-2; **la forma exacta de la transición (hipótesis H3) no se puede confirmar con uno o dos puntos en esa zona**. (3) El umbral depende de la tolerancia: con una rejilla más fina puede moverse. (4) Con RR, CNN y PCA+SVM quedan empatados (0.619 frente a 0.627 en la referencia); **sin RR el SVM salió mejor** (0.507 frente a 0.462). No se puede afirmar que la CNN gane.")

H2("10.2 Resultados de la corrida final (MIT-BIH real, 3 semillas) [SIMULADO]")
P("Calculados con `run_final.ps1`: `run_experiment.py --rr --n_cap 3000 --epochs 15 --also_svm` con las semillas 0, 1 y 2 y la rejilla de Eb/N0 0, 2, 3, ..., 10, 12, 14, 16, 20, 24, ..., 40 dB (19 valores). Salida completa en `results/final/` (resumen agregado en `results/final/resumen.md`). Cada umbral se mide frente a la referencia sin canal **de su propia semilla**.")
_F = sorted(_o.path.join("results/final", d, "resultados.json") for d in (_o.listdir("results/final") if _o.path.isdir("results/final") else []) if d.startswith("s"))
_F = [x for x in _F if _o.path.exists(x)]
if _F:
    _R = [_j.load(open(x)) for x in _F]
    def _ser(r, ch, c, key="macro_f1"):
        pts = sorted([x for x in r["rows"] if x["channel"] == ch and x["coded"] == c], key=lambda x: x["ebn0"])
        return pts, [x[key] for x in pts]
    def _umb(r, ch, c, key="macro_f1", ref="reference"):
        pts, f = _ser(r, ch, c, key); ok = [v >= r[ref]["macro_f1"] - 0.02 for v in f]
        i = next((k for k in range(len(pts)) if all(ok[k:])), None)
        return (None, None) if i is None else (pts[i]["ebn0"], pts[i]["ber"])
    _refs = [r["reference"]["macro_f1"] for r in _R]; _svm = [r["reference_svm"]["macro_f1"] for r in _R]
    _m = lambda v: sum(v) / len(v)
    _sd = lambda v: (sum((x - _m(v)) ** 2 for x in v) / len(v)) ** 0.5
    P(f"**Referencia sin canal** (DS2, con RR): macro-F1 de la CNN **{_m(_refs):.3f} ± {_sd(_refs):.3f}** (por semilla: {', '.join(f'{x:.3f}' for x in _refs)}); PCA+SVM {_m(_svm):.3f} ± {_sd(_svm):.3f}. Sensibilidad media de la CNN por clase N / S / V / F: " + " / ".join(f"{_m([r['reference']['recall'][k] for r in _R]):.2f}" for k in range(4)) + ".")
    _rows = []
    for _ch, _nm in (("awgn", "AWGN"), ("rayleigh", "Rayleigh")):
        for _c, _cn in ((False, "sin código"), (True, "con código")):
            _u = [_umb(r, _ch, _c) for r in _R]; _us = [_umb(r, _ch, _c, "svm_macro_f1", "reference_svm") for r in _R]
            _e = [x[0] for x in _u]; _b = [x[1] for x in _u]; _es = [x[0] for x in _us]
            _rows.append([f"{_nm} {_cn}", ", ".join("-" if x is None else f"{x:g}" for x in _e),
                          "no se alcanza" if None in _e else f"{_m(_e):.1f} dB",
                          "-" if None in _b else ("0 errores" if _m(_b) == 0 else f"{_m(_b):.1e}"),
                          "no se alcanza" if None in _es else f"{_m(_es):.1f} dB"])
    T(["Caso", "Umbral CNN por semilla (dB)", "Umbral CNN (media)", "BER media en el umbral", "Umbral PCA+SVM (media)"], _rows, small=True)
IMG("results/final/fig_f1_vs_ber_media.png", 15, "Figura 9. Macro-F1 de la CNN frente a la BER en los cuatro casos (media de las 3 semillas). Las curvas casi coinciden: lo que decide el diagnóstico es la BER.")
P("Lectura: (1) **la codificación es la decisión de diseño clave**: baja el umbral 5 dB en AWGN y unos 23 dB en Rayleigh; en Rayleigh sin código la BER solo cae como 1/(4g) y hacen falta casi 30 dB. (2) **El diagnóstico depende de la BER**: es igual que sin canal hasta BER del orden de 1e-5 y se desploma entre 1e-4 y 1e-2 (con BER = 1e-3, alrededor del 18 % de los latidos tiene algún MSB erróneo; con 1e-2, el 87 %). A igual BER, los casos con código quedan ligeramente por encima: probablemente porque tras el Viterbi los errores llegan en ráfagas y dañan menos latidos. (3) **Los umbrales son muy estables entre semillas** aunque la referencia no lo sea: la referencia va de 0.468 a 0.571 porque la validación tiene muy pocos latidos S y F, y el entrenamiento no es reproducible bit a bit entre ordenadores (la pasada rápida, con la misma semilla en otro equipo, dio 0.619). (4) **El PCA+SVM se degrada menos que la CNN**; una explicación probable es que la PCA reparte un pico aislado entre 15 componentes suaves, mientras que los filtros locales de la CNN responden con fuerza a él.")

H2("10.3 Mejoras: mitigación en el receptor y protección desigual (UEP) [SIMULADO]")
P("Las dos atacan el mecanismo de 7.2 (los bits altos). **Mitigación** (`mejoras.mitigar`): antes del z-score, cada muestra que se aleja más de 0.5 mV de la mediana de ella y sus dos vecinas se sustituye por esa mediana (filtro de Hampel simplificado); no añade bits. **UEP** (`mejoras.UEPLink`): el código convolucional protege solo los 4 bits más significativos de cada muestra (errores de 0.625 mV o más) y los 7 bajos van sin código: 2 x (4 x 200 + 6) + 7 x 200 = 3012 bits por latido, frente a 2200 sin código y 4412 con código completo. Se evalúan con `run_mejoras.py` usando **las mismas CNN ya entrenadas y el mismo test** de cada semilla (el script comprueba que la referencia coincide).")
_M = [x.replace("resultados.json", "mejoras.json") for x in _F]
_M = [x for x in _M if _o.path.exists(x)]
if _M and _F:
    _MJ = [_j.load(open(x)) for x in _M]
    def _um(m, ch, esq):
        pts = sorted([x for x in m["rows"] if x["channel"] == ch and x["esquema"] == esq], key=lambda x: x["ebn0"])
        ok = [x["macro_f1"] >= m["reference"]["macro_f1"] - 0.02 for x in pts]
        i = next((k for k in range(len(pts)) if all(ok[k:])), None)
        return None if i is None else pts[i]["ebn0"]
    def _cell(v): return "no se alcanza" if None in v else f"{_m(v):.1f} dB"
    _rows = []
    for _esq, _nm, _bits in (("sin_codigo", "Sin código", 2200), ("sin_codigo+mitig", "Sin código + mitigación", 2200), ("uep", "UEP (4 bits altos)", 3012), ("uep+mitig", "UEP + mitigación", 3012)):
        _rows.append([_nm, str(_bits)] + [_cell([_um(m, ch, _esq) for m in _MJ]) for ch in ("awgn", "rayleigh")])
    _rows.append(["Código completo (corrida final)", "4412"] + [_cell([_umb(r, ch, True)[0] for r in _R]) for ch in ("awgn", "rayleigh")])
    T(["Esquema", "Bits por latido", "Umbral AWGN (media)", "Umbral Rayleigh (media)"], _rows, small=True)
P("Lectura: (1) **La UEP consigue el 86-87 % de la ganancia en dB del código completo con un 32 % menos de bits.** Proteger solo lo que importa aprovecha mejor la redundancia; a cambio, los bits bajos llegan con algo más de BER que sin código (pierden 1.36 dB de Es/N0). (2) **La mitigación, sin código, baja el umbral un 41 % en AWGN y un 52 % en Rayleigh sin transmitir ni un bit más**, y no modifica ninguna muestra del ECG limpio (la referencia sin canal no cambia). (3) **Juntas no se suman**: con UEP los bits altos ya llegan protegidos y los errores que quedan caen en bits bajos (0.31 mV o menos), por debajo del umbral de 0.5 mV de la mitigación. (4) La fila 'sin código' es otra realización del ruido: da 30.7 dB en Rayleigh frente a 29.3 dB de la corrida final.")
PB()

# ======================================================================= 11
H1("11. La presentación")
P("La presentación está hecha: `docs/presentacion/Presentacion_ECG_OFDM.pdf` (para proyectar) y `.pptx` (con **notas del orador** y el tiempo de cada diapositiva). Son 13 diapositivas con la plantilla de la UMA, pensadas para **unos 10 minutos**; todas las cifras y figuras salen de `results/final/`. Un reparto natural entre los dos: hasta la diapositiva 7 (planteamiento y método) uno, y desde la 8 (resultados) el otro.")
T(["#", "Título", "Idea que hay que transmitir"],
  [["1", "Portada", "El proyecto en una frase: ¿cuándo deja de ser fiable un diagnóstico de ECG enviado por radio?"],
   ["2", "Motivación y pregunta", "Telemonitorización + IA en el servidor + un canal que mete errores. Respuesta corta: manda la BER y hay que proteger los bits altos."],
   ["3", "Sistema de extremo a extremo", "La cadena completa y el diseño del experimento: entrenar con ECG limpio y evaluar con el ECG que ha pasado por el canal."],
   ["4", "Datos y protocolo", "MIT-BIH, clases AAMI, partición inter-paciente y por qué macro-F1 (89 % de latidos normales)."],
   ["5", "Procesado y clasificadores", "Filtros, ventana, rasgos RR, detector QRS (Se 0.988); CNN 1D frente a PCA+SVM."],
   ["6", "Un bit puede destruir un latido", "Un MSB erróneo son 5 mV y el z-score aplasta el latido; 18 % de latidos afectados con BER 1e-3 y 87 % con 1e-2."],
   ["7", "Enlace OFDM validado", "OFDM + código de Wi-Fi + Viterbi; la BER simulada coincide con la teoría."],
   ["8", "Clasificación sin canal", "0.525 ± 0.043 (CNN) y 0.522 (PCA+SVM); variabilidad entre semillas explicada."],
   ["9", "El diagnóstico depende de la BER", "Las cuatro curvas coinciden; caída entre 1e-4 y 1e-2."],
   ["10", "Umbral de fiabilidad", "El código ahorra 5 dB (AWGN) y 23 dB (Rayleigh); el PCA+SVM se degrada menos."],
   ["11", "Mejoras: UEP y mitigación", "UEP: 86-87 % de la ganancia con un 32 % menos de bits; mitigación: -41 % / -52 % de umbral sin bits extra."],
   ["12", "Hipótesis y conclusiones", "H1-H5 contrastadas y el mensaje principal; limitaciones en una línea."],
   ["13", "Cierre", "Nombres y enlace al repositorio."]],
  w=[0.05, 0.27, 0.68], small=True)
BOX("Consejos de defensa de un profesor",
    "(1) Mostrad primero lo que **funciona y está validado** (simulador) y después lo que **concluís**. (2) Poned en cada gráfica los ejes con unidades y la leyenda legible. (3) Si algo no sale como esperabais (H2, H5...), decidlo con naturalidad: es ciencia. (4) Practicad responder a las preguntas de la sección 12 en voz alta, las dos personas la parte del otro.", "info")
PB()

# ======================================================================= 12
H1("12. Preguntas de defensa con respuesta razonada")
P("Cada respuesta tiene que poder darse en 30 segundos y con vuestras palabras. Memorizarlas no vale; entender el porqué sí.")
QA = [
 ("¿Por qué dividís en DS1 y DS2 y no hacéis un reparto aleatorio de latidos?",
  "Porque un reparto aleatorio pone latidos del mismo paciente en entrenamiento y test: el modelo aprende al paciente y no la arritmia (fuga de datos). La norma AAMI recomienda evaluación inter-paciente. Con DS1/DS2 el test son pacientes que el modelo nunca vio, que es lo que pasaría en la práctica."),
 ("¿Por qué no usáis la exactitud como métrica principal?",
  "Porque las clases están muy desbalanceadas: en DS2, 44 258 de 49 711 latidos son normales (89.03 %). Un modelo que dijese siempre 'normal' tendría 89.03 % de exactitud y no detectaría ninguna arritmia. Usamos macro-F1 y sensibilidad por clase."),
 ("¿Qué diferencia hay entre SNR, Es/N0 y Eb/N0?",
  "Es/N0 es la energía por símbolo entre la densidad de ruido (lo que ve el receptor). Eb/N0 es por bit de información. Se relacionan por Es/N0 = Eb/N0 * k * Rc. Usamos Eb/N0 para comparar con y sin codificación en igualdad de energía por bit."),
 ("¿Cómo sabéis que vuestro simulador de enlace es correcto?",
  "Porque la BER simulada sin codificar coincide con las fórmulas teóricas: Q(sqrt(2Eb/N0)) en AWGN y 0.5(1 - sqrt(g/(1+g))) en Rayleigh. Por ejemplo, a 0 dB en AWGN, 7.88e-02 simulada frente a 7.86e-02 teórica. Además el Viterbi decodifica sin errores si no hay ruido."),
 ("¿Para qué sirve el prefijo cíclico?",
  "Absorbe los ecos del multitrayecto para que no haya interferencia entre símbolos, y hace que la convolución lineal con el canal se comporte como circular. Gracias a eso, tras la FFT cada subportadora solo queda multiplicada por un coeficiente H_k y se ecualiza con un único coeficiente. Cuesta un 25 % de muestras extra (16 sobre 64)."),
 ("¿Por qué OFDM y no una portadora única?",
  "Con un canal multitrayecto, una portadora única necesita ecualizadores complejos contra la ISI. OFDM la convierte en muchos canales planos y lentos con ecualización trivial, y combina bien con codificación y entrelazado."),
 ("¿Qué hace el entrelazador y por qué solo lo usáis con codificación?",
  "Reparte los bits consecutivos por el paquete para que una ráfaga de errores (agujero de desvanecimiento) llegue al Viterbi como errores sueltos, que sabe corregir mejor. Sin código no tiene qué mejorar la BER."),
 ("¿Por qué con 0 dB la codificación da peor BER que sin codificar?",
  "Es el efecto umbral: por debajo de cierto Eb/N0 el decodificador de Viterbi recibe tantos errores que a veces elige caminos erróneos largos y la BER empeora. Además, con tasa 1/2 y Eb/N0 fijo, cada bit codificado recibe la mitad de energía. Nuestra simulación lo muestra: 0.160 con código frente a 0.0788 sin él en AWGN."),
 ("¿Por qué Viterbi de decisión suave y no dura?",
  "La suave usa la fiabilidad de cada símbolo recibido (cuánto de lejos está de la frontera), la dura solo su signo. Aprovecha más información y decodifica mejor. Podéis comprobarlo cambiando los valores reales por +1/-1 antes del Viterbi."),
 ("¿Por qué 11 bits por muestra?",
  "Porque es la resolución nativa del MIT-BIH (11 bits sobre 10 mV): así no añadimos pérdida de cuantización respecto a los datos originales. Menos bits reducirían el tráfico, a costa de más error de cuantización: es una extensión."),
 ("Un solo bit erróneo, ¿importa?",
  "Depende de su peso. Un error en el MSB desplaza la muestra 5 mV, varias veces el pico R, y tras el z-score del receptor puede aplastar todo el latido; uno en el LSB (4.88 microvoltios) es irrelevante. Por eso probamos a proteger solo los bits altos (UEP): consigue el 86-87 % de la ganancia del código completo con un 32 % menos de bits (10.3)."),
 ("¿Por qué normalizáis con z-score por latido y por qué en el receptor?",
  "Para que la red no dependa de la amplitud de cada paciente y para estabilizar el entrenamiento (Tema 2). Se hace en el receptor para que el dispositivo transmita los mV directamente. Como contrapartida, un valor extremo por error de bit domina la desviación típica."),
 ("¿Por qué una CNN 1D y no una red totalmente conectada o un SVM?",
  "La CNN comparte pesos a lo largo del tiempo, así que detecta un patrón (por ejemplo un QRS ancho) donde esté, con pocos parámetros, y aprende las características en vez de diseñarlas a mano. Pero no damos por hecho que gane: la comparamos con PCA + SVM sobre las mismas señales."),
 ("¿Cómo evitáis el sobreajuste?",
  "Partición inter-paciente, validación separada por paciente, dropout, batch normalization, una red pequeña (unos 112 mil parámetros), pesos de clase y parada temprana por macro-F1 de validación. Y el test (DS2) no se usa para decidir nada."),
 ("¿Por qué ponderar las clases?",
  "Sin pesos, la pérdida la dominarían los latidos normales y la red aprendería a decir siempre 'normal'. Con w_c = N/(4 n_c) los errores en S, V y F cuestan más."),
 ("¿Qué leéis en una matriz de confusión?",
  "Filas son la clase real y columnas la predicha. La diagonal son los aciertos; fuera de ella vemos qué se confunde con qué. Por ejemplo, si los S caen en la columna N, el modelo confunde supraventriculares con normales. De ahí salen la sensibilidad (fila) y el PPV (columna)."),
 ("¿Qué es el desvanecimiento Rayleigh y cuándo es realista?",
  "Es el modelo del módulo de la señal cuando llega por muchos caminos sin uno dominante: el coeficiente del canal es complejo gaussiano y su módulo sigue una Rayleigh. Es realista sin visión directa (interiores, ciudad). Con visión directa sería Rician, más benigno."),
 ("¿Qué hace el notch y por qué 60 Hz?",
  "Rechaza la interferencia de red. En el MIT-BIH es de 60 Hz porque se grabó en EEUU (y a 30 Hz en los registros digitalizados al doble de velocidad). En España sería 50 Hz."),
 ("¿Por qué elegís esa ventana de 200 muestras?",
  "Es una decisión de diseño: 90 muestras antes (250 ms, incluye la onda P) y 110 después (306 ms, el QRS y buena parte de la T). Una ventana mayor da más información pero más bits por paquete. Se puede variar y comparar."),
 ("¿Qué relación tiene esto con la maldición de la dimensionalidad y la regla de Peduzzi?",
  "Cada latido es un punto de R^200. Aplicando la heurística del Tema 3 (10 eventos por variable) harían falta unos 2000 latidos de cada clase minoritaria, y la clase S solo tiene 942 en DS1 (4.7 por variable). Por eso usamos una CNN con pesos compartidos, regularización, y comparamos con PCA a 15 dimensiones."),
 ("¿Cómo definís 'diagnóstico fiable'?",
  "Con un criterio de diseño explícito: el menor Eb/N0 desde el que el macro-F1 queda a menos de 0.02 de la referencia sin canal, más un criterio por clase para V. No hay umbral normativo, así que mostramos la sensibilidad del umbral a esa tolerancia."),
 ("¿Por qué añadís intervalos RR si el proyecto trata del enlace?",
  "Porque sin ellos el clasificador de referencia es demasiado flojo en la clase S (sensibilidad 0.08) y el umbral de fiabilidad se mediría contra una referencia mala. Con RR la referencia mejora (macro-F1 de 0.46 a 0.62 en la pasada rápida). Declaramos el supuesto de que los RR salen de los instantes de llegada de los paquetes y no viajan por el enlace."),
 ("¿Cuáles son las limitaciones principales?",
  "CSI y sincronización perfectas, canal simulado, picos R tomados de las anotaciones, un solo canal ECG, cuatro clases, MIT-BIH pequeño y antiguo, pocos latidos S y F (la referencia varía entre semillas) y la CNN entrenada sin errores de canal. Y no es una validación clínica ni un dispositivo médico."),
 ("¿Serviría en tiempo real en un dispositivo?",
  "No lo hemos medido. La red es pequeña (unos 112 mil parámetros), lo que es favorable, y hay trabajos que usan CNN 1D para monitorización en tiempo real; pero habría que medir latencia y consumo y usar filtros causales."),
 ("¿Qué mejorarías con más tiempo?",
  "Estimación de canal con pilotos en vez de CSI perfecta, entrenar la CNN con señales degradadas por el canal, usar el detector QRS propio en toda la cadena y validación cruzada por paciente para que la comparación CNN frente a SVM sea más sólida. Los intervalos RR, la protección desigual y la mitigación en el receptor ya están hechos."),
 ("¿Por qué la referencia de la corrida final (0.525) es más baja que la de la pasada rápida (0.619)?",
  "Porque el entrenamiento no es reproducible bit a bit entre ordenadores y la época se elige con una validación que tiene muy pocos latidos S y F: pequeñas diferencias cambian mucho el macro-F1 de esas clases. Por eso damos media y desviación de 3 semillas (de 0.468 a 0.571) y medimos cada umbral frente a la referencia de su propia semilla. Los umbrales salen casi iguales en las tres semillas: la conclusión sobre el canal es sólida aunque el clasificador varíe."),
 ("¿Por qué el PCA+SVM aguanta mejor el canal que la CNN?",
  "No lo hemos aislado, pero la explicación más probable es que la PCA proyecta el latido sobre 15 componentes suaves: un pico de una sola muestra se reparte entre ellas y pesa poco. Los filtros convolucionales de la CNN son locales y responden con fuerza a un pico. Sin canal rinden igual; con canal, el umbral del SVM es más bajo en los cuatro casos."),
 ("¿Qué es la protección desigual (UEP) y cuánto gana?",
  "Codificar solo los bits que importan: los 4 más significativos de cada muestra, cuyo error es de 0.625 mV o más. Son 3012 bits por latido frente a 4412 con código completo. Consigue el 86-87 % de la ganancia en dB del código completo: umbral de 3.7 dB en AWGN y 9.3 dB en Rayleigh, frente a 3 y 6 dB con código completo y 8 y unos 30 dB sin código."),
 ("Vuestra CNN saca menos que el 99 % de otros artículos. ¿Por qué?",
  "Porque evaluamos inter-paciente (DS1/DS2) y con macro-F1; muchos artículos mezclan latidos de los mismos pacientes o reportan exactitud global, que con un 89 % de latidos normales es optimista. Nuestro protocolo es más exigente y más fiel al uso real."),
]
for i, (q, a) in enumerate(QA, 1):
    B.append(dict(t="qa", n=i, q=q, a=a))
PB()

# ======================================================================= 13
H1("13. Extensiones: hechas y posibles")
T(["Extensión", "Qué aporta", "Esfuerzo"],
  [["Intervalos RR como segunda entrada de la CNN", "**Hecho** (`--rr`): mejora sobre todo la clase S (sensibilidad 0.26 de media en la corrida final, frente a 0.08 sin RR en la pasada rápida)", "Hecho"],
   ["Entrenar la CNN con latidos que han pasado por el enlace (a varios Eb/N0)", "Responde a '¿se recupera la fiabilidad si el modelo conoce el canal?'", "Medio (hay que reservar tiempo de cómputo)"],
   ["Protección desigual de errores: código solo en los 4 bits altos", "**Hecho** (`mejoras.UEPLink`): 86-87 % de la ganancia del código completo con un 32 % menos de bits (10.3)", "Hecho"],
   ["Mitigación en el receptor: filtro de mediana antes del z-score", "**Hecho** (`mejoras.mitigar`): confirma H4; baja el umbral sin código un 41 % (AWGN) y un 52 % (Rayleigh) (10.3)", "Hecho"],
   ["Estimación de canal con símbolos piloto (mínimos cuadrados) en lugar de CSI perfecta", "Elimina el supuesto más optimista", "Alto"],
   ["Filtros causales y detector QRS propio (`use_detector=True`)", "Más realismo en el dispositivo", "Bajo"],
   ["Test de permutación y curva de aprendizaje (Tema 4)", "Muestra rigor metodológico", "Bajo"],
   ["PCA/UMAP de latidos para visualizar las clases (Temas 3 y 5)", "Figura atractiva y conecta con el temario", "Bajo"]],
  w=[0.38, 0.4, 0.22], small=True)
P("Las marcadas como **hechas** tienen sus resultados en la sección 10. El resto son **ideas no ejecutadas**: no hay resultados de ellas.")

# ======================================================================= 14
H1("14. Referencias y fuentes consultadas")
UL(["Moody GB, Mark RG. The impact of the MIT-BIH Arrhythmia Database. IEEE Eng Med Biol 20(3):45-50, 2001. Base de datos: https://physionet.org/content/mitdb/1.0.0/ (DOI 10.13026/C2F305).",
    "Documentación del MIT-BIH (introducción, registros con marcapasos, frecuencia de red, doble velocidad, canales): https://www.physionet.org/physiobank/database/html/mitdbdir/intro.htm",
    "Goldberger AL et al. PhysioBank, PhysioToolkit, and PhysioNet. Circulation 101(23):e215-e220, 2000 (cita estándar de PhysioNet).",
    "de Chazal P, O'Dwyer M, Reilly RB. Automatic classification of heartbeats using ECG morphology and heartbeat interval features. IEEE Trans Biomed Eng 51(7):1196-1206, 2004. DOI 10.1109/TBME.2004.827359.",
    "Tabla DS1/DS2 por clase: BioMedical Engineering Online 13:90 (2014), DOI 10.1186/1475-925X-13-90 (tabla 1); y listas de registros contrastadas con PeerJ Comput Sci 6:e324 (2020) y con otras publicaciones que aplican la partición.",
    "Mapeo MIT-BIH a clases AAMI: PeerJ Comput Sci 6:e324 (tabla 2) y PMC7570975 (tabla 1). Recomendación de evaluación inter-paciente: arXiv 1810.04121 (Inter-Patient ECG Classification with Convolutional and Recurrent Neural Networks).",
    "Pan J, Tompkins WJ. A Real-Time QRS Detection Algorithm. IEEE Trans Biomed Eng BME-32(3):230-236, 1985.",
    "Kiranyaz S, Ince T, Gabbouj M. Real-Time Patient-Specific ECG Classification by 1-D Convolutional Neural Networks. IEEE Trans Biomed Eng, 2016. DOI 10.1109/TBME.2015.2468589.",
    "Paquete wfdb para Python: https://wfdb.readthedocs.io/ (funciones rdrecord, rdann, dl_database).",
    "BER de BPSK en AWGN y Rayleigh: derivación en arXiv 2406.16548 y texto de Deergha Rao, Channel Coding Techniques for Wireless Communications (cap. 2); BER de OFDM en canal Rayleigh con BPSK: https://dsplog.com/2008/08/26/ofdm-rayleigh-channel-ber-bpsk/",
    "Código convolucional K=7 con generadores (171,133) en sistemas OFDM tipo IEEE 802.11: dsplog.com (enlace anterior) y Stanford, Turbo code for OFDM packet transmission (nova.stanford.edu/people/pdf/turbo.pdf)."])
P("Los resultados marcados [SIMULADO] salen del código de este repositorio y son reproducibles. En esta versión no queda ningún resultado [PENDIENTE].")
PB()

# ======================================================================= 15
H1("15. Glosario")
G = [
 ("AAMI / ANSI EC57", "Norma que define las clases de latido (N, S, V, F, Q) y recomienda cómo evaluar clasificadores de arritmias."),
 ("Accuracy / exactitud", "Fracción de aciertos totales. Engañosa con clases desbalanceadas."),
 ("Adam", "Optimizador que adapta la tasa de aprendizaje de cada parámetro."),
 ("Arritmia", "Ritmo cardíaco anormal."),
 ("AWGN", "Ruido blanco gaussiano aditivo: el canal más simple, solo suma ruido."),
 ("Batch Normalization", "Capa que normaliza activaciones por lotes y estabiliza el entrenamiento."),
 ("BER (tasa de error de bit)", "Fracción de bits recibidos mal."),
 ("BPSK / QPSK", "Modulaciones de fase con 1 / 2 bits por símbolo."),
 ("Canal Rayleigh", "Canal con desvanecimiento por multitrayecto sin camino dominante; el coeficiente es complejo gaussiano."),
 ("Clase minoritaria", "Clase con pocos ejemplos (aquí S, V y F frente a N)."),
 ("CNN 1D", "Red convolucional que desliza filtros a lo largo de una señal unidimensional."),
 ("Codificación de canal", "Añadir redundancia para detectar/corregir errores de transmisión."),
 ("Código convolucional", "Código en el que cada salida depende del bit actual y de los K-1 anteriores."),
 ("CP (prefijo cíclico)", "Copia del final del símbolo OFDM colocada delante para absorber ecos."),
 ("CSI", "Información del estado del canal: el conocimiento de H_k en el receptor."),
 ("Data leakage (fuga de datos)", "Que información del test se filtre al entrenamiento, dando resultados irreales."),
 ("Derivación (lead)", "Par de puntos de medida del ECG; MLII es la usada aquí."),
 ("Desvanecimiento (fading)", "Variación de la intensidad de la señal recibida por interferencia entre caminos."),
 ("Dropout", "Apagar neuronas al azar al entrenar para reducir el sobreajuste."),
 ("DS1 / DS2", "Partición inter-paciente de 22 registros cada una (de Chazal et al.)."),
 ("Eb/N0", "Energía por bit de información entre densidad espectral de ruido."),
 ("Ecualización", "Compensar el efecto del canal en el receptor."),
 ("ECG", "Registro de la actividad eléctrica del corazón."),
 ("Entrelazado", "Permutación de bits para dispersar ráfagas de errores."),
 ("Es/N0", "Energía por símbolo entre densidad espectral de ruido (SNR del canal)."),
 ("F1", "Media armónica de precisión y sensibilidad."),
 ("FFT / IFFT", "Transformada rápida de Fourier y su inversa; núcleo de OFDM."),
 ("Fusión (clase F)", "Latido que mezcla uno normal y uno ventricular."),
 ("Gray (mapeo)", "Asignación de bits a símbolos donde los vecinos difieren en un solo bit."),
 ("Holter", "Registro ambulatorio de ECG de larga duración (24 h)."),
 ("ISI", "Interferencia entre símbolos causada por ecos."),
 ("K (longitud de restricción)", "Número de bits (actual + pasados) de los que depende cada salida del codificador."),
 ("LLR / valor suave", "Valor real que indica la fiabilidad de un bit recibido; entrada al Viterbi suave."),
 ("macro-F1", "Media simple del F1 de todas las clases."),
 ("Matriz de confusión", "Tabla de clase real frente a clase predicha."),
 ("MIT-BIH", "Base de datos de arritmias del MIT y Beth Israel Hospital en PhysioNet."),
 ("MLII", "Derivación II modificada, canal principal del MIT-BIH."),
 ("MSB / LSB", "Bit más / menos significativo."),
 ("Multitrayecto", "La señal llega por varios caminos con retardos distintos."),
 ("Notch", "Filtro rechaza-banda muy estrecho (aquí para la red eléctrica)."),
 ("OFDM", "Multiplexación por división en frecuencia ortogonal: datos repartidos en subportadoras ortogonales."),
 ("Onda P / QRS / T", "Activación auricular / activación ventricular / recuperación ventricular."),
 ("Overfitting (sobreajuste)", "El modelo memoriza el entrenamiento y no generaliza."),
 ("Pan-Tompkins", "Algoritmo clásico de detección de QRS."),
 ("PCA", "Análisis de componentes principales: proyección sobre las direcciones de máxima varianza."),
 ("Peduzzi (regla)", "Heurística de unos 10 eventos de la clase minoritaria por variable predictora."),
 ("PPV (precisión)", "De los latidos que predigo como clase c, cuántos lo son."),
 ("PVC / latido V", "Contracción ventricular prematura: latido ectópico ventricular."),
 ("RR (intervalo)", "Tiempo entre dos picos R consecutivos; un latido prematuro tiene RR previo corto."),
 ("Recall / sensibilidad", "De los latidos de clase c, cuántos detecto."),
 ("ReLU", "Función de activación max(0, z)."),
 ("SNR", "Relación señal a ruido."),
 ("Softmax", "Función que convierte números en probabilidades que suman 1."),
 ("SVEB / clase S", "Latido ectópico supraventricular."),
 ("SVM", "Máquina de vectores soporte: clasificador de margen máximo (Tema 6)."),
 ("VEB / clase V", "Latido ectópico ventricular."),
 ("Viterbi", "Algoritmo que encuentra el camino de máxima verosimilitud en el diagrama de estados de un código convolucional."),
 ("z-score", "Estandarización: (x - media) / desviación típica."),
]
T(["Término", "Significado"], [[a, b] for a, b in G], w=[0.25, 0.75], small=True)

def sanitize(s):
    rep = {"–": "-", "—": "-", "“": '"', "”": '"', "’": "'", "‘": "'", "…": "...", "≥": ">=", "≤": "<=", "→": "->", "≈": "~", "×": "x", "·": "*", "²": "^2", "µ": "u", "\u00a0": " ", "≠": "!="}
    for k, v in rep.items(): s = s.replace(k, v)
    return s
def walk(o):
    if isinstance(o, str): return sanitize(o)
    if isinstance(o, list): return [walk(i) for i in o]
    if isinstance(o, dict): return {k: walk(v) for k, v in o.items()}
    return o
json.dump(walk(B), open("guia_content.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("bloques:", len(B))
