<p align="center">
  <img src="iconos/hf-file-explorer-128.png" width="112" alt="Icono de HF File Explorer">
</p>

<h1 align="center">HF File Explorer</h1>

<p align="center">
  <b>El explorador de archivos seguro para Ubuntu y Windows.</b><br>
  Doble panel · hash de un clic · tus memorias USB protegidas · 10 idiomas
</p>

<p align="center">
  <a href="https://github.com/hfuentese/hf-file-explorer/releases/latest"><img src="https://img.shields.io/github/v/release/hfuentese/hf-file-explorer?label=descargar&color=1d4ed8" alt="Descargar"></a>
  <a href="https://github.com/hfuentese/hf-file-explorer/actions/workflows/pruebas.yml"><img src="https://github.com/hfuentese/hf-file-explorer/actions/workflows/pruebas.yml/badge.svg" alt="Pruebas"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/licencia-GPL%20v3-blue.svg" alt="Licencia GPL v3"></a>
</p>

![Ventana principal con el tema HF Azul](docs/img/principal.png)

**HF File Explorer** forma parte de **Hexa Forensic Framework**, la familia de herramientas forenses de [hexaforensic.com](https://hexaforensic.com): HexaForensic, HF File Explorer y BioClave. Cada programa funciona por separado y se pasan información con [paquetes `.hfx`](docs/15-intercambio.md).

> **English:** HF File Explorer is a free dual-pane file explorer for Ubuntu that opens USB drives read-only, calculates hashes, makes verified and bit-by-bit copies, and speaks 10 languages. Choose *View → Language* after installing.

---

## ¿Qué es?

Un explorador de archivos de doble panel, inspirado en Directory Opus, que además **cuida tus archivos**:

- 🛡 **Tus memorias USB, discos y CD/DVD se abren protegidos** en solo lectura: nada se borra ni se modifica por accidente. Un escudo siempre visible te dice si la protección está activa.
- #️⃣ **Hash en un clic** (MD5, SHA1, CRC32, SHA-256, SHA-384, SHA-512) con *Certificación Digital Hash* integrada: marca archivos idénticos y genera reportes.
- ✅ **Copia verificada**: cada archivo copiado se compara con su original.
- 🔍 **Al conectar una unidad** te pregunta qué hacer: solo explorar, **extraer los archivos con hash** o hacer una **copia exacta bit a bit** (imagen `.dd` o clon), con acta y bitácora.
- 🗂 **Dos paneles con pestañas** y paneles que se mueven a donde quieras: Favoritos, Carpetas, Visor, Propiedades, Metadatos y Hash.
- 🔐 Editor de permisos, metadatos internos (exiftool) y aviso cuando la extensión de un archivo no coincide con su contenido.
- 📦 **Copia de entrega con cadena de custodia**: borra de forma segura la memoria USB de entrega, copia conservando fechas y horas, calcula y verifica hashes y graba el acta en la memoria y en el origen.
- 💽 **Panel Unidades**: tus memorias USB, discos y CD/DVD siempre a la vista; un clic y se abren.
- 🎨 **10 idiomas y temas**: HF Azul, claro, oscuro, Windows 11, Dracula, Nord, alto contraste… y puedes **importar temas de Directory Opus** (.dlt) o crear los tuyos.

Creado por **M.C. Héctor Fuentes Estolano**, Perito en Informática Forense · [hectorfe.com](https://hectorfe.com)

## Idiomas

| | | |
|---|---|---|
| Español (México) | Español (Latinoamérica) | Español (España) |
| English (United States) | English (United Kingdom) | Português (Brasil) |
| Français | Deutsch | Русский |
| 简体中文 | | |

El programa usa el idioma del sistema. Para cambiarlo: **Ver → 🌐 Idioma / Language** o **Preferencias → Idioma**. ¿Quiere agregar su idioma o mejorar una traducción? Vea [Idiomas y traducciones](docs/12-idiomas.md).

| English | 简体中文 |
|---|---|
| ![HF File Explorer in English](docs/img/principal_en.png) | ![HF File Explorer 中文界面](docs/img/principal_zh.png) |

## Instalación rápida

**Ubuntu / Linux**

```bash
sudo apt install ./hf-file-explorer_1.12_all.deb
```

**Windows 10 / 11** — descargue `hf-file-explorer_1.12_windows_setup.exe` y ábralo. Se instala solo para su usuario (no pide permisos de administrador). Vea [qué funciona en Windows](docs/13-windows.md).

Descargue el `.deb` o el instalador de Windows de la [**última versión**](https://github.com/hfuentese/hf-file-explorer/releases/latest). Si tenía instalado *Explorador Forense* o *Explorador Dual Forense*, este paquete lo reemplaza y conserva su configuración y favoritos; los comandos anteriores siguen funcionando.

Para construir el paquete desde el código:

```bash
./construir_deb.sh
```

Más detalles en [Instalación](docs/01-instalacion.md).

## Documentación

| # | Tema | Archivo |
|---|------|---------|
| 1 | Instalación, requisitos y desinstalación | [docs/01-instalacion.md](docs/01-instalacion.md) |
| 2 | Interfaz, paneles móviles y diseños de columnas | [docs/02-interfaz-y-paneles.md](docs/02-interfaz-y-paneles.md) |
| 3 | Navegación y operaciones con archivos | [docs/03-navegacion-y-operaciones.md](docs/03-navegacion-y-operaciones.md) |
| 4 | Permisos y propietario | [docs/04-permisos-y-propietario.md](docs/04-permisos-y-propietario.md) |
| 5 | Herramientas forenses | [docs/05-herramientas-forenses.md](docs/05-herramientas-forenses.md) |
| 6 | Certificación Digital Hash (integrada) | [docs/06-certificacion-digital-hash.md](docs/06-certificacion-digital-hash.md) |
| 7 | Unidades externas y protección en solo lectura | [docs/07-unidades-externas-y-proteccion.md](docs/07-unidades-externas-y-proteccion.md) |
| 8 | Favoritos | [docs/08-favoritos.md](docs/08-favoritos.md) |
| 9 | Preferencias | [docs/09-preferencias.md](docs/09-preferencias.md) |
| 10 | Atajos de teclado | [docs/10-atajos-de-teclado.md](docs/10-atajos-de-teclado.md) |
| 11 | Copia forense, extracción forense, actas y bitácoras | [docs/11-adquisicion-forense-y-bitacoras.md](docs/11-adquisicion-forense-y-bitacoras.md) |
| 12 | Idiomas y traducciones | [docs/12-idiomas.md](docs/12-idiomas.md) |
| 13 | HF File Explorer en Windows | [docs/13-windows.md](docs/13-windows.md) |
| 14 | Temas (y temas de Directory Opus) | [docs/14-temas.md](docs/14-temas.md) |
| 15 | Intercambio con HexaForensic y BioClave | [docs/15-intercambio.md](docs/15-intercambio.md) |
| — | Historial de cambios (1.0 → 1.10) | [CHANGELOG.md](CHANGELOG.md) |
| — | Wiki: estado actual, hoja de ruta y preguntas frecuentes | [Wiki](https://github.com/hfuentese/hf-file-explorer/wiki) |

## Capturas

| Al conectar una unidad | Copia forense bit a bit |
|---|---|
| ![Unidad conectada](docs/img/unidad_conectada.png) | ![Copia forense](docs/img/copia_forense_resultado.png) |

| Unidad abierta en modo protegido | Certificación Digital Hash |
|---|---|
| ![USB protegida](docs/img/usb_protegida.png) | ![Certificación Digital Hash](docs/img/certificacion_digital_hash.png) |

| Metadatos y firma del archivo | Editor de permisos |
|---|---|
| ![Metadatos](docs/img/metadatos.png) | ![Permisos](docs/img/permisos.png) |

## Estructura del repositorio

```
HFFileExplorer.py          Programa principal (PyQt5)
i18n.py                    Sistema de idiomas
plataforma.py              Lo que cambia entre Linux y Windows
windows/                   Instalador de Windows (Inno Setup), icono .ico y diagnóstico
idiomas/                   Traducciones (un .json por idioma) y revisar_traducciones.py
forense_adquisicion.py     Copia forense, extracción forense, actas y bitácoras
adquisicion_helper.py      Auxiliar que lee el dispositivo bit a bit (se ejecuta con pkexec cuando hace falta)
certificacion_core.py      Núcleo de Certificación Digital Hash (cálculo, idénticos, exportación)
certificacion_hash.py      Ventana integrada de Certificación Digital Hash
construir_deb.sh           Construye el paquete .deb
instalar.sh / desinstalar.sh   Instalación solo para el usuario actual (sin .deb)
hf-file-explorer.svg       Icono (y en iconos/, versiones PNG)
paquete/                   Lanzador, ficha AppStream, manual (man) y copyright del paquete
docs/                      Documentación y capturas
tests/                     Pruebas automáticas (python3 -m unittest discover -s tests)
.github/                   Plantillas de Issues y Pull Requests, y GitHub Actions (pruebas y .deb)
```

## Cómo contribuir

¡Las mejoras son bienvenidas! Puede reportar errores, proponer funciones o enviar cambios:

- **Errores y propuestas**: abra un [Issue](https://github.com/hfuentese/hf-file-explorer/issues/new/choose).
- **Ideas y preguntas**: use [Discussions](https://github.com/hfuentese/hf-file-explorer/discussions).
- **Traducciones**: corrija o agregue un idioma editando `idiomas/*.json` (vea [Idiomas y traducciones](docs/12-idiomas.md)).
- **Código o documentación**: haga un *fork*, cree una rama y envíe un *Pull Request*. Lea antes [CONTRIBUTING.md](CONTRIBUTING.md), sobre todo las **reglas forenses** (nunca escribir en el origen, respetar la protección, no alterar fechas).
- **Problemas de seguridad o de integridad de la evidencia**: repórtelos en privado (vea [SECURITY.md](SECURITY.md)).

Participar implica aceptar el [Código de conducta](CODE_OF_CONDUCT.md).

## Aviso para uso pericial

- La copia forense **solo lee** el dispositivo de origen. Se recomienda **desmontarlo** antes de copiar; el diálogo lo ofrece de forma predeterminada.
- La protección en solo lectura del programa **no sustituye** a un bloqueador de escritura físico. Con evidencia original, active también **«Montar en solo lectura a nivel sistema»** y, de preferencia, desactive el automontaje de Ubuntu (vea [Unidades externas](docs/07-unidades-externas-y-proteccion.md)).

## Licencia

HF File Explorer es **software libre**: puede usarlo, estudiarlo, modificarlo y redistribuirlo bajo los términos de la **GNU General Public License, versión 3 o posterior** (GPL-3.0-or-later). Vea [LICENSE](LICENSE).

Copyright © 2026 M.C. Héctor Fuentes Estolano.

Se distribuye con la esperanza de que sea útil, pero **sin ninguna garantía**. Quien lo use en peritajes es responsable de validar sus resultados con los procedimientos de su laboratorio.

Certificación Digital Hash es una reimplementación independiente inspirada en HashMyFiles de NirSoft; no está afiliada a NirSoft. El flujo de trabajo de doble panel está inspirado en Directory Opus; no está afiliado a GP Software.
