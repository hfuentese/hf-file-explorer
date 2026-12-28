# 11. Copia forense, extracción forense, actas y bitácoras

## ¿Cuál es la diferencia?

| | **Copia forense** (adquisición física) | **Extracción forense** (adquisición lógica) |
|---|---|---|
| Qué copia | **Todo el dispositivo, sector por sector**: archivos, espacio libre, archivos borrados, particiones y tabla de particiones | **Los archivos y carpetas visibles**, con sus fechas y permisos |
| Resultado | Imagen RAW `.dd` (opcionalmente dividida) o **clon** en otro dispositivo | Carpeta `contenido/` con los archivos copiados |
| Hash | Del **dispositivo completo**: origen y copia | De **cada archivo**: origen y copia, en un manifiesto |
| Cuándo usarla | Evidencia original que se analizará a fondo (recuperar borrados, *carving*, línea de tiempo) | Entrega rápida de archivos concretos, o cuando no se requiere el dispositivo completo |
| Privilegios | Normalmente pide la contraseña de administrador (pkexec) para leer el dispositivo | No requiere privilegios |

## Al conectar una unidad

![Unidad conectada](https://raw.githubusercontent.com/hfuentese/hf-file-explorer/main/docs/img/unidad_conectada.png)

Cuando conecta una memoria USB, un disco externo, un CD/DVD o una tarjeta, el programa muestra el diálogo **«Unidad conectada»** con el tipo, el nombre, el modelo, el dispositivo, el sistema de archivos y el tamaño, y pregunta:

1. **Solo lectura — explorar la unidad protegida.** La unidad se abre en una pestaña con 🔒 y montada en solo lectura; si Ubuntu ya la había montado para escribir, la desmonta y la vuelve a montar.
2. **Lectura y escritura — usar la unidad normalmente.** La unidad se abre sin protección para copiar, borrar o modificar archivos. No la use con evidencia original.
3. **Extracción forense — copiar los archivos con hash.** Abre la unidad protegida (montándola en solo lectura si no estaba montada) y abre el diálogo de extracción.
4. **Copia forense — imagen bit a bit del dispositivo completo.** Abre el diálogo de copia forense, sin abrir la unidad en un panel.
5. **Copia de entrega — copiar archivos A esta unidad con cadena de custodia.** Usa la unidad recién conectada como **destino** para entregar evidencia. Vea [Copia de entrega con cadena de custodia](#copia-de-entrega-con-cadena-de-custodia).

La explicación de cada opción aparece al dejar el mouse encima unos segundos o al presionar el botón azul **ⓘ** junto a ella.

Opciones del mismo diálogo:

- **Registrar bitácora (log) de esta operación**, con la carpeta donde se guarda. Vea [Bitácoras](#bitácoras-logs).
- **No volver a preguntar**: las próximas unidades se abren directamente en solo lectura. Se vuelve a activar en *Preferencias → Unidades externas → Preguntar qué hacer al conectar una unidad*. En la misma sección se elige en qué panel se abre (Panel 1 de forma predeterminada).
- **Ignorar la unidad**: no la monta ni la abre. Para abrirla después, haga clic en ella en el panel *Unidades*.

Si una unidad tiene varias particiones, el programa pregunta **una sola vez** por el dispositivo.

Las dos operaciones también se abren desde el menú:

- *Herramientas forenses → Copia forense bit a bit…* (Ctrl+Shift+I) y *Extracción forense de archivos…* (Ctrl+Shift+E);
- *Unidades → (unidad) → Copia forense / Extracción forense*.

## Copia de entrega con cadena de custodia

![Copia de entrega](https://raw.githubusercontent.com/hfuentese/hf-file-explorer/main/docs/img/copia_entrega.png)

Sirve para **entregar evidencia en una memoria USB** (por ejemplo, al juzgado o a una de las partes) con su cadena de custodia. Se abre al elegir la opción 5 al conectar la memoria, con *Herramientas forenses → Copia de entrega a USB con cadena de custodia…* (Ctrl+Shift+U) o con clic derecho en la unidad → *Copia de entrega A esta unidad*.

1. **Origen**: de forma predeterminada, lo seleccionado en el panel activo (o su carpeta). Puede agregar o quitar archivos y carpetas.
2. **Preparación de la unidad**: si la memoria **no está vacía**, se formatea antes de copiar. Con **Borrar de forma segura** (activado de forma predeterminada) se sobrescribe **todo el dispositivo** (también el espacio libre y lo borrado) en 1, 2 o 3 pasadas (2 de forma predeterminada: aleatorio y ceros), se crea una tabla de particiones nueva y se formatea en **exFAT** (recomendado: admite archivos de más de 4 GB) o **FAT32**. Sin esa casilla se hace un **formato rápido** (más rápido, pero lo anterior podría recuperarse con herramientas forenses). Pide la contraseña de administrador. Solo se permiten unidades USB o extraíbles, nunca el disco del sistema.
3. **Copia**: el origen solo se lee (O_NOATIME), no se modifica. El hash de cada archivo (MD5 y SHA-256; SHA-1 opcional) se calcula **al momento de copiarlo**. Cada copia conserva la **fecha y hora de modificación y de último acceso** del original y se **verifica releyéndola** de la memoria.
4. **Registro**: se crea la carpeta `CADENA_DE_CUSTODIA_<fecha>` con el manifiesto (`manifiesto_hashes.csv`), `hashes.md5`, `hashes.sha256`, el acta (`acta_entrega.html` y `.txt`), la bitácora y el sello `hashes_documentos.sha256`. Se graba **en la memoria y en la carpeta de donde se copiaron los archivos**. Si el origen está protegido o es de solo lectura, la segunda copia queda en la carpeta de bitácoras.
5. Al terminar: **Abrir la unidad**, **Ver acta** y **Expulsar la unidad**.

Cualquiera puede comprobar la memoria con `sha256sum -c CADENA_DE_CUSTODIA_<fecha>/hashes.sha256` desde la raíz de la memoria.

## Copia forense bit a bit

![Copia forense](https://raw.githubusercontent.com/hfuentese/hf-file-explorer/main/docs/img/copia_forense.png)

### Origen

- Elija el **dispositivo completo** (recomendado) o **solo una partición**.
- Se muestran sus datos: fabricante, modelo, **número de serie**, conexión, IDs USB, tabla de particiones, tamaño en bytes, tamaño de sector y particiones con su sistema de archivos y UUID.
- **Desmontar el dispositivo antes de copiar** (activado): así ningún programa puede modificarlo durante la copia.
- **El origen solo se lee; nunca se escribe en él.**

### Destino

| Opción | Detalle |
|---|---|
| **Archivo de imagen (.dd) en una carpeta** | Por ejemplo, en otro USB o en un disco externo. Se puede **dividir** en partes de 650 MB (CD), 2 GB, 4 GB − 1 (máximo en FAT32) o 4.3 GB (DVD). Si el destino es FAT32 y la imagen pesa 4 GB o más, el programa obliga a dividirla |
| **Clonar a otro dispositivo** | Copia bit a bit en otro USB o disco. **Borra todo el destino**, que debe ser igual o más grande que el origen. Hay que escribir **BORRAR** para confirmar |
| **Grabar la imagen en CD/DVD** | Requiere una grabadora y `xorriso`. La imagen y sus documentos se graban y luego **se verifica el disco** con las sumas MD5 grabadas |

Comprobaciones antes de empezar:

- **Espacio libre** suficiente en el destino.
- El destino **no puede estar dentro del dispositivo de origen**.
- Si el destino está en una unidad **protegida**, el programa pide confirmación para usarlo.

### Hash y verificación

- **MD5, SHA-1 y SHA-256**, calculados **mientras se lee el origen**.
- Al terminar, el programa **relee la copia** (la imagen o el clon) y calcula sus hashes.
- **Segunda lectura del origen** (opcional): vuelve a leer el dispositivo para confirmar que su hash no cambió.
- **Sectores ilegibles**: se releen de 512 en 512 bytes; los que no se pueden leer se rellenan con ceros y quedan anotados (desplazamiento y tamaño) en la bitácora y en el acta.

### Avance

![Resultado de la copia forense](https://raw.githubusercontent.com/hfuentese/hf-file-explorer/main/docs/img/copia_forense_resultado.png)

- La ventana muestra la fase (copiando, verificando, segunda lectura), la barra de avance, la velocidad, el tiempo restante y un registro en vivo.
- El botón **Cancelar** detiene la copia de forma segura.
- Al terminar, el resultado aparece en verde (**CORRECTA**) o en rojo (**FALLIDA**), con botones **Abrir carpeta del resultado** y **Ver acta**.

### Archivos generados

```
COPIA_FORENSE_<expediente>_<indicio>_<fecha_hora>/
├── imagen.dd                  (o imagen.dd.001, .002, … si se dividió)
├── imagen.dd.md5 / .sha1 / .sha256
├── acta_adquisicion.html      Acta para imprimir y firmar
├── acta_adquisicion.txt
├── bitacora.log               Bitácora de la operación
├── bitacora.log.sha256
└── hashes_documentos.sha256   SHA-256 del acta, la bitácora y los archivos de hash
```

Para verificar una imagen dividida desde la terminal:

```bash
cat imagen.dd.0* | sha256sum      # debe dar el SHA-256 del origen
```

## Extracción forense

### Origen y destino

- **Origen**: la unidad montada o cualquier carpeta. La lectura usa `O_NOATIME` cuando el sistema lo permite.
- **Incluir archivos y carpetas ocultos** (activado).
- **Destino**: una carpeta (por ejemplo, en otro USB o disco) o **grabar en CD/DVD**.

### Hash y verificación

- **MD5 y SHA-256** activados de inicio; **SHA-1** es opcional.
- **Verificar cada archivo copiado**: relee cada copia y compara sus hashes con los del original.
- Las copias **conservan las fechas** de modificación y acceso y los permisos. Los enlaces simbólicos se copian como enlaces.

### Archivos generados

```
EXTRACCION_FORENSE_<expediente>_<indicio>_<fecha_hora>/
├── contenido/                 Archivos y carpetas copiados
├── manifiesto_hashes.csv      Ruta, tipo, tamaño, fechas MAC, permisos, hashes y verificación
├── hashes.md5 / hashes.sha256 Verificables con: cd contenido && sha256sum -c ../hashes.sha256
├── acta_adquisicion.html / .txt
├── bitacora.log / bitacora.log.sha256
└── hashes_documentos.sha256
```

El **manifiesto** registra las fechas originales (modificación, último acceso y cambio) tal como estaban **antes** de leer cada archivo.

## Acta de adquisición

Se genera en **HTML** (lista para imprimir, con línea de firma) y en **TXT**. Contiene:

- **Datos del caso**: expediente o causa, indicio o evidencia, descripción, perito y observaciones. El expediente se recuerda para la siguiente operación.
- **Operación**: tipo, método, inicio y fin con zona horaria, duración, herramienta y versión, equipo, sistema operativo, kernel y usuario.
- **Origen**: datos completos del dispositivo, ruta, estado del montaje y bytes leídos.
- **Destino**: ruta o dispositivo, y segmentos con su tamaño.
- **Hashes**: del origen, de la copia y, si se pidió, de la segunda lectura del origen. En la extracción, también el SHA-256 del manifiesto.
- **Resultado**: verificación, bloques ilegibles, errores y referencia a la bitácora.

## Bitácoras (logs)

Las bitácoras son **opcionales**. Cada línea lleva **fecha, hora y zona horaria**. Al cerrar una bitácora se calcula su **SHA-256** y se guarda en un archivo `.sha256` junto a ella.

| Bitácora | Cómo se activa | Qué registra | Dónde |
|---|---|---|---|
| **De la unidad** | Casilla del diálogo «Unidad conectada» | Datos del dispositivo, opción elegida, montaje, navegación dentro de la unidad, archivos abiertos, copias desde y hacia la unidad, hashes y cambios de protección. Se cierra al desconectar la unidad | `<carpeta de bitácoras>/<fecha>_<dispositivo>/bitacora.log` |
| **De la operación** | Casilla en la copia o la extracción forense (activada) | Cada paso de la operación, los hashes, los errores y el resultado | Dentro de la carpeta del resultado |
| **General** | *Herramientas forenses → Registrar bitácora general de actividad*, o Preferencias | Toda la actividad del programa: navegación, apertura de archivos, copias, movimientos, renombrados, creación de carpetas, papelera y eliminación, hashes, unidades conectadas y desconectadas, y cambios de protección | `<carpeta de bitácoras>/Bitacora_general/actividad_<fecha>.log` |

- La carpeta de bitácoras predeterminada es `~/Documentos/Bitacoras_Forenses`. Se cambia en Preferencias o en el diálogo de la unidad.
- *Herramientas forenses → Abrir la carpeta de bitácoras y actas* la abre.

## Notas técnicas

- La lectura del dispositivo la hace `adquisicion_helper.py`. Si su usuario no puede leer el dispositivo (lo normal), se ejecuta con **pkexec**, que pide la contraseña de administrador **una sola vez por operación**. Los archivos que genera quedan a nombre de su usuario.
- Bloques de lectura de 1 MiB. Ante un error se reintenta por sectores de 512 bytes.
- Para cancelar, el programa principal avisa al auxiliar, que se detiene de forma ordenada. Si el programa principal se cierra, el auxiliar también se detiene.
- La grabación en CD/DVD usa `xorriso` con sumas MD5 por archivo (`-md5 on`) y verifica el disco con `-check_md5`.
