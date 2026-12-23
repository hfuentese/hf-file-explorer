# 2. Interfaz, paneles móviles y diseños de columnas

![Ventana principal](https://raw.githubusercontent.com/hfuentese/hf-file-explorer/main/docs/img/principal.png)

## Elementos de la ventana

| Elemento | Para qué sirve |
|---|---|
| **Barra de menús** | Archivo, Editar, Operaciones, Herramientas forenses, Ver, Favoritos, Unidades y Ayuda |
| **Barra de herramientas** | Accesos rápidos: pestaña, carpeta, copiar, mover, papelera, permisos, propiedades, Certificación Digital Hash, buscar, terminal, actualizar y el escudo 🛡 de protección |
| **Panel 1 y Panel 2** | Los dos paneles de archivos, cada uno con sus pestañas |
| *(barra de título de cada panel)* | Botón para separarlo en una ventana o volver a acoplarlo, y ✕ para cerrarlo (se vuelve a mostrar en *Ver → Paneles*). Doble clic en el título también lo separa o acopla |
| **Unidades** | Discos, memorias USB, CD/DVD y tarjetas conectados; clic para abrirlos (vea [Unidades externas](Unidades-externas-y-protección#panel-unidades-acceso-rápido)) |
| **Favoritos** | Carpetas marcadas con ♥ |
| **Carpetas** | Árbol de todo el sistema de archivos |
| **Visor, Propiedades, Metadatos, Hash** | Paneles de herramientas que muestran información del archivo seleccionado |
| **Barra de teclas F2–F10** | Botones de las operaciones más usadas |
| **Barra de estado** | Ruta actual, avisos y el escudo 🛡 |

## Paneles de archivos (Panel 1 y Panel 2)

Cada panel tiene:

- **Botones de navegación**: atrás, adelante, subir, carpeta personal y actualizar.
- **Barra de ruta**: escriba o pegue una ruta y presione Enter (autocompleta carpetas). Si escribe la ruta de un archivo, abre su carpeta y lo selecciona.
- **Candado 🔓/🔒**: protege la carpeta mostrada como solo lectura. Vea [Unidades externas y protección](Unidades-externas-y-protección).
- **Pestañas**: el botón **+** (Ctrl+T) abre una pestaña nueva, la **✕** (Ctrl+W) la cierra y se reordenan arrastrándolas. Cada pestaña tiene su propio historial.
- **Lista de archivos** con las columnas **Nombre, Tamaño, Tipo, Modificado, Permisos** (rwx y octal) y **Propietario**. Clic en un encabezado para ordenar.
  - Los enlaces simbólicos se muestran en *negrita cursiva*. Al pasar el mouse muestran a dónde apuntan.
  - Los archivos ocultos se ven atenuados cuando están visibles (Ctrl+H).
  - Cada carpeta tiene un **♡** para agregarla a favoritos.
- **Filtro**: escriba texto (por ejemplo `factura`) o comodines separados por `;` (por ejemplo `*.jpg;*.png`).
- **Incluir subcarpetas** (botón junto al filtro): muestra en una sola lista todos los archivos de la carpeta y de todas sus subcarpetas. Se presiona otra vez para volver.
- **Barra de estado del panel**: carpetas y archivos, ocultos sin mostrar, selección con su tamaño y espacio libre. Si la carpeta está protegida, indica **🔒 UNIDAD PROTEGIDA** o **🔒 PROTEGIDO**.

El **panel activo** tiene borde de color (rojo si está protegido) y su título lleva **▶**. La tecla **Tab** cambia de panel.

## Paneles de herramientas

| Panel | Atajo | Contenido |
|---|---|---|
| **Visor** | F3 | Imágenes (con dimensiones), texto (primeros 256 KB) o vista hexadecimal (primeros 4 KB) de binarios. Botones ◀ ▶ para ir al archivo anterior o siguiente, opción «Solo imágenes» y botón «Abrir» |
| **Propiedades** | Ctrl+1 | Nombre, ubicación, tipo, tamaño (las carpetas se calculan en segundo plano), modificado, permisos, propietario, su acceso y si está protegido. Botones «Editar permisos…» y «Completo…» |
| **Metadatos** | Ctrl+2 | Fechas MAC y de creación, permisos, UID/GID, inodo, dispositivo, firma real del archivo frente a su extensión, primeros 16 bytes y metadatos internos (exiftool) |
| **Hash** | Ctrl+3 | MD5, SHA-1 y SHA-256 del archivo seleccionado, cálculo automático y comparación contra un hash pegado |
| **Favoritos** | Ctrl+4 | Vea [Favoritos](Favoritos) |
| **Carpetas** | Ctrl+Shift+T | Árbol de carpetas con ♡ en cada una |

## Mover, acoplar y cerrar paneles

**Todos** los paneles se pueden mover libremente, incluidos el Panel 1 y el Panel 2:

- **Para moverlo**, arrastre el panel por su título y suéltelo en cualquier orilla (arriba, abajo, izquierda o derecha) o en un hueco entre dos paneles.
- **Para ponerlo en pestañas**, suéltelo encima de otro panel.
- **Para dejarlo flotante**, haga doble clic en el título o use el botón de desacoplar. Puede llevarlo a otro monitor. Otro doble clic lo regresa a su lugar.
- **Para cerrarlo**, use la ✕ del título. Los demás paneles se expanden para ocupar el espacio.
- **Para volver a abrirlo**, use *Ver → Paneles* o su atajo. Reaparece donde estaba.
- **Para cambiar el tamaño**, arrastre el borde entre dos paneles. Cada panel tiene un tamaño mínimo útil y, si queda chico, muestra barras de desplazamiento en lugar de encimar el contenido.

La posición de todos los paneles se guarda al cerrar el programa.

## Diseños de columnas

*Ver → Diseño de columnas*:

| Diseño | Acomodo |
|---|---|
| 2 columnas: dos paneles de archivos | Favoritos/Carpetas, Panel 1 y Panel 2, sin herramientas |
| 3 columnas: dos paneles + herramientas a la derecha | Diseño inicial |
| 3 columnas: herramientas a la izquierda + dos paneles | Herramientas junto al árbol |
| 2 columnas: un panel + herramientas | Solo el Panel 1 y las herramientas |
| Paneles arriba/abajo + herramientas a la derecha | Panel 1 arriba y Panel 2 abajo |

![Diseño de 2 columnas](https://raw.githubusercontent.com/hfuentese/hf-file-explorer/main/docs/img/dos_columnas.png)

Otras opciones del mismo menú:

- **Restablecer diseño actual** (Ctrl+Shift+0): vuelve a acomodar todo según el diseño elegido.
- **Mis diseños guardados**:
  - *Guardar diseño actual…* lo guarda con un nombre, por ejemplo «Peritaje»;
  - al elegir un nombre de la lista, ese diseño se carga;
  - *Eliminar diseño* lo borra.
- **Bloquear posición de los paneles**: evita moverlos por accidente. Los paneles se siguen pudiendo cerrar y abrir.
- *Ver → Paneles → Mostrar todos los paneles* (Ctrl+Shift+9).

## Tema

*Ver → Tema*: **Sistema** (HF Azul, claro u oscuro según el equipo), **HF Azul**, **HF Azul oscuro**, **Claro**, **Oscuro**, Windows 11, Dracula, Nord, Solarized, Alto contraste y los temas que usted cree o importe, incluidos los de **Directory Opus**. Se guarda para la próxima vez. Vea [Temas](Temas).

Los iconos se dibujan con el color del tema y los botones tienen borde y cambian de color al pasar el mouse, al presionarlos y cuando están desactivados, para distinguirlos siempre del fondo.

## Idioma

*Ver → 🌐 Idioma / Language*: elija entre 10 idiomas o **Automático** (el de Ubuntu). Vea [Idiomas y traducciones](Idiomas).

![Tema claro](https://raw.githubusercontent.com/hfuentese/hf-file-explorer/main/docs/img/principal_claro.png)
