#!/usr/bin/env bash
# Start the simulated FOSSBot and the mouse interface on Linux/X11 or XWayland.
set -euo pipefail
cd "$(dirname "$0")"

export NIODSR_UID="$(id -u)" NIODSR_GID="$(id -g)"
export NIODSR_XAUTH
NIODSR_XAUTH=$(mktemp /tmp/niodsr-xauth.XXXXXXXX)
trap 'rm -f -- "$NIODSR_XAUTH"' EXIT

if [[ ${1:-} == --check ]]; then
    # Validate Compose without a running Docker daemon or an X server.
    DISPLAY=${DISPLAY:-:0} docker compose config --quiet
    echo "Konfiguracja Docker Compose jest poprawna."
    exit 0
fi

: "${DISPLAY:?Uruchom skrypt w sesji graficznej Ubuntu.}"
command -v xauth >/dev/null || { echo "Brakuje programu xauth." >&2; exit 1; }
xauth nlist "$DISPLAY" | sed 's/^..../ffff/' | xauth -f "$NIODSR_XAUTH" nmerge -
if [[ ! -s "$NIODSR_XAUTH" ]]; then
    echo "Brak autoryzacji X11 dla ekranu $DISPLAY." >&2
    exit 1
fi

# Build once for both services. Stop the simulator if the interface exits.
docker compose build drivers
docker compose up --no-build --abort-on-container-exit --force-recreate
