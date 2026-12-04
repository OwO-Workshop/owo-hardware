#!/usr/bin/env bash
# Builds, tests, packages, and installs OwO Helper for Apple Silicon Macs (arm64-apple-macos15).
#
#   ./install.sh                 install or update into ~/Applications
#   ./install.sh uninstall       remove app from ~/Applications and /Applications, keep ~/.config/owo/
#   ./install.sh build           build OwO Helper.app only, install nothing
#   ./install.sh dmg             build OwOHelper.dmg for Apple Silicon Macs, install nothing
#   ./install.sh test            run the Swift core unit tests
#   ./install.sh release <tag>   maintainer only: build OwOHelper.dmg and publish a GitHub release
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd -P)"
cd -- "$SCRIPT_DIR"

ID="dev.constdecimalserrno.owo-helper"
LEGACY_ID="dev.constdecimalserrno.uwu"
NAME="OwO Helper"
EXE="OwOHelper"

# Build outside the git checkout so iCloud/sync extended attributes never break codesign.
TMP_ROOT="${TMPDIR:-/tmp}"
TMP_ROOT="${TMP_ROOT%/}"
BUILD="$TMP_ROOT/owo-helper-build"
BUILT="$BUILD/$NAME.app"
DMG="$BUILD/$EXE.dmg"
APP="$HOME/Applications/$NAME.app"
DMG_APP="/Applications/$NAME.app"
ACTIONS="$HOME/.config/owo/actions.json"

# Script-global cleanup targets (bash 3.2 EXIT traps cannot read function-local variables under set -u).
CLEANUP_TEST_DIR=""
CLEANUP_DMG_STAGE=""
CLEANUP_DMG_RW=""
CLEANUP_DMG_VOL=""

say() { printf 'owo-helper: %s\n' "$*"; }

require_apple_silicon() {
    local arch
    arch="$(uname -m)"
    if [ "$arch" != "arm64" ]; then
        say "OwO Helper targets Apple Silicon (arm64) Macs only; found $arch"
        exit 1
    fi
}

need_tools() {
    if ! xcode-select -p >/dev/null 2>&1; then
        say "Apple Command Line Tools are required first; requesting installation now"
        say "Click Install, wait for completion, then run this script again"
        xcode-select --install >/dev/null 2>&1 || true
        exit 1
    fi
}

ensure_build_dir() {
    if [ -L "$BUILD" ]; then
        say "refusing symlink build directory: $BUILD"
        exit 1
    fi
    mkdir -p -- "$BUILD"
    chmod -- 700 "$BUILD"
}

build() {
    require_apple_silicon
    need_tools
    ensure_build_dir
    say "building $NAME for Apple Silicon (arm64-apple-macos15.0)"
    rm -rf -- "$BUILT" "$BUILD/AppIcon.iconset"
    mkdir -p -- "$BUILT/Contents/MacOS" "$BUILT/Contents/Resources"
    cp -- Info.plist "$BUILT/Contents/Info.plist"
    cp -- actions.json "$BUILT/Contents/Resources/actions.json"
    cp -R -- examples "$BUILT/Contents/Resources/"

    swift src/icon.swift "$BUILD" >/dev/null
    iconutil -c icns "$BUILD/AppIcon.iconset" -o "$BUILT/Contents/Resources/AppIcon.icns"

    swiftc -O -whole-module-optimization -swift-version 5 -target arm64-apple-macos15.0 \
        src/core.swift src/stage_docker.swift src/setup.swift src/menubar.swift src/main.swift \
        -o "$BUILT/Contents/MacOS/$EXE"

    xattr -cr -- "$BUILT"
    codesign --force --sign - -- "$BUILT"
}

cleanup_dmg() {
    if [ -n "$CLEANUP_DMG_VOL" ] && [ -e "$CLEANUP_DMG_VOL" ]; then
        hdiutil detach -quiet "$CLEANUP_DMG_VOL" >/dev/null 2>&1 || hdiutil detach -quiet -force "$CLEANUP_DMG_VOL" >/dev/null 2>&1 || true
    fi
    if [ -n "$CLEANUP_DMG_STAGE" ]; then
        rm -rf -- "$CLEANUP_DMG_STAGE"
    fi
    if [ -n "$CLEANUP_DMG_RW" ]; then
        rm -f -- "$CLEANUP_DMG_RW"
    fi
    CLEANUP_DMG_VOL=""
    CLEANUP_DMG_STAGE=""
    CLEANUP_DMG_RW=""
}

