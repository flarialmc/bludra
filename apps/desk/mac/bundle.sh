#!/usr/bin/env bash
# bundle.sh PROGRAM FOLDER: puts the built PROGRAM into FOLDER/Bedrock.app, signed only for this computer (ad hoc). An older one there is replaced.
set -euo pipefail
main() {
  local here program folder app work s
  here=$(cd "$(dirname "$0")" && pwd); program=${1:?the built program}; folder=${2:?the folder for Bedrock.app}
  work=$(mktemp -d "${TMPDIR:-/tmp}/desk-bundle.XXXXXX"); trap "rm -rf '$work'" EXIT
  app=$work/Bedrock.app; mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources" "$work/i.iconset" "$folder"
  cp "$program" "$app/Contents/MacOS/Bedrock"
  python3 -I "$here/icon.py" "$work/1024.png"
  for s in 16 32 128 256 512; do
    sips -z $s $s "$work/1024.png" --out "$work/i.iconset/icon_${s}x$s.png" > /dev/null
    sips -z $((s * 2)) $((s * 2)) "$work/1024.png" --out "$work/i.iconset/icon_${s}x$s@2x.png" > /dev/null
  done
  iconutil -c icns "$work/i.iconset" -o "$app/Contents/Resources/Bedrock.icns"
  cat > "$app/Contents/Info.plist" <<P
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleName</key><string>Bedrock</string><key>CFBundleDisplayName</key><string>Bedrock</string>
<key>CFBundleIdentifier</key><string>ghidra-blood.desk</string><key>CFBundleExecutable</key><string>Bedrock</string>
<key>CFBundleIconFile</key><string>Bedrock</string><key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>0.1</string><key>CFBundleVersion</key><string>1</string>
<key>LSMinimumSystemVersion</key><string>15.0</string><key>NSHighResolutionCapable</key><true/>
<key>LSApplicationCategoryType</key><string>public.app-category.developer-tools</string>
</dict></plist>
P
  plutil -lint -s "$app/Contents/Info.plist"
  codesign --force --sign - "$app"; codesign --verify --strict "$app"
  if [ -e "$folder/Bedrock.app" ]; then
    [ "$(plutil -extract CFBundleIdentifier raw "$folder/Bedrock.app/Contents/Info.plist" 2> /dev/null)" = ghidra-blood.desk ] || { echo "$folder/Bedrock.app is something else" >&2; exit 1; }
    mv "$folder/Bedrock.app" "$work/old.app"
  fi
  mv "$app" "$folder/Bedrock.app"
  echo "$folder/Bedrock.app"
}
main "$@"; exit
