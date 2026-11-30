#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
VERSION="${APP_VERSION:-0.1.0}"
VERSION="${VERSION#v}"
DIST_DIR="$ROOT_DIR/dist/TechCursos"
PACKAGE_DIR="$ROOT_DIR/build/deb/tech-cursos"
OUTPUT_DIR="$ROOT_DIR/artifacts"
OUTPUT_FILE="$OUTPUT_DIR/tech-cursos_${VERSION}_amd64.deb"

if [[ ! "$VERSION" =~ ^[0-9][0-9A-Za-z.+~:-]*$ ]]; then
    echo "APP_VERSION inválida: $VERSION" >&2
    exit 1
fi

if [[ ! -x "$DIST_DIR/TechCursos" ]]; then
    echo "Build PyInstaller não encontrado em $DIST_DIR. Gere-o primeiro." >&2
    exit 1
fi

rm -rf "$PACKAGE_DIR"
mkdir -p \
    "$PACKAGE_DIR/DEBIAN" \
    "$PACKAGE_DIR/opt/tech-cursos" \
    "$PACKAGE_DIR/usr/bin" \
    "$PACKAGE_DIR/usr/share/applications" \
    "$PACKAGE_DIR/usr/share/icons/hicolor/scalable/apps" \
    "$OUTPUT_DIR"

cp -a "$DIST_DIR/." "$PACKAGE_DIR/opt/tech-cursos/"
sed "s/@VERSION@/$VERSION/" "$ROOT_DIR/packaging/linux/control.in" \
    > "$PACKAGE_DIR/DEBIAN/control"
cp "$ROOT_DIR/packaging/linux/tech-cursos.desktop" \
    "$PACKAGE_DIR/usr/share/applications/tech-cursos.desktop"
cp "$ROOT_DIR/packaging/linux/tech-cursos.svg" \
    "$PACKAGE_DIR/usr/share/icons/hicolor/scalable/apps/tech-cursos.svg"

cat > "$PACKAGE_DIR/usr/bin/tech-cursos" <<'EOF'
#!/bin/sh
exec /opt/tech-cursos/TechCursos "$@"
EOF
chmod 755 "$PACKAGE_DIR/usr/bin/tech-cursos"

dpkg-deb --build --root-owner-group "$PACKAGE_DIR" "$OUTPUT_FILE"
echo "Criado: $OUTPUT_FILE"
