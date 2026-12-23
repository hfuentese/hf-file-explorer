# 9. Preferencias

*Ver → Preferencias…* (**Ctrl+,**)

![Preferencias](https://raw.githubusercontent.com/hfuentese/hf-file-explorer/main/docs/img/preferencias.png)

## Idioma / Language

| Opción | Predeterminado | Efecto |
|---|---|---|
| Idioma de la interfaz | Automático (idioma del sistema) | Español (México, Latinoamérica, España), English (US, UK), Português, Français, Deutsch, Русский o 简体中文. Se aplica al reiniciar el programa, que se ofrece a hacerlo |

También está en *Ver → 🌐 Idioma / Language*. Vea [Idiomas y traducciones](Idiomas).

## Adquisición forense y bitácoras

| Opción | Predeterminado | Efecto |
|---|---|---|
| Registrar bitácora general de toda la actividad | Desactivado | Bitácora de toda la actividad del programa, sellada con SHA-256 al cerrarla |
| Carpeta de bitácoras | `~/Documentos/Bitacoras_Forenses` | Dónde se guardan las bitácoras generales y las de cada unidad |

Vea [Copia forense, extracción forense, actas y bitácoras](Copia-y-extracción-forense).

## Unidades externas: memorias USB, CD/DVD, discos duros y tarjetas

| Opción | Predeterminado | Efecto |
|---|---|---|
| Detectar unidades externas al conectarlas y abrirlas aquí | Activado | Vigila las unidades y las abre en una pestaña nueva |
| Abrir en (pestaña nueva) | **Panel 1** | En qué panel se abre la unidad al conectarla: Panel 1, Panel 2 o el panel activo |
| Preguntar qué hacer al conectar una unidad | **Activado** | Muestra el diálogo «Unidad conectada» (solo lectura, extracción o copia forense). Si se desactiva, la unidad se abre directamente en solo lectura en el panel elegido |
| Proteger la unidad como SOLO LECTURA | **Activado** | Bloquea en la aplicación cualquier escritura en la unidad |
| Montar en solo lectura a nivel sistema | Desactivado | Monta con `ro`; ningún programa puede escribir |
| Vigilar en segundo plano (iniciar con la sesión) | Desactivado | Inicio automático, ícono en la bandeja y apertura al conectar |
| No abrir también el explorador de Ubuntu | Desactivado | Cambia el ajuste `automount-open` de GNOME |
| Desactivar / reactivar automontaje | — | Cambia el ajuste `automount` de GNOME y muestra su estado |

Vea [Unidades externas y protección](Unidades-externas-y-protección).

## Favoritos

| Opción | Predeterminado |
|---|---|
| Corazón ♡ junto a las carpetas: Siempre / Al pasar el mouse / Solo en favoritos | Siempre |
| Abrir el favorito con un solo clic | Activado |

## Listas de archivos

| Opción | Predeterminado | Efecto |
|---|---|---|
| Carpetas expandibles dentro de los paneles | Desactivado | Flecha para desplegar subcarpetas sin entrar en ellas |
| Sangría de carpetas expandibles | 18 px | |
| Espaciado de filas | Normal | Compacto, Normal o Amplio |
| Mostrar enlaces simbólicos en negrita | Activado | |
| Atenuar archivos ocultos | Activado | Solo cuando se muestran (Ctrl+H) |

## Árbol de carpetas

| Opción | Predeterminado |
|---|---|
| Sangría | 16 px |

## Visor y metadatos: lista de exclusión

Un patrón por línea. Se compara con el **nombre** o con la **ruta completa** (ej. `/mnt/evidencia/*`). Los archivos que coinciden **no se leen** en el visor, en Metadatos (exiftool) ni en el hash automático.

Predeterminado: `*.iso`, `*.e01`, `*.ex01`, `*.dd`, `*.vmdk`, `*.vdi`, `*.vhd`, `*.vhdx`.

## Hash

| Opción | Predeterminado |
|---|---|
| Cálculo automático del panel Hash hasta | 200 MB |

## Otras opciones fuera de Preferencias

| Opción | Dónde |
|---|---|
| Tema (Sistema, HF Azul, Claro, Oscuro…) | *Ver → Tema* |
| Diseños de columnas, diseños guardados y bloqueo de paneles | *Ver → Diseño de columnas* |
| Mostrar archivos ocultos | *Ver* o Ctrl+H |
| Nombre del perito en los reportes | *Herramientas forenses → Datos del perito para reportes…* |
| Protección de unidades | Escudo 🛡 de la barra de estado |
| Opciones de Certificación Digital Hash | Menú *Opciones* de su ventana |