cleanup_tests() {
    if [ -n "$CLEANUP_TEST_DIR" ]; then
        rm -rf -- "$CLEANUP_TEST_DIR"
        CLEANUP_TEST_DIR=""
    fi
}

dmg() {
    build
    local volume="/Volumes/$NAME"
    if [ -e "$volume" ]; then
        say "eject the $NAME disk first (Finder cannot tell two mounted copies apart)"
        exit 1
    fi

    CLEANUP_DMG_VOL="$volume"
    CLEANUP_DMG_STAGE="$(mktemp -d "$BUILD/dmg-stage.XXXXXX")"
    CLEANUP_DMG_RW="$BUILD/rw-$$.dmg"
    trap cleanup_dmg EXIT INT TERM

    rm -f -- "$DMG"
    mkdir -p -- "$CLEANUP_DMG_STAGE/.background"
    ditto -- "$BUILT" "$CLEANUP_DMG_STAGE/$NAME.app"
    ln -s /Applications "$CLEANUP_DMG_STAGE/Applications"
    tiffutil -cathidpicheck "$BUILD/background.png" "$BUILD/background@2x.png" \
        -out "$CLEANUP_DMG_STAGE/.background/background.tiff" >/dev/null 2>&1

    hdiutil create -quiet -volname "$NAME" -srcfolder "$CLEANUP_DMG_STAGE" -fs HFS+ -format UDRW "$CLEANUP_DMG_RW"
    hdiutil attach -quiet -readwrite -noverify -noautoopen "$CLEANUP_DMG_RW"

    osascript - "$NAME" >/dev/null <<'EOF'
on run {volName}
    tell application "Finder"
        tell disk volName
            open
            set current view of container window to icon view
            set toolbar visible of container window to false
            set statusbar visible of container window to false
            set bounds of container window to {200, 120, 840, 548}
            set opts to icon view options of container window
            set arrangement of opts to not arranged
            set icon size of opts to 128
            set text size of opts to 13
            set background picture of opts to file ".background:background.tiff"
            set position of item (volName & ".app") of container window to {160, 185}
            set position of item "Applications" of container window to {480, 185}
            update without registering applications
            delay 1
            close
        end tell
    end tell
end run
EOF

    local tries
    for tries in 1 2 3 4 5; do
        [ -e "$volume/.DS_Store" ] && break
        sleep 1
    done

    cp -- "$BUILT/Contents/Resources/AppIcon.icns" "$volume/.VolumeIcon.icns"
    if [ -x /usr/bin/SetFile ]; then
        SetFile -a C "$volume"
    else
        xattr -wx com.apple.FinderInfo 0000000000000000040000000000000000000000000000000000000000000000 "$volume"
    fi
    sync
    hdiutil detach -quiet "$volume" || { sleep 2; hdiutil detach -quiet -force "$volume"; }
    hdiutil convert -quiet "$CLEANUP_DMG_RW" -format UDZO -imagekey zlib-level=9 -o "$DMG"
    cleanup_dmg
    trap - EXIT INT TERM
}

stop() {
    local app
    for app in "$APP" "$DMG_APP"; do
        if [ -x "$app/Contents/MacOS/$EXE" ]; then
            "$app/Contents/MacOS/$EXE" --uninstall >/dev/null 2>&1 || true
        fi
    done
    pkill -x "$EXE" >/dev/null 2>&1 || true
}

