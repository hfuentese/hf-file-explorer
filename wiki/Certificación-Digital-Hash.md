# 6. Certificación Digital Hash (integrada)

![Certificación Digital Hash](https://raw.githubusercontent.com/hfuentese/hf-file-explorer/main/docs/img/certificacion_digital_hash.png)

**Certificación Digital Hash** es la herramienta de cálculo de hashes del mismo autor, una reimplementación para Linux inspirada en HashMyFiles de NirSoft. Viene integrada en el explorador con **el mismo núcleo de cálculo** (`certificacion_core.py`), así que los resultados, los formatos de exportación y la configuración son los mismos que en la aplicación independiente.

## Cómo abrirla

| Desde | Cómo |
|---|---|
| Archivos o carpetas seleccionados | **F10** o **Ctrl+Shift+H** (*Herramientas forenses → Certificación Digital Hash*) |
| Barra de herramientas | Botón **Cert. Digital Hash** |
| Ventana vacía | *Herramientas forenses → Certificación Digital Hash (ventana vacía)* |
| Panel Hash | Botón **Certificación Digital Hash…** |
| Búsqueda | Botón **Certificación Digital Hash de resultados…** |
| Ventana de propiedades | Botón **Calcular hash…** |

Es una ventana independiente: se puede dejar abierta mientras navega. Lo que vaya enviando se **agrega a la misma lista**.

## Algoritmos

**MD5, SHA1, CRC32, SHA-256, SHA-512 y SHA-384.** Se eligen en *Opciones → Tipos de hash*. Al cambiar la selección, la lista se vuelve a calcular.

## Menú Archivo

| Opción | Atajo |
|---|---|
| Agregar archivos… | F2 |
| Agregar carpeta… (con o sin subcarpetas) | F3 |
| Agregar archivos de un proceso… (ejecutable y librerías cargadas) | F4 |
| Agregar por comodín… (ej. `/home/usuario/*.jpg`, profundidad 0–10 o infinita) | F6 |
| Limpiar todo | Ctrl+X |
| Quitar de la lista | Supr |
| Eliminar archivos seleccionados del disco… | Ctrl+Shift+Supr |
| Mover a la papelera… | Shift+Supr |
| Guardar elementos seleccionados… | Ctrl+S |
| Ir a la carpeta en el explorador | — |
| Abrir en el sitio web de VirusTotal (envía solo el SHA-256, no el archivo) | Ctrl+R |
| Propiedades | Alt+Enter |

> Eliminar y mover a la papelera **respetan la protección**: no funcionan sobre unidades o carpetas protegidas.

## Menú Editar

| Opción | Atajo |
|---|---|
| Buscar… (siguiente/anterior, con opción de mayúsculas) | Ctrl+F |
| Copiar elementos seleccionados (tabulado) | Ctrl+C |
| Pegar archivos copiados (desde el explorador o el de Ubuntu) | Ctrl+V |
| Copiar MD5 / SHA1 / CRC32 / SHA-256 | F7 / F8 / F9 / F11 |
| Copiar SHA-384 / SHA-512 | Ctrl+F7 / Ctrl+F8 |
| Seleccionar todo / Deseleccionar | Ctrl+A / Ctrl+D |

## Menú Ver

- Mostrar líneas de cuadrícula, información emergente y filas pares/impares marcadas.
- **Reporte HTML** de todos los elementos o solo de los seleccionados.
- **Elegir columnas…**: visibilidad, orden y ancho.
- **Ajustar columnas** (Ctrl++) y **ajustar columnas y encabezados** (Shift++).
- **Actualizar (recalcular)** (F5).

## Menú Opciones

- **Tipos de hash** y **formato de CRC32** (hexadecimal o decimal).
- **Carpetas al arrastrar o pegar**: solo la carpeta base, o la carpeta base y todas sus subcarpetas.
- Mostrar la hora en **GMT**.
- **Marcar el hash que está en el portapapeles**: si copia un hash desde un dictamen, un correo o un acta, la fila con ese hash se pinta de **amarillo**.
- **Marcar hashes idénticos**: los archivos con el mismo contenido (mismo tamaño y hash) se pintan del mismo color y la columna *Idéntico* indica su grupo.
- Hashes en **mayúsculas**.
- **Extraer información de versión** de ejecutables de Windows (`.exe`, `.dll`).
- Línea de encabezado en CSV/tabulado, y avance del hash en vivo.
- Fuente monoespaciada para los hashes, otra fuente o la predeterminada.
- Siempre visible.

## Columnas disponibles

Nombre, MD5, SHA1, CRC32, SHA-256, SHA-512, SHA-384, Ruta completa, Modificado, **Creado** (fecha real de creación vía statx), Tamaño, Versión de archivo, Versión de producto, Idéntico, Extensión, Atributos, Cambio de entrada (ctime), Inicio del hash, Fin del hash, Duración del hash, ID de proceso, Nombre de proceso y Ruta de proceso.

## Formatos de exportación (Ctrl+S)

| Formato | Extensión |
|---|---|
| Archivo de texto (un bloque por archivo) | `.txt` |
| Texto delimitado por tabuladores | `.txt` |
| Tabla de texto (columnas alineadas) | `.txt` |
| HTML horizontal (filas de idénticos coloreadas) | `.html` |
| HTML vertical (una tabla por archivo) | `.html` |
| XML | `.xml` |
| Delimitado por comas (CSV) | `.csv` |

Solo se exportan las columnas visibles. Si no hay nada seleccionado, se exporta la lista completa.

## Otras funciones

- **Arrastrar y soltar** archivos y carpetas a la lista, desde los paneles o desde otras aplicaciones.
- **Doble clic** en una fila: propiedades con todos los valores, listos para copiar.
- **Clic derecho**: guardar, copiar, copiar cada hash, reportes HTML, ir a la carpeta, VirusTotal, propiedades, actualizar y detener.
- **Barra de estado**: número de archivos y seleccionados, avance del cálculo y número de grupos de idénticos.
- El botón **Detener** cancela el cálculo en curso.
- La configuración (columnas, tipos de hash, opciones y tamaño de ventana) se guarda en `~/.config/certificaciondigital/CertificacionDigital.cfg`, el mismo archivo de la aplicación independiente.
- Los hashes se verificaron contra `md5sum`, `sha256sum` y CRC32 de zlib.
