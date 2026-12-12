# Estado actual

**Versión publicada:** 1.10.2 (11 de diciembre de 2026) · **Plataformas:** Ubuntu/Linux y Windows 10/11 · **Licencia:** GPL-3.0-or-later · **Plataforma probada:** Ubuntu 22.04 y 24.04 (Python 3 + PyQt5)

## Funciones terminadas

| Área | Estado | Notas |
|---|---|---|
| Doble panel, pestañas, vista plana, archivos ocultos | ✅ Estable | Desde 1.0 |
| Paneles móviles (arriba, abajo, lados, flotantes, en pestañas) y diseños guardados | ✅ Estable | 1.1 – 1.5 |
| Editor de permisos y propietario (con pkexec) | ✅ Estable | |
| Visor, metadatos (exiftool) y propiedades | ✅ Estable | |
| Detección de unidades externas y apertura automática | ✅ Estable | 1.2 |
| Protección en solo lectura predeterminada con escudo 🛡 | ✅ Estable | 1.6 |
| Favoritos con corazón y en el árbol | ✅ Estable | 1.3 – 1.4 |
| Certificación Digital Hash integrada | ✅ Estable | 1.6 |
| Pregunta al conectar: solo lectura / extracción / copia forense | ✅ Estable | 1.7 |
| Copia forense bit a bit (imagen .dd, dividida, clon, CD/DVD) | ✅ Estable | 1.7 — verificada bit a bit en pruebas |
| Extracción forense con manifiesto CSV y hashes verificables | ✅ Estable | 1.7 |
| Actas HTML/TXT y bitácoras selladas con SHA-256 | ✅ Estable | 1.7 |
| Interfaz en 10 idiomas con selector | ✅ Estable | 1.8 — traducción completa de los 922 textos |
| Nuevo nombre (HF File Explorer) e icono | ✅ Estable | 1.8 |
| Botones y casillas con contraste en temas claro y oscuro | ✅ Estable | 1.8 |
| Publicación automática del .deb en Releases | ✅ Estable | 1.8 |
| Versión para Windows 10/11 con instalador | ✅ Estable | 1.9 — sin permisos, protección USB ni copia forense todavía ([detalles](Windows)) |
| Panel Unidades: acceso rápido a USB, discos y CD/DVD | ✅ Nuevo | 1.10 — se actualiza solo ([detalles](Unidades-externas-y-protección#panel-unidades-acceso-rápido)) |
| Temas (9 incluidos), editor de temas e importación de Directory Opus (.dlt) | ✅ Nuevo | 1.10 ([detalles](Temas)) |
| Iconos con el color del tema | ✅ Nuevo | 1.10 |
| Paquete .deb, AppStream, página man | ✅ Estable | Lintian sin advertencias |
| Pruebas automáticas y GitHub Actions | ✅ Estable | 26 pruebas, revisión de traducciones y .deb en cada cambio |

## Limitaciones conocidas

- La protección es **por software**: no reemplaza a un bloqueador de escritura físico.
- La copia forense genera imágenes **RAW (.dd)**; todavía no E01 ni AFF4.
- Solo hay paquete **.deb** (Ubuntu/Debian). Otras distribuciones deben ejecutarlo desde el código.
- Las traducciones se hicieron con cuidado, pero aún no las ha revisado un hablante nativo de cada idioma; las correcciones son bienvenidas.
- La documentación y la wiki están solo en **español**.
- El montaje automático de GNOME puede montar la unidad antes que el programa; para evidencia original desactívelo (vea [Unidades externas](Unidades-externas-y-protección)).

¿Encontró un error? Repórtelo en [Issues](https://github.com/hfuentese/hf-file-explorer/issues/new/choose).
