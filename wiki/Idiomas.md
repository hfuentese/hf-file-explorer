# 12. Idiomas y traducciones

HF File Explorer está disponible en 10 idiomas:

| Código | Idioma | Notas |
|---|---|---|
| `es_MX` | Español (México) | Idioma original del programa |
| `es_419` | Español (Latinoamérica) | Igual al de México, con pocas diferencias |
| `es_ES` | Español (España) | «Añadir», «ratón», «icono»… |
| `en_US` | English (United States) | |
| `en_GB` | English (United Kingdom) | Hereda de `en_US`: «favourites», «Rubbish Bin»… |
| `pt_BR` | Português (Brasil) | |
| `fr_FR` | Français | |
| `de_DE` | Deutsch | Usa las teclas Strg y Umschalt en los atajos |
| `ru_RU` | Русский | |
| `zh_CN` | 简体中文 | Recomendado: `sudo apt install fonts-noto-cjk` |

![Preferencias: idioma de la interfaz](https://raw.githubusercontent.com/hfuentese/hf-file-explorer/main/docs/img/preferencias_idioma.png)

## Cambiar el idioma

- Menú **Ver → 🌐 Idioma / Language**, o **Preferencias → Idioma / Language**.
- **Automático** usa el idioma de Ubuntu (variable `LANG`). Si Ubuntu está en un idioma que el programa no tiene, se usa inglés.
- El programa ofrece reiniciarse para aplicar el cambio. La configuración, los favoritos y las pestañas se conservan.
- Para probar un idioma sin cambiar la configuración:

```bash
HF_LANG=fr_FR hf-file-explorer
```

Los botones estándar de los diálogos (Aceptar, Cancelar, Sí, No…) los traduce Qt; instale `qttranslations5-l10n` para tenerlos en su idioma.

## Qué se traduce y qué no

- Se traducen todos los menús, diálogos, avisos, la bitácora, el acta de adquisición y los reportes HTML.
- **No** se traducen los nombres de archivos que genera el programa (`bitacora.log`, `manifiesto_hashes.csv`, `hashes.sha256`, carpeta `Bitacoras_Forenses`). Así los scripts y procedimientos de verificación funcionan igual en cualquier idioma.
- *Certificación Digital Hash* es el nombre de una herramienta y no se traduce.

## Cómo funcionan las traducciones

- El texto original está en español de México, dentro del código, marcado con `_("…")`.
- Cada idioma es un archivo JSON en `idiomas/<código>.json` con pares `"texto original": "traducción"`.
- Si falta una traducción, se muestra el texto original; el programa nunca falla por eso.
- Las variantes regionales (`en_GB`, `es_ES`, `es_419`) solo guardan las diferencias.

## Corregir una traducción

1. Abra `idiomas/<código>.json` y busque el texto.
2. Cambie solo el lado derecho (la traducción).
3. Respete los marcadores: `{n}`, `{path}`, `%s`, `%d`, `\n` y las etiquetas HTML (`<b>`, `<br>`…) deben quedar iguales.
4. Revise:

```bash
python3 idiomas/revisar_traducciones.py fr_FR
```

5. Envíe el cambio con un *Pull Request* (vea [CONTRIBUTING.md](https://github.com/hfuentese/hf-file-explorer/blob/main/CONTRIBUTING.md)).

## Agregar un idioma nuevo

1. Cree una plantilla con todos los textos:

```bash
python3 idiomas/revisar_traducciones.py --plantilla idiomas/it_IT.json
```

2. Traduzca los valores vacíos y cambie `"@language"` por el código (por ejemplo, `it_IT`).
3. Agregue el idioma a `LANGUAGES` en `i18n.py`, con su nombre en su propio idioma: `"it_IT": ("Italiano", None)`.
4. Revise con `python3 idiomas/revisar_traducciones.py it_IT` y envíe el *Pull Request*.

Las pruebas automáticas de GitHub revisan todas las traducciones en cada cambio.
