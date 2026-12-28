# 7. Unidades externas y protección en solo lectura

![Unidad USB abierta en modo protegido](https://raw.githubusercontent.com/hfuentese/hf-file-explorer/main/docs/img/usb_protegida.png)

## Qué unidades se detectan

| Tipo | Cómo se identifica |
|---|---|
| **Memoria USB** | Unidad USB o extraíble |
| **Disco duro externo** | Unidad USB rotacional o de más de 300 GB |
| **CD/DVD/Blu-ray** | Unidad óptica con disco |
| **Tarjeta de memoria** | Lector SD/MMC |

Los discos internos del equipo no se tratan como unidades externas.

## Qué pasa al conectar una unidad

De forma predeterminada, primero aparece el diálogo **«Unidad conectada»**, que pregunta si quiere **solo lectura**, **lectura y escritura**, **extracción forense**, **copia forense bit a bit** o **copia de entrega con cadena de custodia** (copiar archivos A la unidad), y si desea **registrar una bitácora**. Vea [Copia forense, extracción forense, actas y bitácoras](Copia-y-extracción-forense).

Con **Solo lectura** (o si desactivó la pregunta):

1. La aplicación la detecta en un par de segundos y avisa: *«Unidad conectada: Memoria USB: KINGSTON (/dev/sdb1, vfat, 16 GB)»*.
2. La monta con la opción `ro` del sistema. Si Ubuntu ya la había montado en lectura/escritura, la desmonta y la vuelve a montar en solo lectura.
3. La abre en una **pestaña nueva** del panel elegido (Panel 1, Panel 2 o panel activo).
4. Con la protección activada (opción predeterminada), queda **protegida**:
   - la pestaña y el título del panel muestran **🔒**;
   - la barra de estado del panel indica **🔒 UNIDAD PROTEGIDA** y, si aplica, **montada en solo lectura**;
   - el borde del panel se pone rojo.
5. El aviso explica cómo desactivar la protección.

Con **Lectura y escritura**, la unidad se abre sin protección y montada con la opción `rw`, lista para copiar, borrar o modificar archivos. No la use con evidencia original.

Con la pregunta desactivada, el montaje con `ro` depende de *Montar en solo lectura a nivel sistema* (Preferencias → Unidades externas).

Al **retirar** la unidad, las pestañas que la mostraban regresan a la carpeta personal y su protección se borra. Si abre el programa con unidades ya conectadas, también se protegen.

## Qué queda bloqueado en una unidad protegida

Dentro de la unidad **no se puede**:

- copiar, mover ni pegar hacia ella;
- crear carpetas o archivos;
- renombrar (individual o masivo) ni deshacer renombrados;
- enviar a la papelera ni eliminar, tampoco desde Certificación Digital Hash;
- cambiar permisos o propietario;
- guardar reportes en ella.

Se muestra el aviso *«Operación bloqueada: la ubicación está protegida (solo lectura)»*.

**Sí se puede** navegar, ver, previsualizar, calcular hashes, ver metadatos y **copiar desde la unidad** hacia su carpeta de trabajo.

## El escudo 🛡 de protección

Está siempre visible en la **barra de estado** (abajo a la derecha) y en la **barra de herramientas**:

- **🛡 Protección de unidades: ACTIVA (n)**, en verde: las unidades nuevas se protegen. *n* es el número de unidades protegidas en este momento.
- **⚠ Protección de unidades: DESACTIVADA**, en naranja: las unidades nuevas no se protegen.

Al pasar el mouse explica el estado. Al hacer clic abre su menú:

| Opción | Efecto |
|---|---|
| Proteger automáticamente al conectar (solo lectura) | Activa o desactiva la protección predeterminada. Al desactivarla, el programa pide confirmación |
| Además montar en solo lectura a nivel sistema | Monta con `ro`, así ningún programa puede escribir en la unidad |
| Detectar unidades al conectarlas | Activa o desactiva la detección |
| Proteger ahora todas las unidades conectadas | Protege lo que ya esté conectado |
| Quitar la protección de todas las unidades conectadas… | Pide confirmación |
| ¿Cómo funciona y cómo desactivarla? | Ayuda |
| Preferencias de unidades… | Abre Preferencias |

## Bloquear y desbloquear una unidad en vivo

Una unidad externa se puede **desbloquear para escribir** y **volver a bloquear** cuando quiera, sin desconectarla:

- **Candado del panel** 🔒/🔓 (junto a la ruta) cuando el panel muestra la unidad: un clic la desbloquea, otro clic la bloquea. Sin preguntas.
- **Panel Unidades**: elija la unidad y pulse **🔓 Desbloquear** o **🔒 Bloquear**. Cada unidad muestra si está *bloqueada* o *se puede escribir*.
- **Clic derecho** en la unidad (panel Unidades o menú Unidades): *🔓 Desbloquear: permitir escribir* o *🔒 Bloquear: solo lectura*.
- Si intenta copiar, mover, borrar o renombrar en una unidad bloqueada, el programa **pregunta si quiere desbloquearla**.

En cada cambio el programa **desmonta la unidad y la vuelve a montar** con el permiso elegido (tarda unos segundos): al desbloquear, en lectura/escritura y sin protección; al bloquear, en solo lectura y protegida. Las pestañas abiertas en la unidad se conservan. Lo elegido se respeta hasta que la desconecte, y cada cambio queda en la bitácora.

> Si no se puede volver a montar, normalmente es porque hay un archivo de la unidad abierto en otro programa o terminal: ciérrelo e inténtelo de nuevo. Si el sistema solo permite solo lectura (seguro contra escritura, CD/DVD, errores en la unidad), el programa lo avisa y la deja bloqueada.

## Cómo desactivar la protección

- **Una sola unidad**: clic en el **candado 🔒** del panel o *🔓 Desbloquear* en el panel Unidades (vea arriba).
- **Todas las unidades conectadas**: escudo 🛡 → *Quitar la protección de todas las unidades conectadas…*
- **Las próximas unidades**: escudo 🛡 → desmarque *Proteger automáticamente al conectar*, o *Preferencias → Unidades externas*.

## Montaje en solo lectura a nivel sistema (recomendado con evidencia)

La protección de la aplicación solo actúa dentro de este programa. Con **«Montar en solo lectura a nivel sistema»**, la unidad se monta con la opción `ro` mediante `udisksctl`, y **ningún programa** puede escribir en ella.

Ubuntu suele montar las unidades en lectura/escritura en cuanto se conectan. Si eso pasa, la aplicación **la vuelve a montar en solo lectura** de inmediato.

Para **máxima garantía**, en *Preferencias → Unidades externas* use el botón **«Desactivar automontaje»**. Así Ubuntu no monta la unidad por su cuenta y la aplicación la monta directamente en solo lectura. El mismo botón la vuelve a activar.

> La protección por software **no sustituye** a un bloqueador de escritura físico para evidencia original.

## Panel Unidades (acceso rápido)

A la izquierda, arriba de *Favoritos*, el panel **Unidades** muestra siempre lo que hay conectado: memorias USB, discos externos, tarjetas, CD/DVD, otros montajes y la raíz del sistema. En Windows muestra las unidades C:, D:, E:…

- Se actualiza **solo** al conectar, montar, desmontar o quitar una unidad, aunque el programa ya estuviera abierto. El botón ⟳ lo actualiza a mano.
- Cada unidad muestra su nombre y, abajo, tipo, tamaño, sistema de archivos y si está **sin montar**, **protegida** o en **solo lectura**.
- **Clic**: abre la unidad en el panel activo. Si está sin montar, pregunta si quiere abrirla en solo lectura o en lectura y escritura, aunque antes la haya ignorado.
- **Clic derecho**: abrir en pestaña nueva o en el otro panel, copiar ruta, agregar a favoritos y las mismas acciones del menú Unidades (proteger, extracción forense, copia bit a bit, desmontar, expulsar).
- Se muestra u oculta con **Ctrl+5** o *Ver → Paneles → Unidades*. Se puede arrastrar a otra orilla como los demás paneles.

En la barra de herramientas, el botón **Unidades** despliega la misma lista como menú.

## Menú Unidades

Para cada unidad externa conectada:

- **Montada**: Abrir, 🔒 Bloquear / 🔓 Desbloquear, Desmontar, Expulsar (desmontar y apagar).
- **Sin montar**: Montar en solo lectura o Montar en lectura y escritura.
- Las unidades cifradas (LUKS, BitLocker) o especiales se indican, pero no se montan desde aquí.

El menú también lista otros puntos de montaje (`/media`, `/mnt`) y la raíz del sistema.

## Vigilancia en segundo plano

Con *Preferencias → Unidades externas → «Vigilar en segundo plano (iniciar con la sesión)»*:

- la aplicación arranca al iniciar sesión, sin ventana, y deja un ícono en la bandeja;
- al conectar una unidad, se abre sola;
- al cerrar la ventana sigue vigilando; para cerrarla del todo use **Archivo → Salir** (Ctrl+Q) o el menú del ícono.

**«No abrir también el explorador de Ubuntu»** evita que se abran dos ventanas al conectar una unidad.
