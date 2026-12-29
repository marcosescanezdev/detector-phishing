# Datos

Los correos **no se incluyen en el repositorio**: pertenecen a terceros y pueden contener información personal.

## Cómo obtenerlos

1. Descarga automática de los archivos de Zenodo:

   ```powershell
   python -m detector_phishing.datos.descarga
   ```

2. Mendeley Data no admite descargas automáticas. Baja estos dos archivos con el navegador y guárdalos en `data/originales/` sin cambiarles el nombre:
   - `Spaphish dataset - DiB.csv`, de [SpaPhish](https://data.mendeley.com/datasets/hz2d6gz7pc/5)
   - `SpearPhishMX_dataset_publico.csv`, de [SpearPhishMX](https://data.mendeley.com/datasets/h4bxjk84jb/2)

3. Repite el paso 1. El programa compara cada archivo con la suma de verificación que publica su repositorio.

## Fuentes

| Archivo | Idioma | Uso | Licencia |
|---|---|---|---|
| `CEAS_08.csv` | Inglés | Entrenamiento | CC BY 4.0 |
| `Enron.csv` | Inglés | Entrenamiento | CC BY 4.0 |
| `Nazario.csv` | Inglés | Entrenamiento | CC BY 4.0 |
| `SpamAssasin.csv` | Inglés | Prueba externa | CC BY 4.0 |
| `Spaphish dataset - DiB.csv` | Español | Entrenamiento | CC BY 4.0 |
| `SpearPhishMX_dataset_publico.csv` | Español | Prueba complementaria | CC BY 4.0 |

La licencia cubre cada recopilación. Los derechos del texto de los correos siguen siendo de sus autores.

### Por qué SpearPhishMX no es la prueba externa en español

Al buscar duplicados aparecieron correos compartidos con SpaPhish y con la etiqueta contraria. Su clase 0 significa «no es *spear phishing*», no «legítimo»: incluye estafas genéricas que SpaPhish clasifica como phishing. Por eso:

- Se descarta su clase 0.
- Su clase 1, que parece redactada con plantillas, solo sirve para medir detección (exhaustividad), no falsos positivos.
- Si un correo está en ambas fuentes, se conserva el de SpaPhish.

**Consecuencia:** en español no hay una prueba externa completa.

## Atribución

- A. I. Champa, M. F. Rabbi y M. F. Zibran, *Phishing Email Curated Datasets*, Zenodo, 2023. [doi:10.5281/zenodo.8339691](https://doi.org/10.5281/zenodo.8339691)
- L. Bustio-Martínez et al., *SpaPhish: A Spanish Dataset for Phishing and Psychological Pattern Detection*, Mendeley Data, v5, 2026. [doi:10.17632/hz2d6gz7pc.5](https://doi.org/10.17632/hz2d6gz7pc.5)
- J. M. Diaz, A. Martínez Cruz y L. Bustio Martinez, *Spear-Phishing en español (SpearPhishMX)*, Mendeley Data, v2, 2026. [doi:10.17632/h4bxjk84jb.2](https://doi.org/10.17632/h4bxjk84jb.2)
