#!/bin/bash
# Construye el paquete .deb de HF File Explorer.  Uso:  ./construir_deb.sh
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
VER=$(grep -oP 'APP_VERSION = "\K[^"]+' "$DIR/HFFileExplorer.py")
PKG=hf-file-explorer
B="$(mktemp -d)/${PKG}_${VER}_all"
ID=mx.hectorfe.HFFileExplorer
SHARE="$B/usr/share/$PKG"
install -d "$B/DEBIAN" "$B/usr/bin" "$SHARE/idiomas" "$B/usr/share/applications" \
           "$B/usr/share/metainfo" "$B/usr/share/icons/hicolor/scalable/apps" \
           "$B/usr/share/doc/$PKG" "$B/usr/share/man/man1"
install -m 644 "$DIR/HFFileExplorer.py" "$DIR/i18n.py" "$DIR/plataforma.py" "$DIR/temas.py" "$DIR/iconos_ui.py" "$DIR/entrega_custodia.py" "$DIR/intercambio.py" "$DIR/intercambio_ui.py" "$DIR/certificacion_core.py" "$DIR/certificacion_hash.py" \
               "$DIR/forense_adquisicion.py" "$DIR/hf-file-explorer.svg" "$SHARE/"
install -m 755 "$DIR/adquisicion_helper.py" "$SHARE/"
install -m 644 "$DIR"/idiomas/*.json "$SHARE/idiomas/"
printf '#!/bin/sh\nexec python3 /usr/share/hf-file-explorer/HFFileExplorer.py "$@"\n' > "$B/usr/bin/$PKG"
chmod 755 "$B/usr/bin/$PKG"
ln -s "$PKG" "$B/usr/bin/explorador-forense"   # compatibilidad con nombres anteriores
ln -s "$PKG" "$B/usr/bin/explorador-dual"
install -m 644 "$DIR/paquete/$ID.desktop" "$B/usr/share/applications/"
install -m 644 "$DIR/paquete/$ID.metainfo.xml" "$B/usr/share/metainfo/"
install -m 644 "$DIR/hf-file-explorer.svg" "$B/usr/share/icons/hicolor/scalable/apps/"
for s in 32 48 64 128 256 512; do
  install -d "$B/usr/share/icons/hicolor/${s}x${s}/apps"
  install -m 644 "$DIR/iconos/hf-file-explorer-$s.png" "$B/usr/share/icons/hicolor/${s}x${s}/apps/hf-file-explorer.png"
done
install -m 644 "$DIR/paquete/copyright" "$B/usr/share/doc/$PKG/"
gzip -9n -c "$DIR/paquete/hf-file-explorer.1" > "$B/usr/share/man/man1/$PKG.1.gz"
{
  echo "$PKG ($VER) noble; urgency=medium"
  echo
  echo "  * Versión $VER. Ver CHANGELOG.md para el detalle de cambios."
  echo
  echo " -- M.C. Hector Fuentes Estolano <perito@hectorfe.com>  $(date -R)"
} | gzip -9n > "$B/usr/share/doc/$PKG/changelog.gz"
chmod 644 "$B/usr/share/man/man1/$PKG.1.gz" "$B/usr/share/doc/$PKG/changelog.gz"
ln -s "$PKG.1.gz" "$B/usr/share/man/man1/explorador-forense.1.gz"
ln -s "$PKG.1.gz" "$B/usr/share/man/man1/explorador-dual.1.gz"
SIZE=$(du -sk --exclude=DEBIAN "$B" | cut -f1)
cat > "$B/DEBIAN/control" <<EOC
Package: $PKG
Version: $VER
Section: utils
Priority: optional
Architecture: all
Installed-Size: $SIZE
Depends: python3, python3-pyqt5, libqt5svg5, qttranslations5-l10n
Provides: explorador-forense, explorador-dual
Conflicts: explorador-forense, explorador-dual
Replaces: explorador-forense, explorador-dual
Recommends: udisks2, xorriso, libimage-exiftool-perl, pkexec | policykit-1, exfatprogs, dosfstools, fdisk
Suggests: fonts-noto-cjk
Maintainer: M.C. Hector Fuentes Estolano <perito@hectorfe.com>
Homepage: https://github.com/hfuentese/hf-file-explorer
Description: secure file explorer with hashes and USB drive protection
 HF File Explorer (formerly Explorador Forense) is a dual-pane file explorer
 that opens USB drives, CD/DVD and external disks read-only by default,
 calculates hashes (MD5, SHA1, CRC32, SHA-256, SHA-384, SHA-512), makes
 verified copies, bit-by-bit forensic images and forensic file extractions
 with reports and logs. Movable panels: viewer, properties, metadata, hash
 and favorites. Interface in 10 languages: Spanish (Mexico, Latin America,
 Spain), English (US, UK), Portuguese, French, German, Russian and Chinese.
EOC
(cd "$B" && find usr -type f -exec md5sum {} + > DEBIAN/md5sums)
chmod 644 "$B/DEBIAN/control" "$B/DEBIAN/md5sums"
find "$B" -type d -exec chmod 755 {} +
dpkg-deb --root-owner-group --build "$B" "$DIR/${PKG}_${VER}_all.deb"
echo "Paquete listo: $DIR/${PKG}_${VER}_all.deb"
