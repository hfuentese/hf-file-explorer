# 14. Temas (y temas de Directory Opus)

HF File Explorer cambia los colores de toda la ventana con **temas**: fondo, lista de archivos, carpetas, archivos ocultos, selección, árbol de carpetas, encabezados de columna, pestañas, barra de menús, barras, botones, ayudas emergentes e **iconos**. Un tema también puede cambiar la fuente de la lista de archivos.

Los iconos de la barra y de los menús se dibujan con el color del tema, así que se leen bien tanto en temas claros como oscuros.

## Elegir un tema

*Ver → Tema* muestra todos los temas. El que elija se guarda para la próxima vez.

| Tema | Descripción |
|---|---|
| **Sistema** | El que viene de fábrica: HF Azul, claro u oscuro igual que el equipo (Ubuntu o Windows) |
| **HF Azul** / **HF Azul oscuro** | El tema base, con el aspecto de la familia de HexaForensic y BioClave |
| **Claro** / **Oscuro** | Los temas de las versiones anteriores a la 1.12 |
| **Windows 11 claro** / **Windows 11 oscuro** | Colores parecidos al Explorador de Windows 11 |
| **Dracula**, **Nord**, **Solarized claro** | Paletas populares de programadores |
| **Alto contraste** | Negro, blanco, amarillo y cian, para ver mejor |
| **Mis temas** | Los que usted creó o importó |

![Tema Dracula](https://raw.githubusercontent.com/hfuentese/hf-file-explorer/main/docs/img/tema_dracula.png)

## Administrar temas

*Ver → Tema → Administrar temas…* abre una lista con una **miniatura** de cada tema:

- **Aplicar** (o doble clic): usa el tema.
- **Duplicar y editar…**: hace una copia de cualquier tema (también de los incluidos) y abre el editor.
- **Editar…** / **Eliminar**: solo para sus temas.
- **Importar archivo…**: un `.dlt` de Directory Opus o un `.hftema` de este programa.
- **Importar desde enlace…**: pegue el enlace directo al archivo y el programa lo descarga.
- **Exportar…**: guarda el tema como `.hftema` para compartirlo o pasarlo a otro equipo (sirve igual en Linux y en Windows).
- **Buscar temas en internet**: abre la galería de temas de Directory Opus.

![Administrar temas](https://raw.githubusercontent.com/hfuentese/hf-file-explorer/main/docs/img/temas.png)

El **editor** muestra cada elemento con su color: haga clic en el color para cambiarlo. También puede marcar si el tema es oscuro y elegir la fuente de la lista de archivos. La miniatura de arriba se actualiza al momento.

> Si un color de texto queda casi igual que su fondo, el programa lo corrige solo (lo cambia a blanco o negro) para que siempre se pueda leer.

## Usar temas de Directory Opus

La comunidad de Directory Opus comparte temas gratis en **[resource.dopus.com → Themes](https://resource.dopus.com/c/themes/24)**. Por ejemplo, [Windows 11 Explorer Style](https://resource.dopus.com/t/windows-11-explorer-style/51283).

1. Abra el tema que le guste y descargue el archivo **.dlt** adjunto.
2. En HF File Explorer: *Ver → Tema → Importar tema…* y elija el `.dlt`.
   O copie el enlace del archivo (clic derecho sobre el adjunto → *Copiar enlace*) y use **Importar desde enlace…**.
3. El tema queda en **Mis temas**. El programa pregunta si quiere aplicarlo ya.

### Qué se convierte

Un `.dlt` es un archivo ZIP con un `theme.xml`. El convertidor lee:

| Directory Opus | HF File Explorer |
|---|---|
| Fondo y texto de la lista de archivos | Lista de archivos |
| Texto de carpetas | Carpetas |
| Archivos seleccionados | Selección |
| Árbol de carpetas | Árbol de carpetas |
| Encabezados de columna | Encabezados |
| Pestañas de carpetas | Pestañas |
| Barra de herramientas y de estado | Barras |
| Ayudas emergentes | Ayudas emergentes |
| Fuente de la lista de archivos | Fuente de la lista |

Lo que el tema de Opus no trae se completa con el tema claro u oscuro, según el fondo. **No** se importan los iconos, los botones ni las barras de herramientas de Opus, porque son propios de ese programa. Al pasar el mouse sobre un tema importado se ve cuántos colores se reconocieron y de dónde vino.

## Dónde se guardan

Sus temas son archivos `.hftema` (texto JSON) en:

- **Linux**: `~/.config/hf-file-explorer/temas/`
- **Windows**: `%LOCALAPPDATA%\hf-file-explorer\temas\`

Puede copiarlos de un equipo a otro.
