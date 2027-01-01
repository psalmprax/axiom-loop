#!/usr/bin/env bash
# Run as the regular guest user in an already installed Ubuntu 24.04 VM.
# Desktop package installation is explicit; no image/VM is created by this command.
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
repo=$(cd "$here/../../.." && pwd)
companion_root=${1:-"$(dirname "$repo")"}
shift || true
if [[ ${1:-} == --install-desktop ]]; then
  sudo apt-get update
  sudo apt-get install -y kde-plasma-desktop open-vm-tools-desktop python3-venv gcc xdg-utils
elif [[ $# != 0 ]]; then
  echo 'usage: setup-ubuntu-guest.sh [companion-root] [--install-desktop]' >&2; exit 2
fi
# Require previously verified source snapshots; never silently update branches.
for pair in 'axiom-gtc 48bdba63f2eef0767a376922ddfc889f42065448' 'science 5816c65833db903f9b93568b71e165eb7bf28f36'; do
  read -r name sha <<< "$pair"
  test "$(git -C "$companion_root/$name" rev-parse HEAD)" = "$sha" || { echo "Companion pin mismatch: $name" >&2; exit 1; }
  test -z "$(git -C "$companion_root/$name" status --porcelain --untracked-files=no)" || { echo "Modified companion: $name" >&2; exit 1; }
done
install_root="${XDG_DATA_HOME:-$HOME/.local/share}/nexus-qos"
mkdir -p "$install_root" "$HOME/.local/share/applications"
python3 -m venv "$install_root/venv"
"$install_root/venv/bin/python" -m pip install numpy==2.3.5
gcc -O3 -std=c99 -Wall -Wextra -Werror -fPIC -shared "$repo/axiom_loop/vqc/native.c" -o "$install_root/vqc_native.so"
# Generate shell-safe launcher paths; no credentials, no remote access.
printf '#!/usr/bin/env bash\nset -euo pipefail\nexport PYTHONPATH=%q\nexport VQC_NATIVE=%q\nexport OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1\nexec %q -m axiom_loop.vqc.dashboard --port 8750\n' "$repo:$companion_root/axiom-gtc/src:$companion_root/science" "$install_root/vqc_native.so" "$install_root/venv/bin/python" > "$install_root/start-dashboard"
chmod 700 "$install_root/start-dashboard"
# Desktop entry opens a terminal server; user opens loopback URL in their browser.
# Desktop Exec paths use double quotes with Desktop Entry escaping, not shell quoting.
python3 - "$install_root/start-dashboard" "$HOME/.local/share/applications/nexus-qos.desktop" <<'PY'
import sys,pathlib
p=sys.argv[1]
if any(c in p for c in ('\n','\r','"','\\','%','`','$')):raise SystemExit("unsupported launcher path")
pathlib.Path(sys.argv[2]).write_text(f"[Desktop Entry]\nType=Application\nName=NEXUS-QOS Control Center\nComment=Start the local quantum runtime at http://127.0.0.1:8750\nExec=\"{p}\"\nTerminal=true\nCategories=Science;Education;\n")
PY
echo "Start $install_root/start-dashboard, then open http://127.0.0.1:8750 in your guest browser."
