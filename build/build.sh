#!/usr/bin/env bash
# Builds the game into dist/, which isn't committed: the engine (ioquake3, to WebAssembly)
# as the browser runs it and as the server does, the game's code (OpenArena's) and what
# a few of its maps need of OpenArena's data, each from a pinned source, and a map of its own.
# `just build` runs it; README.md says what's what, and under which licence.
#
# It needs git, curl, unzip, cmake, make, a C and a C++ compiler, pkg-config, python3 and
# dpkg-deb, the headers README.md names, which are for the map, and about 3 GB in the folder
# given, or else work/, for what it downloads and builds, which later runs reuse.
set -euo pipefail

here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
root=$(dirname -- "$here")
mkdir -p "${1:-$root/work}"
work=$(cd -- "${1:-$root/work}" && pwd)
dist=$root/dist

EMSDK_VERSION=7.0.5
EMSDK_COMMIT=5ae2b4675db7bf3f066f9b2c74f6e45837e2c0dd
# ioquake3 has no releases to pin, so a commit of its main branch.
ENGINE_COMMIT=2d3151f65e23f5959020ba030d68db546b6729f5
# OpenArena's game code, oaxB53.2.
CODE_COMMIT=10d333820b44dda9c2201641603e52ea936b7e20
# What compiles a map: q3map2, which comes with NetRadiant, an editor for them, and bspc,
# which works out for the bots where they can go.
RADIANT_COMMIT=c00084bc741a16438e9257dc5a64da989085532f
BSPC_COMMIT=6c11357e6d79a89e88cda2fe0e67c99a8923e116

# OpenArena's data, as Ubuntu 24.04 packages it: Debian went through it for what isn't
# free, and the archive keeps it with checksums.
UBUNTU=http://archive.ubuntu.com/ubuntu/pool/universe/o
DATA=(
  "openarena-data/openarena-data_0.8.5split-15_all.deb 5c8230483285ff239e028e22f240b9ffecc1f5a44d94ab3696e6f549aae38b7d"
  "openarena-maps/openarena-081-maps_0.8.5split-14_all.deb 31b1ab053c3734c85b1909ca75323c826b1fff78c9b2925f8c7b4820c96d1237"
  "openarena-players/openarena-081-players_0.8.5split-14_all.deb ba89c56f7a2a84122c99163921edc9ddc6efbdec201d945be98b6dab2f957ca2"
  "openarena-misc/openarena-081-misc_0.8.5split-14_all.deb ea6c8f0ebd14f313c8b918552a497d3bae6b0281d198696e42cfbee927480095"
  "openarena-textures/openarena-081-textures_0.8.5split-14_all.deb 1676ef21bd0aef2d55453725b3c73f31a67a135f37547ec292c061038e2c7dd8"
  "openarena-085-data/openarena-085-data_0.8.5split-15_all.deb 67f8bec10b37283c5f6ab0f2104f61860f34cb11f782c8ef3983cc8473a51354"
  "openarena-088-data/openarena-088-data_0.8.8-13_all.deb 407392aff1d4ca517bf849da50d228ba985544dafaf25f43bc0b28ce06c2d767"
)

# A repository at one commit, as it is there: whatever an earlier run changed is undone.
checkout() {
  local folder=$1 url=$2 commit=$3
  if [[ ! -d "$folder/.git" ]]; then git init --quiet "$folder"; fi
  if ! git -C "$folder" cat-file -e "$commit^{commit}" 2>/dev/null; then
    git -C "$folder" fetch --quiet --depth 1 "$url" "$commit"
  fi
  git -C "$folder" -c advice.detachedHead=false checkout --quiet --force "$commit"
}

echo "Emscripten $EMSDK_VERSION"
checkout "$work/emsdk" https://github.com/emscripten-core/emsdk "$EMSDK_COMMIT"
if [[ "$(cat "$work/emsdk.version" 2>/dev/null)" != "$EMSDK_VERSION" ]]; then
  "$work/emsdk/emsdk" install "$EMSDK_VERSION"
  "$work/emsdk/emsdk" activate "$EMSDK_VERSION"
  echo "$EMSDK_VERSION" > "$work/emsdk.version"
fi
# shellcheck disable=SC1091
EMSDK_QUIET=1 source "$work/emsdk/emsdk_env.sh"

echo "The engine"
checkout "$work/engine" https://github.com/ioquake/ioq3 "$ENGINE_COMMIT"
git -C "$work/engine" apply "$here/engine.patch"
emcmake cmake -S "$work/engine" -B "$work/engine-build" -DCMAKE_BUILD_TYPE=Release \
  -DBUILD_SERVER=ON -DBUILD_GAME_QVMS=OFF -DUSE_VOIP=OFF -DUSE_MUMBLE=OFF > "$work/engine.log"
cmake --build "$work/engine-build" --parallel "$(nproc)" >> "$work/engine.log" 2>&1 \
  || { tail -n 40 "$work/engine.log" >&2; exit 1; }