# Retire both legacy UwU Helper.app and 3-key Claude.app installs so old hotkeys never collide.
migrate() {
    local old_agent="$HOME/Library/LaunchAgents/$LEGACY_ID.plist"
    local legacy_apps=(
        "$HOME/Applications/UwU Helper.app"
        "/Applications/UwU Helper.app"
        "$HOME/Applications/3-key Claude.app"
        "/Applications/3-key Claude.app"
    )
    local found=0
    local legacy_app

    if [ -e "$old_agent" ]; then
        found=1
        launchctl bootout "gui/$(id -u)" "$old_agent" >/dev/null 2>&1 || true
        rm -f -- "$old_agent"
    fi

    for legacy_app in "${legacy_apps[@]}"; do
        if [ -e "$legacy_app" ]; then
            found=1
            if [ -x "$legacy_app/Contents/MacOS/3KeyClaude" ]; then
                "$legacy_app/Contents/MacOS/3KeyClaude" --uninstall >/dev/null 2>&1 || true
            fi
        fi
    done

    if [ "$found" -eq 1 ]; then
        say "retiring legacy UwU Helper / 3-key Claude installs ($LEGACY_ID)"
    fi

    pkill -x 3KeyClaude >/dev/null 2>&1 || true

    for legacy_app in "${legacy_apps[@]}"; do
        if [ -e "$legacy_app" ]; then
            rm -rf -- "$legacy_app" || say "couldn't remove legacy $legacy_app; drag it to the Trash manually"
        fi
    done

    tccutil reset Accessibility "$LEGACY_ID" >/dev/null 2>&1 || true
    tccutil reset AppleEvents "$LEGACY_ID" >/dev/null 2>&1 || true
}

reset_grants() {
    tccutil reset Accessibility "$ID" >/dev/null 2>&1 && tccutil reset AppleEvents "$ID" >/dev/null 2>&1
}

run_tests() {
    require_apple_silicon
    need_tools
    ensure_build_dir
    CLEANUP_TEST_DIR="$(mktemp -d "$BUILD/tests.XXXXXX")"
    trap cleanup_tests EXIT INT TERM
    swiftc -swift-version 5 -target arm64-apple-macos15.0 \
        src/core.swift tests/tests.swift -o "$CLEANUP_TEST_DIR/tests"
    "$CLEANUP_TEST_DIR/tests" actions.json
    cleanup_tests
    trap - EXIT INT TERM
}

case "${1:-install}" in
install)
    build
    stop
    migrate
    say "installing to $APP"
    mkdir -p -- "$HOME/Applications"
    rm -rf -- "$APP"
    ditto -- "$BUILT" "$APP"
    reset_grants || say "couldn't reset old permission grants (fine on a first install); if $NAME is already listed under Accessibility, remove it with - first"
    [ -e "$ACTIONS" ] || say "first launch populates ~/.config/owo/ (migrating ~/.config/uwu/ automatically if present)"
    open -- "$APP"
    say "$NAME is running and starts at login"
    if [ -e "$DMG_APP" ]; then
        say "heads up: another copy exists at $DMG_APP; remove one of the two copies"
    fi
    if [ "$(defaults read "$ID" setupDone 2>/dev/null || true)" = "1" ]; then
        say "final step: re-enable $NAME in Accessibility settings (required after ad-hoc rebuilds)"
        open "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility"
    else
        say "the Setup window will walk you through the remaining steps"
    fi
    ;;
uninstall)
    stop
    migrate
    rm -rf -- "$APP"
    if [ -e "$DMG_APP" ]; then
        rm -rf -- "$DMG_APP" || say "couldn't remove $DMG_APP; drag it to the Trash manually"
    fi
    reset_grants || true
    defaults delete "$ID" >/dev/null 2>&1 || true
    say "$NAME removed; your macros remain in ~/.config/owo/"
    ;;
build)
    build
    say "built into $BUILT; nothing was installed"
    ;;
dmg)
    dmg
    say "built $DMG; nothing was installed"
    ;;
release)
    TAG="${2:-}"
    if [ -z "$TAG" ]; then
        say "usage: ./install.sh release <tag>"
        exit 1
    fi
    case "$TAG" in
        -*|*[!A-Za-z0-9._-]*)
            say "invalid release tag: $TAG"
            exit 1
            ;;
    esac
    if ! command -v gh >/dev/null 2>&1; then
        say "release requires the GitHub CLI (gh)"
        exit 1
    fi
    dmg
    gh release create "$TAG" "$DMG" --target "$(git rev-parse HEAD)" --title "$NAME $TAG" --notes "talk. hop. confirm.

Download OwOHelper.dmg, drag OwO Helper into Applications, and open it from Applications.
Apple Silicon (arm64) Macs running macOS 15 or newer. Zero telemetry, zero network calls."
    ;;
test)
    run_tests
    ;;
*)
    say "usage: ./install.sh [uninstall | build | dmg | test | release <tag>]"
    exit 1
    ;;
esac
