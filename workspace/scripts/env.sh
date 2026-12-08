# Source in Git Bash:  source "<Skilled Assistant>/scripts/env.sh"
SA="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export SKILLED_ASSISTANT="$SA"
export PATH="$SA/tools/bin:$SA/.venv/Scripts:$SA/engines/node_modules/.bin:$SA/.venv/Lib/site-packages/torch/lib:$PATH"
export UV_PYTHON_INSTALL_DIR="$SA/python" UV_PYTHON_BIN_DIR="$SA/python/bin" UV_CACHE_DIR="$SA/.cache/uv"
export UV_PYTHON_PREFERENCE=only-managed UV_LINK_MODE=copy VIRTUAL_ENV="$SA/.venv"
export HF_HOME="$SA/models/huggingface" TORCH_HOME="$SA/models/torch" U2NET_HOME="$SA/models/u2net"
export HF_HUB_DISABLE_SYMLINKS_WARNING=1 PYTHONUTF8=1
export npm_config_cache="$SA/.cache/npm" PUPPETEER_CACHE_DIR="$SA/.cache/puppeteer" REMOTION_FONTS_DIR="$SA/assets/fonts"
if [ -f "$SA/.env" ]; then while IFS='=' read -r k v; do [[ "$k" =~ ^[A-Za-z_][A-Za-z0-9_]*$ ]] && [ -z "${!k}" ] && export "$k=${v%\"}"; done < "$SA/.env"; fi
sa() { "$SA/.venv/Scripts/python.exe" "$SA/scripts/$1.py" "${@:2}"; }
echo "Skilled Assistant toolchain active ($SA). Try: sa doctor"
