#!/bin/bash
# Build macOS .app bundle for Chess Game
# Usage: ./build_app.sh [output_dir]

set -e

OUTPUT="${1:-$HOME/Desktop}"
APP_NAME="Chess.app"
APP_PATH="$OUTPUT/$APP_NAME"

echo "🏗  正在构建 $APP_NAME ..."

# Create app bundle structure
rm -rf "$APP_PATH"
mkdir -p "$APP_PATH/Contents/MacOS"
mkdir -p "$APP_PATH/Contents/Resources"

# Write Info.plist
cat > "$APP_PATH/Contents/Info.plist" << 'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleExecutable</key>
    <string>Chess</string>
    <key>CFBundleIdentifier</key>
    <string>com.chess.app</string>
    <key>CFBundleName</key>
    <string>国际象棋</string>
    <key>CFBundleDisplayName</key>
    <string>国际象棋</string>
    <key>CFBundleVersion</key>
    <string>2.1</string>
    <key>CFBundleShortVersionString</key>
    <string>2.1</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>CFBundleSignature</key>
    <string>????</string>
    <key>LSMinimumSystemVersion</key>
    <string>13.0</string>
    <key>NSHighResolutionCapable</key>
    <true/>
</dict>
</plist>
PLIST

# Copy Python app
cp "$(dirname "$0")/chess_app.py" "$APP_PATH/Contents/Resources/chess_app.py"

# Write launcher script
cat > "$APP_PATH/Contents/MacOS/Chess" << 'LAUNCHER'
#!/bin/bash
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
RESOURCES_DIR="$(dirname "$SCRIPT_DIR")/Resources"
PYTHON_SCRIPT="$RESOURCES_DIR/chess_app.py"

PYTHON=""
for p in /opt/homebrew/bin/python3 /usr/local/bin/python3 /usr/bin/python3; do
    if [ -x "$p" ]; then PYTHON="$p"; break; fi
done

if [ -z "$PYTHON" ]; then
    osascript -e 'display dialog "Python 3 未安装。请先安装 Python 3。" with title "国际象棋" buttons {"OK"} default button "OK" with icon stop'
    exit 1
fi

exec "$PYTHON" "$PYTHON_SCRIPT"
LAUNCHER

chmod +x "$APP_PATH/Contents/MacOS/Chess"

echo "✅ 构建完成: $APP_PATH"
echo "💡 首次打开请右键 → 打开（跳过未签名提示）"