echo "The game's code"
checkout "$work/code" https://github.com/OpenArena/gamecode "$CODE_COMMIT"
make -C "$work/code" -j"$(nproc)" BUILD_CLIENT=0 BUILD_SERVER=0 BUILD_GAME_SO=0 BUILD_GAME_QVM=1 \
  BUILD_MISSIONPACK=0 > "$work/code.log" 2>&1 || { tail -n 40 "$work/code.log" >&2; exit 1; }
code=$(dirname "$(find "$work/code/build" -name qagame.qvm | head -n 1)")

echo "OpenArena's data"
mkdir -p "$work/debs" "$work/data"
for line in "${DATA[@]}"; do
  read -r path sum <<< "$line"
  deb=$work/debs/$(basename "$path")
  if ! sha256sum --check --status <<< "$sum  $deb" 2>/dev/null; then
    curl --fail --silent --show-error --location --output "$deb" "$UBUNTU/$path"
    sha256sum --check --quiet <<< "$sum  $deb"
  fi
  dpkg-deb --extract "$deb" "$work/data"
done
data=$work/data/usr/share/games/openarena/baseoa

echo "The Banquet"
banquet=$work/banquet/baseoa
sum=$(cat "$here/build.sh" "$here"/banquet/* | sha256sum)
if [[ "$(cat "$work/banquet/built" 2>/dev/null)" != "$sum" ]]; then
  checkout "$work/radiant" https://github.com/xonotic/netradiant "$RADIANT_COMMIT"
  checkout "$work/bspc" https://github.com/bnoordhuis/bspc "$BSPC_COMMIT"
  rm -rf "$work/banquet"
  mkdir -p "$banquet"
  {
    # Of all there is, only q3map2, which draws nothing: the rest would ask for OpenGL.
    cmake -S "$work/radiant" -B "$work/radiant-build" -DCMAKE_BUILD_TYPE=Release \
      -DBUILD_RADIANT=OFF -DDOWNLOAD_GAMEPACKS=OFF -DOPENGL_INCLUDE_DIR=/usr/include \
      -DOPENGL_gl_LIBRARY=none -DOPENGL_opengl_LIBRARY=none -DOPENGL_glx_LIBRARY=none
    cmake --build "$work/radiant-build" --target q3map2 --parallel "$(nproc)"
    # bspc is from when a variable could be in more than one file, and a long was four bytes:
    # with eight, its sum of the map isn't the engine's, which then has no use for the .aas.
    sed -i 's/^typedef unsigned long int UINT4;/typedef unsigned int UINT4;/' "$work/bspc/deps/qcommon/md4.c"
    make -C "$work/bspc" -j"$(nproc)" CC="gcc -fcommon"

    python3 -B "$here/banquet/banquet.py" "$banquet"
    q3map2=("$work/radiant-build/q3map2" -game oa -fs_nohomepath -fs_nomagicpath -fs_game baseoa
      -fs_basepath "$work/banquet" -fs_basepath "$(dirname "$data")")
    "${q3map2[@]}" -leaktest -meta "$banquet/maps/banquet.map"
    "${q3map2[@]}" -vis "$banquet/maps/banquet.bsp"
    "${q3map2[@]}" -light -fast -samples 2 -bounce 2 -patchshadows "$banquet/maps/banquet.bsp"
    (cd "$banquet/maps" && "$work/bspc/bspc" -optimize -forcesidesvisible -bsp2aas banquet.bsp)
  } > "$work/banquet.log" 2>&1 || { tail -n 40 "$work/banquet.log" >&2; exit 1; }
  echo "$sum" > "$work/banquet/built"
fi

rm -rf "$dist"
mkdir -p "$dist/server"
python3 -I "$here/pack.py" "$data" "$code" "$banquet" "$dist"
cp "$work/engine-build/Release/ioquake3.js" "$work/engine-build/Release/ioquake3.wasm" "$dist/"
cp "$work/engine-build/Release/ioq3ded.js" "$work/engine-build/Release/ioq3ded.wasm" "$dist/server/"
# What the GPL asks of whoever passes the game on: its text, who made it, and the source of
# what's built here, beside it. The data's own sources are named in README.md.
cp "$work/engine/COPYING.txt" "$dist/COPYING.txt"
unzip -p "$data/pak0.pk3" CREDITS > "$dist/CREDITS.txt"
source=$work/source
rm -rf "$source"
mkdir -p "$source/arena"
git -C "$work/engine" archive --prefix=engine/ "$ENGINE_COMMIT" | tar --extract --directory="$source"
git -C "$work/code" archive --prefix=code/ "$CODE_COMMIT" | tar --extract --directory="$source"
cp --recursive "$root/README.md" "$here"/* "$source/arena/"
tar --create --sort=name --owner=0 --group=0 --numeric-owner --mtime=@0 \
  --directory="$source" arena engine code | gzip -n -9 > "$dist/source.tar.gz"
find "$dist" -type f -exec chmod a+r,a-x {} +
ls -l "$dist" "$dist/maps" "$dist/server" "$dist/server/maps"
