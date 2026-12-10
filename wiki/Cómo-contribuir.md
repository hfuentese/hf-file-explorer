# Cómo contribuir a HF File Explorer

¡Gracias por querer mejorar HF File Explorer! Este proyecto es software libre (GPL-3.0 o posterior). Cualquier persona puede reportar errores, proponer mejoras o enviar cambios.

## Formas de ayudar

| Quiero… | Cómo |
|---|---|
| Reportar un error | Abra un **Issue** con la plantilla *Reporte de error* |
| Proponer una función | Abra un **Issue** con la plantilla *Propuesta de mejora* |
| Preguntar o comentar ideas | Use **Discussions** (si está activado) |
| Corregir documentación | Edite el archivo en GitHub y envíe un *Pull Request* |
| Traducir o corregir un idioma | Edite `idiomas/<código>.json` (vea [docs/12-idiomas.md](https://github.com/hfuentese/hf-file-explorer/blob/main/Idiomas)) |
| Programar una mejora | Siga los pasos de abajo |

## Preparar el entorno (Ubuntu 24.04)

```bash
sudo apt install python3-pyqt5 qttranslations5-l10n libimage-exiftool-perl udisks2 \
                 python3-pyflakes lintian appstream
git clone https://github.com/hfuentese/hf-file-explorer.git
cd hf-file-explorer
python3 HFFileExplorer.py
```

## Flujo de trabajo

1. Haga un **fork** del repositorio (botón *Fork* en GitHub).
2. Cree una rama con un nombre descriptivo:
   ```bash
   git checkout -b mejora/exportar-pdf
   ```
3. Haga sus cambios. Mantenga cada *Pull Request* enfocado en **un solo tema**.
4. Antes de enviar, verifique:
   ```bash
   python3 -m pyflakes *.py tests/*.py          # sin advertencias
   python3 idiomas/revisar_traducciones.py      # traducciones sin problemas
   python3 -m unittest discover -s tests -v       # todas las pruebas pasan
   ./construir_deb.sh && lintian hf-file-explorer_*_all.deb
   ```
5. Describa el cambio en `CHANGELOG.md`, en una sección **«Sin publicar»** al inicio.
6. Envíe un **Pull Request** hacia la rama `main` y llene la plantilla. Las pruebas automáticas (GitHub Actions) se ejecutan solas.

## Reglas importantes para un proyecto forense

Estas reglas existen porque el programa se usa con **evidencia**. Un *Pull Request* que las rompa no se puede aceptar.

1. **Nunca escribir en el origen.** La copia forense, la extracción, el hash, la vista previa y los metadatos solo **leen**.
2. **Respetar la protección.** Toda operación que escriba, mueva, borre, renombre o cambie permisos debe pasar por `guard()` y respetar las unidades y paneles protegidos.
3. **No alterar fechas.** Lea con `O_NOATIME` cuando sea posible (vea `open_noatime()`), y conserve las fechas al copiar (`shutil.copystat`).
4. **Los hashes deben ser verificables** con las herramientas estándar (`md5sum`, `sha256sum -c`). Si toca el cálculo, agregue una prueba que lo compare con `hashlib`.
5. **No enviar datos a internet** sin una acción explícita del usuario. La única excepción actual es abrir VirusTotal, que solo envía el hash.
6. **Registrar en la bitácora** las operaciones nuevas que modifiquen archivos (`self.audit(...)`).
7. **Nada de datos reales de casos** en capturas, pruebas o ejemplos.

## Estilo de código

- Python 3 y PyQt5, sin dependencias nuevas obligatorias. Si una función necesita un programa externo, debe ser **opcional** y estar indicada en `Recommends` del paquete.
- El texto original de la interfaz se escribe **en español** y se marca para traducir con `_("…")` (importado de `i18n`). Use marcadores con nombre en vez de pegar frases: `_("Copiados {n} archivos").format(n=n)`, nunca `_("Copiados ") + str(n)`.
- Los valores que se guardan en la configuración o en archivos (nombres de archivo, claves) **no** se traducen; si además se muestran, use `N_("…")` para el valor y `_()` solo al mostrarlo.
- Si agrega textos nuevos, tradúzcalos a todos los idiomas que pueda; `idiomas/revisar_traducciones.py` le dice cuáles faltan. Los que falten se muestran en español hasta que alguien los traduzca.
- La documentación se escribe **en español**.
- Líneas de hasta 120 caracteres, nombres claros y comentarios donde la lógica forense no sea obvia.
- Cada archivo de código nuevo lleva al inicio:
  ```python
  # SPDX-License-Identifier: GPL-3.0-or-later
  ```

## Estructura del código

| Archivo | Contenido |
|---|---|
| `HFFileExplorer.py` | Ventana principal, paneles, operaciones, unidades, favoritos, preferencias |
| `forense_adquisicion.py` | Copia forense, extracción forense, actas y bitácoras |
| `adquisicion_helper.py` | Lectura bit a bit del dispositivo (se ejecuta con pkexec cuando hace falta) |
| `certificacion_core.py` | Núcleo de Certificación Digital Hash (sin interfaz) |
| `certificacion_hash.py` | Ventana de Certificación Digital Hash |
| `i18n.py` | Idiomas: carga las traducciones y define `_()` |
| `idiomas/` | Un archivo `.json` por idioma y la herramienta para revisarlos |
| `tests/` | Pruebas automáticas |
| `docs/` | Documentación para usuarios |

## Versiones

- La versión está en `APP_VERSION`, en `HFFileExplorer.py`.
- Para publicar una versión nueva, el mantenedor actualiza `APP_VERSION`, `CHANGELOG.md` y la ficha en `paquete/*.metainfo.xml` y sube el cambio a `main`. GitHub Actions detecta la versión nueva, crea la etiqueta `vX.Y` y el *Release* con el `.deb` y las notas de esa versión del `CHANGELOG.md`.

## Licencia de las contribuciones

Al enviar una contribución, usted acepta que se publique bajo la licencia **GPL-3.0 o posterior**, la misma del proyecto.
