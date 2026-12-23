# 15. Intercambio entre HexaForensic, BioClave y HF File Explorer

Los tres programas forman **Hexa Forensic Framework** y son independientes: cada uno se instala y funciona solo. Para pasarse información usan un archivo común, el **paquete de intercambio `.hfx`**, que cualquiera de ellos puede crear y abrir.

| De → a | Qué viaja |
|---|---|
| HF File Explorer → HexaForensic | Archivos elegidos o el resultado de una extracción, con los datos del caso |
| HF File Explorer → BioClave | Imágenes de huellas |
| HexaForensic → BioClave | Imágenes de una evidencia, con el caso y la ruta de donde salieron |
| HexaForensic → HF File Explorer | Archivos de las evidencias e informes, para revisarlos o entregarlos |
| BioClave → HexaForensic | Una comparación: sus registros, las dos huellas y los dictámenes PDF |
| BioClave → HF File Explorer | Lo mismo, para revisarlo o entregarlo |

Nada se envía por la red: se crea un archivo y usted decide dónde guardarlo y con qué programa abrirlo.

## Formato (versión 1)

Un ZIP con `intercambio.json` en la raíz y los archivos dentro de `archivos/`.

```json
{
  "formato": "hf-intercambio",
  "version": 1,
  "origen": {"aplicacion": "HF File Explorer", "version": "1.13"},
  "creado": "2026-12-23T09:30:00-08:00",
  "caso": {"expediente": "917/2026", "indicio": "INDICIO 1", "descripcion": "…", "perito": "…", "notas": "…"},
  "archivos": [
    {
      "ruta": "archivos/fotos/huella.png",
      "nombre": "huella.png",
      "tipo": "archivo",
      "bytes": 48213,
      "sha256": "…",
      "modificado": "2026-12-20T18:02:11-08:00",
      "procedencia": "ruta o evidencia de origen"
    }
  ]
}
```

- `tipo`: `archivo`, `huella`, `dictamen`, `informe` o `bioclave`. Un valor desconocido se trata como `archivo`.
- `caso`, `modificado` y `procedencia` son opcionales.
- `bioclave` es una base `bioclave-bd.json` con `meta.parcial = true`: solo lleva los registros de una comparación, sin cambiar sus hashes.

## Reglas para quien lee

- Rechazar una `version` mayor que la conocida.
- Rechazar rutas fuera de `archivos/`, absolutas, con `..` o repetidas.
- Comprobar tamaño y SHA-256 de cada archivo, y avisar de los que falten, no coincidan o no estén en el índice.
- No sobrescribir archivos al extraer.

## Qué garantiza y qué no

Los hashes detectan daños y cambios accidentales. **No son una firma**: quien altere un paquete a propósito también puede recalcularlos. Al entregar un paquete, anote el SHA-256 del `.hfx` en el acta; con él se comprueba que es el mismo archivo.

En un paquete de BioClave, cada registro se comprueba con su propio hash. Como solo van los registros de una comparación, no permite saber si faltan otros; para comprobar la cadena completa, importe la carpeta `datos` de BioClave en HexaForensic.
