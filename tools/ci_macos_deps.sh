#!/bin/bash
# Build runtime dependencies with the same minimum OS as the application.
set -euo pipefail
: "${MACOSX_DEPLOYMENT_TARGET:?Set the deployment target}"
prefix="$PWD/build/macos-deps"
sources="$PWD/build/macos-sources"
mkdir -p "$prefix" "$sources"
export CC=/usr/bin/clang CXX=/usr/bin/clang++ OBJC=/usr/bin/clang
export CFLAGS="-O2 -mmacosx-version-min=$MACOSX_DEPLOYMENT_TARGET -Werror=unguarded-availability-new"
export CXXFLAGS="$CFLAGS" OBJCFLAGS="$CFLAGS" LDFLAGS="-mmacosx-version-min=$MACOSX_DEPLOYMENT_TARGET"
export PKG_CONFIG_LIBDIR="$prefix/lib/pkgconfig:$prefix/share/pkgconfig"
export PKG_CONFIG_PATH="$PKG_CONFIG_LIBDIR"
fetch() {
  local name="$1" url="$2" checksum="$3"
  curl --fail --location --retry 3 "$url" -o "$sources/$name.tar"
  printf '%s  %s\n' "$checksum" "$sources/$name.tar" | shasum -a 256 -c -
  mkdir -p "$sources/$name"
  tar -xf "$sources/$name.tar" --strip-components=1 -C "$sources/$name"
}
# Hashes pin upstream source archives; no Homebrew runtime library is bundled.
# The SDK's system zlib is available on both deployment targets.
mkdir -p "$prefix/lib/pkgconfig"
sdk="$(xcrun --show-sdk-path)"
zversion="$(sed -n 's/^#define ZLIB_VERSION *"\(.*\)"/\1/p' "$sdk/usr/include/zlib.h")"
test -n "$zversion"
cat > "$prefix/lib/pkgconfig/zlib.pc" <<PC
Name: zlib
Description: Apple SDK system zlib
Version: $zversion
Libs: -lz
Cflags:
PC
fetch png https://codeload.github.com/pnggroup/libpng/tar.gz/refs/tags/v1.6.47 631a4c58ea6c10c81f160c4b21fa8495b715d251698ebc2552077e8450f30454
cmake -S "$sources/png" -B "$sources/png-build" -G Ninja -DCMAKE_INSTALL_PREFIX="$prefix" -DCMAKE_OSX_DEPLOYMENT_TARGET="$MACOSX_DEPLOYMENT_TARGET" -DPNG_TESTS=OFF -DPNG_TOOLS=OFF -DPNG_STATIC=OFF -DPNG_FRAMEWORK=OFF
cmake --build "$sources/png-build" --parallel 3
cmake --install "$sources/png-build"
fetch freetype https://download.savannah.gnu.org/releases/freetype/freetype-2.13.3.tar.xz 0550350666d427c74daeb85d5ac7bb353acba5f76956395995311a9c6f063289
cmake -S "$sources/freetype" -B "$sources/freetype-build" -G Ninja -DCMAKE_INSTALL_PREFIX="$prefix" -DCMAKE_OSX_DEPLOYMENT_TARGET="$MACOSX_DEPLOYMENT_TARGET" -DBUILD_SHARED_LIBS=ON -DFT_DISABLE_HARFBUZZ=ON -DFT_DISABLE_BROTLI=ON -DFT_DISABLE_BZIP2=ON -DCMAKE_PREFIX_PATH="$prefix"
cmake --build "$sources/freetype-build" --parallel 3
cmake --install "$sources/freetype-build"
fetch pixman https://cairographics.org/releases/pixman-0.44.2.tar.gz 6349061ce1a338ab6952b92194d1b0377472244208d47ff25bef86fc71973466
meson setup "$sources/pixman-build" "$sources/pixman" --prefix="$prefix" --libdir=lib --buildtype=release -Dtests=disabled -Ddemos=disabled -Dlibpng=disabled -Dgtk=disabled
meson compile -C "$sources/pixman-build" -j3
meson install -C "$sources/pixman-build"
fetch expat https://codeload.github.com/libexpat/libexpat/tar.gz/refs/tags/R_2_7_1 85372797ff0673a8fc4a6be16466bb5a0ca28c0dcf3c6f7ac1686b4a3ba2aabb
cmake -S "$sources/expat/expat" -B "$sources/expat-build" -G Ninja -DCMAKE_INSTALL_PREFIX="$prefix" -DCMAKE_OSX_DEPLOYMENT_TARGET="$MACOSX_DEPLOYMENT_TARGET" -DEXPAT_BUILD_DOCS=OFF -DEXPAT_BUILD_TESTS=OFF -DEXPAT_BUILD_EXAMPLES=OFF -DEXPAT_BUILD_TOOLS=OFF
cmake --build "$sources/expat-build" --parallel 3
cmake --install "$sources/expat-build"
fetch fontconfig https://www.freedesktop.org/software/fontconfig/release/fontconfig-2.16.0.tar.xz 6a33dc555cc9ba8b10caf7695878ef134eeb36d0af366041f639b1da9b6ed220
# Fontconfig 2.16 otherwise probes /usr/local/lib even when nls is disabled.
# Respect the selected feature; never link the host's newer Homebrew libintl.
python3 - "$sources/fontconfig/meson.build" <<'PYFONT'
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
old="libintl_dep = dependency('intl', required: false, fallback: ['libintl', 'libintl_dep'])"
assert s.count(old)==1, 'Pinned Fontconfig dependency contract changed'
s=s.replace(old,"# 7zFM: honor the NLS feature when resolving the optional dependency.\n"+old.replace('required: false','required: opt_nls'))
p.write_text(s)
PYFONT
meson setup "$sources/fontconfig-build" "$sources/fontconfig" --prefix="$prefix" --libdir=lib --buildtype=release -Dauto_features=disabled -Dxml-backend=expat -Dcache-build=disabled -Dnls=disabled
meson compile -C "$sources/fontconfig-build" -j3
meson install -C "$sources/fontconfig-build"
fetch cairo https://cairographics.org/releases/cairo-1.18.4.tar.xz 445ed8208a6e4823de1226a74ca319d3600e83f6369f99b14265006599c32ccb
meson setup "$sources/cairo-build" "$sources/cairo" --prefix="$prefix" --libdir=lib --buildtype=release -Dauto_features=disabled -Dfreetype=enabled -Dfontconfig=enabled -Dpng=enabled -Dzlib=enabled
meson compile -C "$sources/cairo-build" -j3
meson install -C "$sources/cairo-build"
git clone --depth 1 --branch release-3.4.20 https://github.com/libsdl-org/SDL.git "$sources/SDL"
test "$(git -C "$sources/SDL" rev-parse HEAD)" = f00dc919ca35b9756316e86c4777392de442f9b2
patch -d "$sources/SDL" -p1 < tools/patches/sdl3-sierra-metal.patch
cmake -S "$sources/SDL" -B "$sources/sdl-output" -G Ninja -DCMAKE_INSTALL_PREFIX="$prefix" -DCMAKE_BUILD_TYPE=Release -DCMAKE_OSX_DEPLOYMENT_TARGET="$MACOSX_DEPLOYMENT_TARGET" -DSDL_SHARED=ON -DSDL_STATIC=OFF -DSDL_TEST_LIBRARY=OFF -DSDL_X11=OFF -DSDL_AUDIO=OFF -DSDL_HIDAPI=OFF -DSDL_GPU=OFF -DSDL_RENDER_GPU=OFF
cmake --build "$sources/sdl-output" --parallel 3
cmake --install "$sources/sdl-output"
mkdir -p "$prefix/share/licenses"
for name in png freetype pixman expat fontconfig cairo SDL; do
  mkdir -p "$prefix/share/licenses/$name"
  find "$sources/$name" -maxdepth 2 -type f \( -iname 'copying*' -o -iname 'license*' -o -iname 'ftl.txt' -o -iname 'gplv2.txt' \) -exec cp {} "$prefix/share/licenses/$name/" \;
done
{
  echo "PKG_CONFIG_LIBDIR=$PKG_CONFIG_LIBDIR"
  echo "PKG_CONFIG_PATH=$PKG_CONFIG_PATH"
  echo "Z7_MACOS_DEPS=$prefix"
  echo 'Z7_NATIVE_CXX=/usr/bin/clang++'
} >> "$GITHUB_ENV"
