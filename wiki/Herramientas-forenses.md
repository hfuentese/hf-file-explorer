# 5. Herramientas forenses

Todas están en el menú **Herramientas forenses** y en los paneles de herramientas.

## Lectura sin alterar la fecha de acceso

El cálculo de hash, la vista previa, los metadatos, la búsqueda por contenido y la copia leen los archivos con la opción **`O_NOATIME`** cuando el sistema lo permite, normalmente en archivos de su propiedad o al ejecutarse como administrador. Así no se altera la fecha de **último acceso (atime)**.

## Certificación Digital Hash (F10)

Es la herramienta principal para calcular hashes de archivos y carpetas: MD5, SHA1, CRC32, SHA-256, SHA-384 y SHA-512, con marca de idénticos y reportes. Tiene su propio documento: [Certificación Digital Hash](Certificación-Digital-Hash).

## Panel Hash (Ctrl+3)

Calcula el hash del archivo seleccionado sin abrir ninguna ventana:

- Casillas **MD5**, **SHA-1** y **SHA-256**, con barra de avance.
- **Cálculo automático al seleccionar**, para archivos hasta el tamaño fijado en Preferencias (200 MB de inicio).
- El botón **Calcular** sirve para archivos más grandes.
- **Comparar**: pegue un hash; el panel indica **✔ Coincide (algoritmo)** o **✘ No coincide**.
- **Copiar** y **Certificación Digital Hash…**, que abre la selección completa en Certificación Digital Hash.

## Copia verificada con SHA-256 (Shift+F5)

Copia al otro panel calculando el SHA-256 del original **mientras lo lee**. Luego calcula el SHA-256 de la copia y los compara. Conserva las fechas de los archivos.

Al terminar muestra una tabla con origen, destino, tamaño, SHA-256 y resultado (**Coincide** / **NO COINCIDE**), que se puede **exportar a CSV** para la cadena de custodia.

## Listado forense de carpeta (Ctrl+E)

![Listado forense](https://raw.githubusercontent.com/hfuentese/hf-file-explorer/main/docs/img/hash_listado.png)

Recorre la carpeta del panel activo. Tiene dos modos:

- **Sí**: incluye subcarpetas y calcula MD5, SHA-1 y SHA-256.
- **No**: solo lista esa carpeta, sin hashes.

Columnas: ruta, nombre, tipo, tamaño en bytes, modificado (mtime), último acceso (atime), cambio de metadatos (ctime), permisos, propietario, MD5, SHA-1, SHA-256 y nota.

Exportación:

- **CSV** (UTF-8, se abre bien en Excel).
- **Reporte HTML** con encabezado: perito, herramienta y versión, fecha de generación con zona horaria, equipo, usuario del sistema, origen y algoritmos.
- **Archivo de sumas** `.md5`, `.sha1` o `.sha256`, que se puede verificar con `md5sum -c`, `sha1sum -c` o `sha256sum -c`.
- **Copiar seleccionados**, tabulado para pegar en un documento.

El nombre del perito que aparece en los reportes se configura en *Herramientas forenses → Datos del perito para reportes…*.

## Propiedades y metadatos

### Ventana de propiedades (Alt+Enter)

Muestra:

- nombre, ubicación y tipo (por contenido y MIME);
- tamaño (en carpetas, el total con número de archivos y subcarpetas);
- **creación (birth)**, modificación, último acceso y cambio de metadatos, con zona horaria;
- permisos, propietario con UID/GID, inodo, enlaces duros, dispositivo y su acceso.

Botones: *Editar permisos…*, *Calcular hash…* y *Copiar al portapapeles*.

### Panel Metadatos (Ctrl+2)

![Metadatos](https://raw.githubusercontent.com/hfuentese/hf-file-explorer/main/docs/img/metadatos.png)

- **Sistema de archivos**: archivo, creación (birth), mtime, atime, ctime, tamaño, permisos, UID/GID, inodo, enlaces, dispositivo y destino del enlace.
- **Firma del archivo**: el tipo por **contenido** y el tipo por **extensión**. Si no coinciden, muestra **⚠ La extensión NO coincide con el contenido** (por ejemplo, una imagen PNG renombrada a `.pdf`). También muestra los **primeros 16 bytes** en hexadecimal.
- **Metadatos internos** con **exiftool**: EXIF de fotos (cámara, fecha original, GPS), PDF, documentos de Office, audio y video. Si exiftool no está instalado, se usa Pillow para imágenes, si está disponible.
- Botones **Copiar** y **Exportar TXT** (con encabezado de perito y fecha).

## Vista previa (F3)

- **Imágenes**: escaladas, con su resolución. Se respeta la orientación EXIF.
- **Texto**: primeros 256 KB.
- **Binarios**: vista hexadecimal de los primeros 4 KB, útil para revisar la firma real.
- **Lista de exclusión**: los archivos que coinciden (de inicio `*.iso`, `*.e01`, `*.ex01`, `*.dd`, `*.vmdk`, `*.vdi`, `*.vhd`, `*.vhdx`) no se leen en el visor, en Metadatos ni en el hash automático, para no tocar imágenes forenses por accidente. Se configura en [Preferencias](Preferencias).

## Búsqueda, incluir subcarpetas y comparación

Vea [Navegación y operaciones](Navegación-y-operaciones): búsqueda por nombre y contenido (Ctrl+F), incluir subcarpetas (Ctrl+Shift+F) y comparar paneles (Ctrl+K).

## Panel protegido

El candado de cada panel bloquea cualquier escritura en la carpeta que muestra. Vea [Unidades externas y protección](Unidades-externas-y-protección).
