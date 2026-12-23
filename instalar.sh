#!/bin/bash
# Instalador de HF File Explorer para Ubuntu (sin paquete .deb)
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
echo "== Instalando dependencias (pedirá su contraseña) =="
sudo apt update
sudo apt install -y python3-pyqt5 libqt5svg5 qttranslations5-l10n libimage-exiftool-perl udisks2 xorriso
APP="$HOME/.local/share/hf-file-explorer"
mkdir -p "$APP/idiomas" "$HOME/.local/bin" "$HOME/.local/share/applications" \
         "$HOME/.local/share/icons/hicolor/scalable/apps" "$HOME/.local/share/metainfo"
# Quitar instalaciones anteriores (Explorador Forense / Explorador Dual)
rm -rf "$HOME/.local/share/explorador-forense" "$HOME/.local/share/explorador-dual"
rm -f "$HOME/.local/share/applications/mx.hectorfe.ExploradorForense.desktop" \
      "$HOME/.local/share/applications/explorador-forense.desktop" \
      "$HOME/.local/share/metainfo/mx.hectorfe.ExploradorForense.metainfo.xml"
cp "$DIR/HFFileExplorer.py" "$DIR/i18n.py" "$DIR/plataforma.py" "$DIR/temas.py" "$DIR/iconos_ui.py" "$DIR/entrega_custodia.py" "$DIR/intercambio.py" "$DIR/intercambio_ui.py" "$DIR/certificacion_core.py" "$DIR/certificacion_hash.py" \
   "$DIR/forense_adquisicion.py" "$DIR/adquisicion_helper.py" "$DIR/hf-file-explorer.svg" "$APP/"
cp "$DIR"/idiomas/*.json "$APP/idiomas/"
cp "$DIR/hf-file-explorer.svg" "$HOME/.local/share/icons/hicolor/scalable/apps/"
cp "$DIR/paquete/mx.hectorfe.HFFileExplorer.metainfo.xml" "$HOME/.local/share/metainfo/"
cat > "$HOME/.local/bin/hf-file-explorer" <<EOS
#!/bin/bash
exec python3 "$APP/HFFileExplorer.py" "\$@"
EOS
chmod +x "$HOME/.local/bin/hf-file-explorer"
ln -sf hf-file-explorer "$HOME/.local/bin/explorador-forense"
sed "s#^Exec=hf-file-explorer#Exec=$HOME/.local/bin/hf-file-explorer#" "$DIR/paquete/mx.hectorfe.HFFileExplorer.desktop" \
    > "$HOME/.local/share/applications/mx.hectorfe.HFFileExplorer.desktop"
update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true
gtk-update-icon-cache "$HOME/.local/share/icons/hicolor" 2>/dev/null || true
echo
echo "Listo. Búsquelo en el menú de aplicaciones como 'HF File Explorer'"
echo "o ejecútelo con:  hf-file-explorer"
