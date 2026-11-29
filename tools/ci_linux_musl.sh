#!/bin/sh
# Run inside the disposable Alpine container, with the checkout at /src.
set -eu
apk add --no-cache build-base clang llvm python3 cmake ninja git pkgconf mingw-w64-gcc cairo-dev cairo-static freetype-dev freetype-static fontconfig-dev fontconfig-static pixman-dev pixman-static libpng-dev libpng-static zlib-dev zlib-static bzip2-dev bzip2-static brotli-dev brotli-static expat-dev expat-static libx11-dev libx11-static libxext-dev libxext-static libxcb-dev libxcb-static libxau-dev libxdmcp-dev libxrender-dev libxrandr-dev libxcursor-dev libxi-dev libxi-static libxfixes-dev libxscrnsaver-dev wayland-dev wayland-static wayland-protocols libxkbcommon-dev libxkbcommon-static zstd 7zip xz
# Alpine does not ship these three static archives; build the same upstream versions.
for spec in libXau:1.0.12 libXrandr:1.5.4 libXScrnSaver:1.2.4; do
  name=${spec%:*}; version=${spec#*:}
  wget -q "https://www.x.org/releases/individual/lib/$name-$version.tar.xz" -O "/tmp/$name.tar.xz"
  tar -C /opt -xf "/tmp/$name.tar.xz"
  (cd "/opt/$name-$version"; ./configure --prefix=/opt/static --enable-static --disable-shared --disable-specs --disable-docs; make -j4; make install)
done
# Only the compositor window-surface paths are needed by this Cairo GUI.
git clone --depth 1 --branch release-3.4.20 https://github.com/libsdl-org/SDL.git /opt/SDL
test "$(git -C /opt/SDL rev-parse HEAD)" = f00dc919ca35b9756316e86c4777392de442f9b2
cmake -S /opt/SDL -B /opt/SDL-build -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/opt/static -DSDL_SHARED=OFF -DSDL_STATIC=ON -DSDL_TEST_LIBRARY=OFF -DSDL_X11_SHARED=OFF -DSDL_WAYLAND_SHARED=OFF -DSDL_WAYLAND_LIBDECOR=OFF -DSDL_X11_XTEST=OFF -DSDL_OPENGL=OFF -DSDL_OPENGLES=OFF -DSDL_VULKAN=OFF -DSDL_GPU=OFF -DSDL_RENDER_GPU=OFF -DSDL_AUDIO=OFF -DSDL_HIDAPI=OFF -DSDL_KMSDRM=OFF
cmake --build /opt/SDL-build --parallel 4
cmake --install /opt/SDL-build
export PKG_CONFIG_PATH=/opt/static/lib/pkgconfig
export Z7_BUILTIN_CODECS=1 Z7_STATIC_RUNTIME=1 Z7_SINGLE_BINARY=1 Z7_NATIVE_CXX=g++
cmake -S . -B build/ci -G Ninja -DZ7_GUI_JOBS=4
cmake --build build/ci --parallel 4
ctest --test-dir build/ci --output-on-failure
mkdir -p dist
cp build/ci/7zFM dist/7zFM-linux-x86_64
chmod 755 dist/7zFM-linux-x86_64
python3 tools/test_standalone.py --binary dist/7zFM-linux-x86_64
(cd dist && sha256sum 7zFM-linux-x86_64 > 7zFM-linux-x86_64.sha256)
