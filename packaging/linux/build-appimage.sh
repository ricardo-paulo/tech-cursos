#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
VERSION="${APP_VERSION:-0.1.0}"
VERSION="${VERSION#v}"
DIST_DIR="$ROOT_DIR/dist/TechCursos"
APPDIR="$ROOT_DIR/build/appimage/TechCursos.AppDir"
TOOL="$ROOT_DIR/build/appimagetool-x86_64.AppImage"
OUTPUT_DIR="$ROOT_DIR/artifacts"
OUTPUT_FILE="$OUTPUT_DIR/TechCursos-${VERSION}-x86_64.AppImage"
TOOL_URL="https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage"

if [[ ! "$VERSION" =~ ^[0-9][0-9A-Za-z.+~:-]*$ ]]; then
    echo "APP_VERSION inválida: $VERSION" >&2
    exit 1
fi

if [[ "$(uname -m)" != "x86_64" ]]; then
    echo "O AppImage deve ser gerado em um runner x86_64." >&2
    exit 1
fi

if [[ ! -x "$DIST_DIR/TechCursos" ]]; then
    echo "Build PyInstaller não encontrado em $DIST_DIR. Gere-o primeiro." >&2
    exit 1
fi

mkdir -p "$ROOT_DIR/build" "$OUTPUT_DIR"
curl -fsSL "$TOOL_URL" -o "$TOOL"
chmod +x "$TOOL"

rm -rf "$APPDIR"
mkdir -p \
    "$APPDIR/opt/tech-cursos" \
    "$APPDIR/usr/share/icons/hicolor/scalable/apps"
cp -a "$DIST_DIR/." "$APPDIR/opt/tech-cursos/"
cp "$ROOT_DIR/packaging/linux/AppRun" "$APPDIR/AppRun"
chmod 755 "$APPDIR/AppRun"
sed 's/^Exec=tech-cursos$/Exec=AppRun/' \
    "$ROOT_DIR/packaging/linux/tech-cursos.desktop" \
    > "$APPDIR/tech-cursos.desktop"
cp "$ROOT_DIR/packaging/linux/tech-cursos.svg" \
    "$APPDIR/tech-cursos.svg"
cp "$ROOT_DIR/packaging/linux/tech-cursos.svg" \
    "$APPDIR/usr/share/icons/hicolor/scalable/apps/tech-cursos.svg"

APPIMAGE_EXTRACT_AND_RUN=1 "$TOOL" "$APPDIR" "$OUTPUT_FILE"
echo "Criado: $OUTPUT_FILE"
