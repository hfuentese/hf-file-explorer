# 4. Permisos y propietario

## Ver permisos

- Las columnas **Permisos** (por ejemplo `-rw-r--r--  0644`) y **Propietario** (`usuario:grupo`) aparecen en los dos paneles y con *Incluir subcarpetas*.
- El panel **Propiedades** indica además **su acceso** (lectura, escritura, ejecución) a ese elemento.
- El panel **Metadatos** muestra UID y GID numéricos.

## Editor de permisos (F4)

![Editor de permisos](https://raw.githubusercontent.com/hfuentese/hf-file-explorer/main/docs/img/permisos.png)

Se abre con **F4**, con *Operaciones → Permisos y propietario…*, con el clic derecho o con el botón del panel Propiedades.

| Sección | Opciones |
|---|---|
| **Permisos** | Casillas de Lectura, Escritura y Ejecución para Propietario, Grupo y Otros, más **SetUID**, **SetGID** y **Sticky** |
| **Octal** | Escriba el valor (por ejemplo `0755`); las casillas se actualizan solas y viceversa. Se muestra la forma simbólica (`rwxr-xr-x`) |
| **Rápidos** | Botones 644, 664, 600, 755, 775, 700 y 444 (solo lectura) |
| **Propietario y grupo** | Listas con los usuarios y grupos del sistema; también se puede escribir el nombre |
| **Aplicar a** | **Recursivo** sobre el contenido de las carpetas, con alcance a archivos y carpetas, solo archivos o solo carpetas |
| **Ejecución inteligente** | Da permiso de acceso (x) a las carpetas y se lo quita a los archivos, como `chmod X` |

### Aplicar

- **Aplicar**: usa sus permisos de usuario. Si alguno falla por falta de permiso, el programa ofrece reintentar como administrador.
- **Aplicar como administrador**: usa `pkexec`, que pide su contraseña en una ventana del sistema. Cambiar el propietario normalmente lo requiere.
- Con varios elementos, el programa pide confirmación indicando cuántos se modificarán.
- Los enlaces simbólicos no se modifican.

> **Nota pericial:** cambiar permisos o propietario modifica la fecha **ctime** (cambio de metadatos) de cada elemento. Por eso el editor está bloqueado en carpetas y unidades protegidas.

## Atajos

| Acción | Atajo |
|---|---|
| Permisos y propietario | F4 |
| Propiedades y metadatos (ventana) | Alt+Enter |
| Panel Propiedades | Ctrl+1 |
| Panel Metadatos | Ctrl+2 |
