# Historial de cambios

Todas las versiones de **HF File Explorer** (llamado *Explorador Forense* en la 1.7 y *Explorador Dual Forense* hasta la 1.6), de la más reciente a la primera.
Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/).

---

## [1.13.1] — 2026-12-28

### Agregado
- **Lectura y escritura** al conectar una unidad: nueva opción en el aviso «Unidad conectada», en el panel *Unidades* y en el menú de la unidad.

### Corregido
- **Bloquear y desbloquear una unidad** ahora siempre la desmonta y la vuelve a montar con el permiso elegido. Antes, si ya estaba montada para escribir, solo cambiaba la protección del programa.
- Después de volver a montar la unidad, su **carpeta aparecía vacía** y los archivos nuevos no se veían.
- **Solo lectura** en el aviso monta la unidad en solo lectura a nivel sistema, no solo dentro del programa.
- Una unidad **ignorada** ya se puede abrir después desde el panel *Unidades*.
- Si la unidad no admite escritura (seguro puesto, CD/DVD, errores), el programa **avisa el motivo** y la deja montada en solo lectura.
- *Quitar la protección de todas las unidades* también las vuelve a montar para escribir.

## [1.13] — 2026-12-23

### Agregado
- **Intercambio con HexaForensic y BioClave** mediante paquetes `.hfx`: *Herramientas forenses → Crear paquete para HexaForensic o BioClave…* (Ctrl+Shift+P, también con clic derecho) reúne los archivos elegidos, su SHA-256 y los datos del caso en un solo archivo. Los originales no se modifican.
- **Abrir paquetes `.hfx`** con doble clic: muestra de qué programa y caso vienen, comprueba cada archivo y extrae solo los que coinciden con su SHA-256. Vea [Intercambio](docs/15-intercambio.md).
- **Hexa Forensic Framework**, el nombre de la familia que forman HF File Explorer, HexaForensic y BioClave, en la barra de estado y en *Acerca de*.

## [1.12] — 2026-12-23

### Agregado
- Temas **HF Azul** y **HF Azul oscuro**, con el aspecto de la familia de HexaForensic y BioClave: barra superior azul marino con el icono y el nombre del programa, y azul como color principal. Vea [Temas](docs/14-temas.md).
- En el editor de temas se pueden cambiar tres colores más: fondo y texto de la barra de menús, y nombre del programa.

### Cambiado
- El tema **Sistema** (el que viene de fábrica) ahora usa HF Azul, claro u oscuro según el equipo. Si usted eligió otro tema, se conserva. **Claro** y **Oscuro** siguen en la lista.
- En todos los temas: botón principal relleno con el color del tema, casillas, campos de texto y barras de desplazamiento más limpios.
- Icono del programa en azul.

## [1.11.2] — 2026-12-18

### Cambiado
- **Copia de entrega**: la casilla «Borrar de forma segura» ya se puede quitar. Sin ella, una memoria con datos se **formatea rápido** (tabla de particiones nueva y exFAT/FAT32, sin sobrescribir), con un aviso de que lo anterior podría recuperarse con herramientas forenses. El acta indica cuál preparación se usó.

## [1.11.1] — 2026-12-18

### Corregido
- **Avance con números negativos** en unidades y archivos de más de 2 GB (borrado seguro, copia bit a bit, extracción, tamaño de carpetas y hash de archivos grandes).
- **Cancelar no se cerraba** en el borrado seguro y en la copia bit a bit a otro dispositivo: ahora se graba en la unidad cada 64 MB, así que el avance es el real y la cancelación tarda segundos. La ventana indica «Cancelando…» y al terminar explica en qué estado quedó la memoria.
- **Botones Sí / No / Aceptar / Cancelar en el idioma elegido** en todas las ventanas emergentes, aunque el sistema no tenga instaladas las traducciones de Qt. El paquete .deb ahora instala esas traducciones (qttranslations5-l10n).

## [1.11] — 2026-12-17

