#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
VERSION="${APP_VERSION:-0.1.0}"
VERSION="${VERSION#v}"
DIST_DIR="$ROOT_DIR/dist/TechCursos"
APPDIR="$ROOT_DIR/build/appimage/TechCursos.AppDir"
TOOL="$ROOT_DIR/build/appimagetool-x86_64.AppImage"
RUNTIME_FILE="$ROOT_DIR/build/runtime-x86_64"
RUNTIME_METADATA="$ROOT_DIR/build/type2-runtime-release.json"
OUTPUT_DIR="$ROOT_DIR/artifacts"
OUTPUT_FILE="$OUTPUT_DIR/TechCursos-${VERSION}-x86_64.AppImage"
TOOL_URL="https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage"
RUNTIME_API="https://api.github.com/repos/AppImage/type2-runtime/releases/tags/continuous"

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
curl -fsSL -H 'Accept: application/vnd.github+json' \
    "$RUNTIME_API" -o "$RUNTIME_METADATA"

read -r RUNTIME_ASSET_URL RUNTIME_SHA256 < <(
    python - "$RUNTIME_METADATA" <<'PY'
import json
import sys

with open(sys.argv[1], encoding="utf-8") as release_file:
    release = json.load(release_file)

runtime = next(
    asset for asset in release["assets"] if asset["name"] == "runtime-x86_64"
)
digest = runtime.get("digest", "")
if not digest.startswith("sha256:"):
    raise SystemExit("O release não forneceu um SHA-256 para o runtime.")

print(runtime["url"], digest.removeprefix("sha256:"))
PY
)

curl -fSL --retry 4 --retry-all-errors --retry-delay 2 \
    -H 'Accept: application/octet-stream' \
    -H 'X-GitHub-Api-Version: 2022-11-28' \
    "$RUNTIME_ASSET_URL" -o "$RUNTIME_FILE"
printf '%s  %s\n' "$RUNTIME_SHA256" "$RUNTIME_FILE" | sha256sum --check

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
python - "$ROOT_DIR/packaging/linux/tech-cursos.svg" \
    "$APPDIR/tech-cursos.png" <<'PY'
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

renderer = QSvgRenderer(sys.argv[1])
if not renderer.isValid():
    raise SystemExit(f"Ícone SVG inválido: {sys.argv[1]}")

image = QImage(256, 256, QImage.Format.Format_ARGB32_Premultiplied)
image.fill(Qt.GlobalColor.transparent)
painter = QPainter(image)
renderer.render(painter)
painter.end()

if not image.save(sys.argv[2], "PNG"):
    raise SystemExit(f"Não foi possível gerar o ícone: {sys.argv[2]}")
PY
cp "$APPDIR/tech-cursos.png" "$APPDIR/.DirIcon"
cp "$ROOT_DIR/packaging/linux/tech-cursos.svg" \
    "$APPDIR/usr/share/icons/hicolor/scalable/apps/tech-cursos.svg"

APPIMAGE_EXTRACT_AND_RUN=1 "$TOOL" --no-appstream \
    --runtime-file "$RUNTIME_FILE" "$APPDIR" "$OUTPUT_FILE"
echo "Criado: $OUTPUT_FILE"
