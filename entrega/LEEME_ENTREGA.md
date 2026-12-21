# Entrega: Telemonitorización de ECG sobre un enlace OFDM

Asignatura: Inteligencia Artificial aplicada a Comunicaciones y Señales Biomédicas.
Autores: Abel Tamsamani Molina y Alejandro Vargas Salvatierra.

## Qué hay en este zip

| Archivo / carpeta | Contenido |
|---|---|
| `Presentacion_ECG_OFDM.pdf` / `.pptx` | Presentación de 10 minutos (el PPTX lleva notas del orador). |
| `Memoria.html` | Memoria del proyecto, lista para leer en cualquier navegador (con todas las tablas y figuras). |
| `proyecto/Memoria.ipynb` | La misma memoria en Jupyter, ya ejecutada con los resultados finales y los registros reales de MIT-BIH. |
| `proyecto/` | Código completo, resultados y documentación (ver `proyecto/README.md`). |

## Resultado principal

Umbral de fiabilidad (menor Eb/N0 con el que el macro-F1 de la CNN no cae más de 0,02 respecto a la clasificación sin canal; media de 3 semillas):

| Canal | Sin código | Sin código + mitigación | UEP | Código completo |
|---|---|---|---|---|
| AWGN | 8,0 dB | 4,7 dB | 3,7 dB | 3,0 dB |
| Rayleigh | 29,3 dB* | 14,7 dB | 9,3 dB | 6,0 dB |

\* La mitigación y la UEP se evaluaron en otra corrida con distinta realización del ruido, en la que Rayleigh sin código dio 30,7 dB; frente a ese valor se mide su mejora.

Detalle en la sección 9 de la memoria y en `proyecto/results/final/resumen.md`.

## Qué se puede ejecutar sin descargar datos

Todos los resultados ya están guardados en `proyecto/results/`, así que la memoria se puede leer y abrir sin ejecutar nada.
Con Python 3.10-3.13 y `pip install -r requirements.txt` (dentro de `proyecto/`):

```
python smoke_test.py       # prueba de humo con ECG sintético (segundos)
python validate_link.py    # valida el enlace OFDM contra la teoría (~1 min, sin datos)
```

Para repetir los experimentos hacen falta los datos de MIT-BIH (no incluidos, 83 MB):
`python download_data.py`, y después `ejecutar_todo.bat` (Windows) o `bash run_final.sh`. Tarda más de una hora. Instrucciones completas en `proyecto/README.md`.

Si se vuelve a ejecutar `Memoria.ipynb` sin la carpeta `mitdb`, algunas figuras se rehacen con señal sintética rotulada como tal; las salidas guardadas en el cuaderno son las reales.

## Nota

El repositorio completo, con todo el historial, está en https://github.com/abeeltm/telemonitorizacion-ecg-ofdm