### Agregado
- **Copia de entrega con cadena de custodia** (nueva opción al conectar una unidad, *Herramientas forenses* Ctrl+Shift+U y clic derecho en la unidad): copia archivos A una memoria USB para entregar evidencia. Si la memoria no está vacía, la borra de forma segura (1 a 3 pasadas sobre todo el dispositivo) y la formatea en exFAT o FAT32; copia sin modificar el origen, conservando fechas y horas; calcula el hash de cada archivo al copiarlo y verifica cada copia; graba manifiesto, hashes, acta y bitácora en la memoria y en la carpeta de origen. Vea [Copia de entrega](docs/11-adquisicion-forense-y-bitacoras.md#copia-de-entrega-con-cadena-de-custodia).

### Cambiado
- Diálogo **«Unidad conectada»** más limpio: la explicación de cada opción aparece al dejar el mouse encima o con el botón azul **ⓘ**.
- Si se intenta abrir el programa cuando ya está abierto, la ventana existente **pasa al frente** (también si estaba minimizada o en la bandeja), sin el aviso de «está listo».

## [1.10.3] — 2026-12-15

### Agregado
- **Nueva ventana de progreso al copiar o mover**: gráfica de velocidad (como en el Explorador de Windows), avance total y del archivo actual, velocidad promedio, tiempo restante y la **lista de archivos** con su estado (pendiente, copiando, listo, error u omitido).
- **Aviso cuando la unidad deja de responder**: si pasan 15 segundos sin poder leer, la ventana lo dice en rojo (unidad dañada, lenta o conexión USB floja) para que no parezca que el programa se congeló.

### Cambiado
- La copia lee en bloques de 4 MB y avisa al sistema que la lectura es secuencial: más rápida desde memorias USB y discos externos.

## [1.10.2] — 2026-12-11

### Corregido
- **Certificación Digital Hash** mostraba también los archivos de selecciones anteriores. Ahora la ventana muestra solo lo seleccionado en ese momento y sigue la selección: si quita un archivo de la selección, desaparece de la lista.
- En Linux no se podía escribir en una memoria USB montada en solo lectura aunque se quitara la protección del programa.
- **Botones de minimizar, maximizar y cerrar diminutos** en Ubuntu con Wayland: Qt 5 dibujaba su propia barra de título. Ahora la ventana usa la barra normal de Ubuntu, con sus botones de tamaño y estilo del sistema. (Si fija `QT_QPA_PLATFORM` usted mismo, se respeta.)
- Los botones de los paneles (separar y cerrar) eran muy pequeños: ahora son más grandes, con iconos del color del tema, y el de cerrar se pone rojo al pasar el mouse. Doble clic en el título de un panel lo separa o lo vuelve a acoplar.
- El candado de los paneles y el de la unidad son iconos más grandes; el candado cerrado es rojo.

### Agregado
- **Bloquear y desbloquear una unidad en vivo**: con el candado del panel, el botón del panel Unidades o el clic derecho. Al desbloquear se vuelve a montar en lectura/escritura; al bloquear, en solo lectura. Si intenta escribir en una unidad bloqueada, pregunta si quiere desbloquearla. Vea [Unidades externas](docs/07-unidades-externas-y-proteccion.md#bloquear-y-desbloquear-una-unidad-en-vivo).

## [1.10.1] — 2026-12-10

### Corregido
- **Vista plana congelaba el programa** en carpetas con muchos archivos (la lista se reordenaba completa con cada tanda de archivos). Ahora se llena poco a poco sin bloquear la ventana: 60 000 archivos tardan unos 3 segundos y la ventana sigue respondiendo. En carpetas enormes se muestran los primeros 200 000 archivos.

- Al elegir una opción en el diálogo **Unidad conectada**, a veces la unidad no se abría en ningún panel (sobre todo al volver a montarla en solo lectura). Ahora el programa espera a que esté montada y la abre en el panel configurado.

### Cambiado
- En *Preferencias → Unidades externas* están juntas las dos opciones: **en qué panel abrir la unidad** (Panel 1 de forma predeterminada) y **si se pregunta qué hacer al conectarla** (activado de forma predeterminada).
- *Vista plana* ahora se llama **Incluir subcarpetas** y su botón tiene icono. La barra de estado dice *Buscando en subcarpetas…* mientras carga.

## [1.10] — 2026-12-10

### Agregado
- **Panel Unidades** (Ctrl+5): memorias USB, discos externos, tarjetas, CD/DVD y demás unidades siempre a la vista, arriba de Favoritos. Se actualiza solo al conectar o quitar una unidad, aunque el programa ya esté abierto. Clic para abrir; las que están sin montar se montan en solo lectura. Botón **Unidades** en la barra de herramientas. Vea [Unidades externas](docs/07-unidades-externas-y-proteccion.md#panel-unidades-acceso-rápido).
- **Temas**: Windows 11 claro y oscuro, Dracula, Nord, Solarized claro y Alto contraste, además de Sistema, Claro y Oscuro.
- **Administrador y editor de temas**: miniatura de cada tema, duplicar, editar colores y fuente, eliminar, exportar e importar `.hftema`.
- **Temas de Directory Opus**: importe un `.dlt` (archivo o enlace) y se convierte a este programa. Botón para buscar temas en la galería de Directory Opus. Vea [Temas](docs/14-temas.md).

### Cambiado
- **Iconos nuevos** dibujados con el color del tema: ya no se pierden en el tema claro y se ven mejor en el oscuro (Material Design Icons, licencia Apache 2.0).
- Las carpetas se distinguen de los archivos por su color en la lista.
- El borde del panel activo y la pestaña activa usan el color de acento del tema.
- Se reinicia una vez la posición de los paneles para acomodar el panel Unidades.

## [1.9] — 2026-12-02

### Agregado
- **Versión para Windows 10/11** con instalador `.exe` (se instala por usuario, sin permisos de administrador). Funcionan los paneles, favoritos, visor, propiedades, metadatos, hash, copia verificada, listados, Certificación Digital Hash, renombrado, búsqueda, bitácora general, temas e idiomas. El menú **Unidades** muestra las unidades de Windows. Vea [HF File Explorer en Windows](docs/13-windows.md).
- `plataforma.py` reúne lo que cambia entre Linux y Windows.
- GitHub Actions construye y prueba la versión de Windows y publica su instalador junto al `.deb`.

### Corregido
- Un error inesperado ya no cierra el programa: se anota en `~/.cache/hf-file-explorer/errores.log`.
- Acerca de usa una ventana propia (más estable) y menciona Linux y Windows.

## [1.8.1] — 2026-12-01

### Corregido
- **Acerca de** mostraba la dirección anterior del repositorio. Ahora apunta a **github.com/hfuentese/hf-file-explorer**, con enlaces al código, al manual (wiki), a las descargas y a los reportes de errores. Además está traducido a los 10 idiomas y muestra el icono nuevo.
- El reporte HTML de hash y el acta de adquisición se generan en el idioma elegido (título, encabezados y firma).

### Agregado
- Menú **Ayuda**: *Manual en línea (wiki)*, *Buscar actualizaciones*, *Reportar un error o sugerir una mejora* y *Página del proyecto en GitHub*.

## [1.8] — 2026-12-01

### Cambiado
- **Nuevo nombre: HF File Explorer**, más fácil de recordar y menos técnico (antes *Explorador Forense*). HF = *Hidden Files* / *Hash Files*… y las iniciales del autor.
  - Cambian el paquete y el comando (`hf-file-explorer`), el lanzador (`mx.hectorfe.HFFileExplorer`) y el archivo principal (`HFFileExplorer.py`).
  - El paquete nuevo **reemplaza automáticamente** a *Explorador Forense* y a *Explorador Dual Forense*; los comandos `explorador-forense` y `explorador-dual` siguen funcionando.
  - Se conservan la configuración, los favoritos, los diseños y el inicio en segundo plano.
- **Icono nuevo**: carpeta con «HF» y escudo verde sobre fondo violeta-azul, en SVG y PNG (32 a 512 px).
- **Botones con mejor contraste**: todos los botones tienen borde, relieve y estados claros (normal, encima, presionado, predeterminado y desactivado) en los temas claro y oscuro.
- **Tema oscuro renovado**: casillas de verificación y botones de opción visibles, y colores con más contraste. El tema «Sistema» usa el modo oscuro de Ubuntu cuando está activado.
- Las Preferencias se adaptan a textos largos (las casillas ajustan su texto en varias líneas).

### Agregado
- **10 idiomas**: español (México, Latinoamérica y España), inglés (Estados Unidos y Reino Unido), portugués (Brasil), francés, alemán, ruso y chino simplificado.
  - Se elige en **Ver → 🌐 Idioma / Language** o en **Preferencias → Idioma**; «Automático» usa el idioma del sistema.
  - También se traducen los botones estándar de Qt (Aceptar, Cancelar…) si está instalado `qttranslations5-l10n`.
  - La variable `HF_LANG` fuerza un idioma (por ejemplo, `HF_LANG=en_US hf-file-explorer`).
  - `idiomas/revisar_traducciones.py` revisa las traducciones y crea plantillas para idiomas nuevos.
- **Publicación automática**: cada vez que cambia la versión en `main`, GitHub Actions crea la versión en **Releases** con el `.deb` adjunto.

## [1.7] — 2026-11-28

### Cambiado
- **Software libre**: el proyecto se publica bajo la licencia **GPL-3.0 o posterior**. Se agregan CONTRIBUTING, CODE_OF_CONDUCT y SECURITY, plantillas de Issues y Pull Requests, pruebas automáticas (`tests/`) y GitHub Actions, que revisa el código, ejecuta las pruebas, construye el `.deb` y lo publica en Releases.
- **Nuevo nombre: Explorador Forense** (antes *Explorador Dual Forense*). Cambian el paquete (`explorador-forense`), el comando (`explorador-forense`), el lanzador (`mx.hectorfe.ExploradorForense`) y el archivo principal (`ExploradorForense.py`).
  - El paquete nuevo **reemplaza automáticamente** al anterior.
  - El comando `explorador-dual` sigue funcionando.
  - La configuración, los favoritos y los diseños se conservan.

### Agregado
- **Pregunta al conectar una unidad** (memoria USB, disco externo, CD/DVD o tarjeta): solo lectura, extracción forense o copia forense bit a bit, con opción de registrar una bitácora. Se pregunta una sola vez por dispositivo, aunque tenga varias particiones. Se puede desactivar con «No volver a preguntar» o en Preferencias.
- **Copia forense bit a bit** (adquisición física, Ctrl+Shift+I):
  - imagen RAW `.dd` del dispositivo completo o de una partición, dividida opcionalmente en partes (650 MB, 2 GB, 4 GB − 1 para FAT32, 4.3 GB);
  - **clonado** a otro dispositivo, con confirmación escribiendo «BORRAR»;
  - **grabación en CD/DVD** con xorriso y verificación del disco grabado;
  - MD5, SHA-1 y SHA-256 del origen calculados durante la lectura, relectura de la copia y **segunda lectura opcional del origen**;
  - sectores ilegibles rellenados con ceros y anotados;
  - desmontaje previo del origen;
  - comprobación de espacio libre, de FAT32 y de que el destino no esté dentro del origen.
- **Extracción forense** (adquisición lógica, Ctrl+Shift+E):
  - copia de archivos y carpetas conservando fechas, permisos y enlaces;
  - hash de cada archivo durante la lectura y **verificación de cada copia**;
  - **manifiesto CSV** con fechas MAC originales;
  - archivos `hashes.md5`/`hashes.sha256` verificables con `sha256sum -c`.
- **Acta de adquisición** en HTML (con línea de firma) y TXT:
  - datos del caso, del equipo y del dispositivo (fabricante, modelo, número de serie, IDs USB, tabla de particiones, sectores);
  - hashes, verificación, bloques ilegibles y errores.
- **Bitácoras (logs)** con fecha, hora y zona horaria, selladas con SHA-256 al cerrarse:
  - por unidad (se cierra al desconectarla);
  - por operación;
  - general de toda la actividad (opcional).
- `hashes_documentos.sha256` con el SHA-256 del acta, la bitácora y los archivos de hash.
- Menús *Herramientas forenses* y *Unidades* con copia forense, extracción forense, bitácora general y la carpeta de bitácoras.
- Nueva sección de Preferencias: **Adquisición forense y bitácoras**.

### Técnico
- Nuevo auxiliar `adquisicion_helper.py`. Lee el dispositivo sin escribir en él y se ejecuta con pkexec solo cuando hace falta (una contraseña por operación). Los archivos generados quedan a nombre del usuario.
- Nuevo módulo `forense_adquisicion.py`.

---

## [1.6] — 2026-11-28

### Agregado
- **Certificación Digital Hash integrada** (F10 / Ctrl+Shift+H), con el mismo núcleo que la aplicación independiente:
  - MD5, SHA1, CRC32, SHA-256, SHA-384 y SHA-512.
  - Marca de archivos idénticos por colores y marca del hash que esté en el portapapeles.
  - Versión de ejecutables de Windows.
  - Exportación en 7 formatos: texto, tabulado, tabla de texto, CSV, HTML horizontal, HTML vertical y XML.
  - Opciones para agregar archivos, carpetas, archivos por comodín y archivos de un proceso.
  - Búsqueda, propiedades, columnas configurables, VirusTotal, arrastrar y soltar, y pegar archivos copiados.
  - Usa el mismo archivo de configuración que la aplicación independiente.
- **Protección de unidades externas ampliada**: además de las memorias USB, ahora detecta **CD/DVD**, **discos duros externos** y **tarjetas de memoria**. Cada unidad se identifica por su tipo en los avisos y en el menú Unidades.
- **Escudo 🛡 de protección** en la barra de estado y en la barra de herramientas:
  - Muestra si la protección está **ACTIVA** o **DESACTIVADA** y cuántas unidades están protegidas.
  - Desde su menú se activa o desactiva la protección automática y el montaje en solo lectura a nivel sistema.
  - También permite proteger o desproteger todas las unidades conectadas.
  - Incluye la ayuda «¿Cómo funciona y cómo desactivarla?».
- Al abrir una unidad protegida, el aviso explica cómo desactivar la protección.
- Al desactivar la protección automática, el programa pide confirmación y advierte del riesgo para la evidencia.

### Cambiado
- La ventana principal muestra solo el nombre del programa. El autor aparece en **Ayuda → Acerca de**: «Desarrollado por M.C. Héctor Fuentes Estolano, Perito en Informática Forense», con sitio web y correo.
- La opción «Abrir en» de las unidades externas usa ahora **Panel 1 / Panel 2 / Panel activo**. Las preferencias guardadas con los nombres anteriores se convierten solas.
- Proporciones iniciales de la columna de herramientas: el panel Metadatos tiene más altura y la columna «Valor» ya no se corta.
- Etiquetas cortas en la barra de herramientas, para que el escudo y Certificación Digital Hash quepan sin desbordarse.
- Las búsquedas y el botón del panel Hash abren los resultados en Certificación Digital Hash.

---

## [1.5] — 2026-11-25

### Agregado
- **Todos los paneles se pueden mover**, incluidos los dos paneles de archivos (Panel 1 y Panel 2):
  - se acoplan en cualquier orilla, entre otros paneles o en pestañas;
  - quedan flotantes con doble clic en el título;
  - al cerrar uno, los demás se expanden.
- El título de cada panel de archivos muestra la carpeta, **▶** si es el panel activo y **🔒** si está protegido.
- **Mis diseños guardados**: guardar, cargar y eliminar acomodos con nombre.
- **Bloquear posición de los paneles**, para no moverlos por accidente.
- **Mostrar todos los paneles** (Ctrl+Shift+9) y menú *Ver → Paneles* con cada panel.
- La barra de teclas F2–F10 ahora es una barra de herramientas que se puede mover u ocultar.
- F5/F6 vuelven a mostrar el otro panel de archivos si estaba cerrado.

### Paquete
- Ficha **AppStream**: el Centro de aplicaciones muestra nombre, autor, descripción, sitio web e ícono, y deja de mostrar la aplicación como «desconocida».
- Paquete completo: sitio web, tamaño instalado, sumas md5, copyright, registro de cambios y manual (`man explorador-dual`). `lintian` no marca ningún problema.
- Nuevo `construir_deb.sh`. El lanzador cambia al identificador estándar `mx.hectorfe.ExploradorDual`.

### Corregido
- Al aplicar un diseño, el panel activo cambiaba sin querer al Panel 2.

---

## [1.4] — 2026-11-25

### Cambiado
- **Favoritos** pasa a ser un panel completo: se cierra, se reabre (Ctrl+4), se mueve arriba, abajo, a la izquierda o a la derecha, y queda flotante o en pestañas. La posición se recuerda al reiniciar.
- El panel **Carpetas** también se puede mover a cualquier orilla.
- El botón «Renombrar» del panel Favoritos se reemplaza por ✎ para paneles angostos.

---

## [1.3] — 2026-11-25

### Agregado
- **Corazón ♡ junto a cada carpeta**, en los paneles y en el árbol: un clic la agrega a favoritos (♥ rojo) y otro clic la quita, sin abrirla ni seleccionarla.
- **Ctrl+D** y el menú contextual para agregar o quitar de favoritos.
- **Panel de Favoritos**:
  - nombre corto (alias) para cada favorito;
  - reordenar con ▲ ▼ o arrastrando, y agregar carpetas arrastrándolas;
  - abrir en el panel activo, en una pestaña nueva o en el otro panel.
- Los favoritos de una unidad desconectada aparecen en gris como «no disponible».
- Preferencias → Favoritos: cuándo mostrar el corazón (siempre, al pasar el mouse o solo en favoritos) y si se abre con un solo clic.

---

## [1.2] — 2026-11-25

### Agregado
- **Detección de memorias USB** al conectarlas: se abren solas en una pestaña nueva del panel elegido.
- **Protección en solo lectura predeterminada** para la unidad completa, con 🔒 en la pestaña y en la barra de estado. Copiar desde la unidad sí se permite.
- **Montaje en solo lectura a nivel sistema** (opción `ro` mediante udisks). Si Ubuntu ya montó la unidad en lectura/escritura, el programa la vuelve a montar en solo lectura.
- Botón para **desactivar el automontaje de Ubuntu**, para máxima garantía con evidencia.
- **Vigilancia en segundo plano**: inicia con la sesión, queda un ícono en la bandeja y la aplicación se abre al conectar una unidad.
- Opción para que Ubuntu no abra su propio explorador al conectar una unidad.
- Menú **Unidades**: proteger o desproteger, montar en solo lectura, desmontar y expulsar.
- **Una sola instancia**: si el programa ya está abierto, al volver a abrirlo se muestra la ventana existente.

---

## [1.1] — 2026-11-24

### Agregado
- **Diseños de columnas**:
  - 2 columnas;
  - 3 columnas con las herramientas a la derecha;
  - 3 columnas con las herramientas a la izquierda;
  - un panel más las herramientas;
  - paneles arriba/abajo.
- **Paneles de herramientas**:
  - Visor: anterior/siguiente y opción «solo imágenes».
  - Propiedades.
  - Metadatos: fechas MAC y de creación, inodo, firma del archivo frente a la extensión, primeros bytes y exiftool.
  - Hash: cálculo automático y comparación contra un hash pegado.
- **Tamaños mínimos útiles**: los paneles muestran barras de desplazamiento en lugar de encimar el contenido.
- Enlaces simbólicos en negrita y archivos ocultos atenuados; la barra de estado indica cuántos ocultos no se están mostrando.
- **Preferencias** (Ctrl+,):
  - carpetas expandibles y su sangría;
  - sangría del árbol;
  - espaciado de filas;
  - lista de exclusión del visor;
  - tamaño máximo para el hash automático.
- «Pegar» solo se habilita cuando hay archivos en el portapapeles.
- **Deshacer renombrado** (Ctrl+Z), incluido el renombrado masivo.

### Corregido
- Las ventanas de Hash y de Propiedades no se cerraban con el botón Cerrar, la X ni Esc.

---

## [1.0] — 2026-11-23

Primera versión.

### Agregado
- **Doble panel con pestañas**:
  - historial atrás/adelante y barra de ruta con autocompletado;
  - filtro por texto o comodines;
  - barra de estado con conteos, tamaño de la selección y espacio libre.
- Columnas **Nombre, Tamaño, Tipo, Modificado, Permisos (rwx y octal) y Propietario**.
- **Operaciones con archivos**:
  - copiar (F5), mover (F6), nueva carpeta (F7), nuevo archivo, renombrar (F2), papelera y eliminación permanente;
  - aviso de conflictos con tres opciones: conservar ambos, sobrescribir u omitir;
  - las copias conservan las fechas y los enlaces simbólicos.
- **Copia verificada con SHA-256** (Shift+F5), con reporte de coincidencias.
- **Renombrado masivo** con vista previa: plantillas `{nombre}`, `{ext}`, `{n}`, `{fecha}`, `{hora}` y `{carpeta}`, buscar/reemplazar con expresiones regulares y cambio de mayúsculas.
- **Hash y listado forense**:
  - MD5, SHA-1 y SHA-256 con fechas MAC, permisos y propietario;
  - exportación a CSV, reporte HTML con datos del perito y archivos `.md5`/`.sha1`/`.sha256` verificables con `sha256sum -c`.
- **Propiedades y metadatos**: fecha de creación (statx), fechas MAC, inodo, enlaces, dispositivo y acceso.
- **Editor de permisos y propietario**:
  - casillas rwx, octal, SetUID, SetGID y Sticky;
  - modo recursivo y «ejecución inteligente»;
  - aplicar como administrador (pkexec).
- **Vista plana**: todos los archivos de todas las subcarpetas en una lista.
- **Vista previa**: imágenes, texto y vista hexadecimal.
- **Búsqueda** por nombre (comodines) y por texto dentro de los archivos.
- **Comparar paneles**, intercambiar paneles e igualar carpeta.
- **Panel protegido** con candado, para bloquear la escritura en la carpeta mostrada.
- Menús **Favoritos** y **Unidades**, terminal en la carpeta (F9), copiar/cortar/pegar compatible con el explorador de Ubuntu, y arrastrar y soltar (Shift = mover).
- Tema **Claro / Oscuro / Sistema**.
- La lectura para hash y vista previa usa `O_NOATIME` para no alterar la fecha de último acceso cuando el sistema lo permite.
- Paquete `.deb` e instalador para el usuario.
