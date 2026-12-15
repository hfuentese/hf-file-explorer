# 3. Navegación y operaciones con archivos

## Navegación

| Acción | Cómo |
|---|---|
| Abrir carpeta o archivo | Doble clic o Enter. Los archivos se abren con la aplicación predeterminada |
| Subir a la carpeta padre | Retroceso o Alt+↑ (la carpeta de la que salió queda seleccionada) |
| Atrás / Adelante | Alt+← / Alt+→ |
| Escribir una ruta | Ctrl+L |
| Cambiar de panel | Tab |
| Intercambiar las carpetas de los dos paneles | Ctrl+U |
| Que el otro panel muestre la misma carpeta | Ctrl+= |
| Actualizar | Ctrl+R |
| Mostrar archivos ocultos | Ctrl+H |
| Abrir una terminal en la carpeta actual | F9 |

## Selección

| Acción | Atajo |
|---|---|
| Seleccionar todo | Ctrl+A |
| Deseleccionar todo | Ctrl+Shift+A |
| Invertir selección | Ctrl+I |
| Seleccionar por patrón (ej. `*.jpg;*.png`) | Ctrl++ |
| Copiar la ruta completa | Ctrl+Shift+C |

## Copiar, mover y eliminar

| Operación | Atajo | Detalle |
|---|---|---|
| Copiar al otro panel | F5 | Pide confirmación y muestra el destino |
| Copia verificada (SHA-256) | Shift+F5 | Compara el hash del original y de la copia. Vea [Herramientas forenses](Herramientas-forenses) |
| Mover al otro panel | F6 | Si el origen y el destino están en la misma unidad, solo cambia la ubicación (es instantáneo) |
| Nueva carpeta | F7 | |
| Nuevo archivo vacío | Shift+F4 | |
| Renombrar | F2 | Con varios elementos seleccionados abre el renombrado masivo |
| Enviar a la papelera | Supr o F8 | Usa la papelera de Ubuntu |
| Eliminar permanentemente | Shift+Supr | Pide confirmación. No se puede deshacer |

- **Las copias conservan las fechas** de modificación y acceso, los permisos y los enlaces simbólicos (se copian como enlaces, sin seguirlos).
- **Conflictos de nombre**: si un elemento ya existe en el destino, puede elegir **Conservar ambos** (agrega «(1)», «(2)»…), **Sobrescribir** u **Omitir existentes**.
- Copiar o mover una carpeta dentro de sí misma queda bloqueado.
- Las operaciones largas muestran una ventana de avance con botón **Cancelar**. Una copia cancelada no deja archivos a medias.

### Ventana de progreso al copiar o mover

![Ventana de progreso](https://raw.githubusercontent.com/hfuentese/hf-file-explorer/main/docs/img/copia_progreso.png)

- **Gráfica de velocidad**: la zona sombreada es lo que ya se copió; la línea muestra la velocidad en cada momento.
- **Avance total y del archivo actual**, con tamaño copiado, velocidad promedio y tiempo restante.
- **Lista de archivos** con su estado: *Pendiente*, *▶ Copiando…*, *✓ Listo*, *✗ Error* u *Omitido*. El botón **Ocultar archivos** la esconde.
- **Si la unidad deja de responder** más de 15 segundos (memoria dañada, lenta o con la conexión USB floja), aparece un aviso en rojo. Puede esperar o cancelar; la cancelación ocurre en cuanto la unidad vuelve a responder.
- **Cerrar al terminar** (activado): desactívelo para revisar la lista al final.
- Si el otro panel está cerrado, F5 y F6 lo vuelven a mostrar para que vea el destino.

## Portapapeles y arrastrar y soltar

- **Ctrl+C / Ctrl+X / Ctrl+V**: copiar, cortar y pegar. Es compatible con el explorador de archivos de Ubuntu: puede copiar en uno y pegar en el otro.
- «Pegar» solo se habilita cuando hay archivos en el portapapeles.
- **Arrastrar y soltar** entre paneles, sobre una carpeta o desde otras aplicaciones: **copia**. Si mantiene **Shift** al soltar, **mueve**.

## Renombrado masivo (Ctrl+M)

![Renombrado masivo](https://raw.githubusercontent.com/hfuentese/hf-file-explorer/main/docs/img/renombrado_masivo.png)

- **Plantilla** con estas variables:

  | Variable | Se reemplaza por |
  |---|---|
  | `{nombre}` | Nombre sin extensión |
  | `{ext}` | Extensión, con el punto |
  | `{n}` | Contador (inicio y número de dígitos configurables) |
  | `{fecha}` | Fecha de modificación `AAAAMMDD` |
  | `{hora}` | Hora de modificación `HHMMSS` |
  | `{carpeta}` | Nombre de la carpeta que lo contiene |

- **Buscar → reemplazar**, con texto simple o **expresión regular**.
- **Mayúsculas**: sin cambio, minúsculas, MAYÚSCULAS o Tipo Título.
- **Vista previa** con el estado de cada nombre: OK, sin cambio, nombre inválido, duplicado o ya existe. El botón *Renombrar* solo se activa si no hay errores.
- Se puede intercambiar nombres entre archivos (A↔B) porque el cambio se hace en dos pasos.

## Deshacer renombrado (Ctrl+Z)

Deshace el último renombrado, ya sea individual o masivo. Se pueden deshacer varios, en orden inverso.

## Incluir subcarpetas (Ctrl+Shift+F)

Muestra **todos los archivos de todas las subcarpetas** en una sola lista, con su ruta relativa. Sobre esa lista puede ordenar, filtrar, copiar, calcular hash, cambiar permisos y exportar. Se desactiva con el mismo botón o al cambiar de carpeta. (En versiones anteriores se llamaba *Vista plana*.)

La lista se llena poco a poco mientras se recorren las subcarpetas; la barra de estado dice *Buscando en subcarpetas…* y el programa sigue respondiendo. En carpetas enormes (por ejemplo `/` o un disco completo) se muestran los primeros 200 000 archivos; para ver el resto, entre a una subcarpeta.

## Comparar paneles (Ctrl+K)

Compara las carpetas de los dos paneles por nombre, tamaño y fecha de modificación. Selecciona en cada panel lo que **solo existe en ese lado** y lo que **tiene el mismo nombre pero distinto tamaño o fecha**, y muestra un resumen.

## Búsqueda (Ctrl+F)

- Busca **por nombre** con comodines separados por `;`, por ejemplo `*.jpg;*.png`. Si escribe texto sin comodines, busca nombres que lo contengan.
- Busca **por texto dentro de los archivos**, en archivos de hasta 200 MB.
- Opciones: ignorar mayúsculas e incluir ocultos.
- Doble clic en un resultado para ir a él en el panel activo.
- El botón **«Certificación Digital Hash de resultados…»** calcula los hashes de los resultados seleccionados o de todos.
