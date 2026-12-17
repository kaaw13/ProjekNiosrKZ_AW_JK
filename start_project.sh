#!/usr/bin/env bash
# Linux with X11 or XWayland. In gesture mode only drivers sees /dev/video0.
set -euo pipefail
cd "$(dirname "$0")"

gestures=false
check=false
for arg in "$@"; do
    case "$arg" in
        --gestures) gestures=true ;;
        --check) check=true ;;
        *) echo "Użycie: bash start_project.sh [--gestures] [--check]" >&2; exit 2 ;;
    esac
done

export NIODSR_UID="$(id -u)" NIODSR_GID="$(id -g)"
export NIODSR_XAUTH
NIODSR_XAUTH=$(mktemp /tmp/niodsr-xauth.XXXXXXXX)
trap 'rm -f -- "$NIODSR_XAUTH"' EXIT

compose=(docker compose -f compose.yaml)
if $gestures; then
    compose+=(-f docker/compose.gestures.yaml)
    if $check; then
        # Placeholder for config validation only. Never passed to compose up.
        export CAMERA_DEVICE=/dev/video0 CAMERA_GID=44
    else
        camera=${NIODSR_CAMERA:-}
        if [[ -z "$camera" ]]; then
            for device in /dev/v4l/by-id/*-video-index0 /dev/v4l/by-path/*-video-index0 /dev/video*; do
                if [[ -c "$device" ]]; then
                    camera=$device
                    break
                fi
            done
        fi
        if [[ ! -c "$camera" ]]; then
            echo "Nie znaleziono kamery. Podłącz kamerę USB lub ustaw NIODSR_CAMERA=/dev/videoN." >&2
            echo "Tryb myszy: bash start_project.sh" >&2
            exit 1
        fi
        CAMERA_DEVICE=$(readlink -e "$camera")
        [[ "$CAMERA_DEVICE" =~ ^/dev/video[0-9]+$ ]] || { echo "Nieprawidłowa kamera: $camera" >&2; exit 1; }
        CAMERA_GID=$(stat -c %g "$CAMERA_DEVICE")
        export CAMERA_DEVICE CAMERA_GID
        echo "Kamera: $camera -> $CAMERA_DEVICE"
    fi
fi

if $check; then
    DISPLAY=${DISPLAY:-:0} "${compose[@]}" config --quiet
    echo "Konfiguracja Docker Compose jest poprawna (gesty: $gestures)."
    exit 0
fi

: "${DISPLAY:?Uruchom skrypt w sesji graficznej Ubuntu.}"
command -v xauth >/dev/null || { echo "Brakuje programu xauth." >&2; exit 1; }
xauth nlist "$DISPLAY" | sed 's/^..../ffff/' | xauth -f "$NIODSR_XAUTH" nmerge -
if [[ ! -s "$NIODSR_XAUTH" ]]; then
    echo "Brak autoryzacji X11 dla ekranu $DISPLAY." >&2
    exit 1
fi

"${compose[@]}" build drivers
"${compose[@]}" down --remove-orphans >/dev/null 2>&1 || true
"${compose[@]}" up --no-build --abort-on-container-exit --force-recreate
