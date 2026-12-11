#!/bin/bash
# Builds veux-arcturus-cp for iOS 16 arm64: HakiOS's Arcturus engine (MIT, github.com/oosexgang/hakios-xnu-kernel,
# graphics/arcturus at the commit below, fetched into out/, never committed) and our probe-cp.cpp, which runs only its
# command-processor stages: no shaders, so nothing of Arcturus's A635-only tables (a6xx.hpp) reaches our Adreno 619.
# SDK=path to iPhoneOS16.x.sdk (github.com/theos/sdks), never committed.
set -euo pipefail
cd "$(dirname "$0")"
SDK=${SDK:-$HOME/ios-veux/sdk/iPhoneOS16.5.sdk}
COMMIT=f6255b626910bede2f147b91f763af359119fd9f
SRC=out/hakios
if [[ ! -d $SRC/graphics/arcturus ]]; then
	rm -rf "$SRC"
	git clone -q --filter=blob:none --no-checkout https://github.com/oosexgang/hakios-xnu-kernel.git "$SRC"
	git -C "$SRC" sparse-checkout set graphics/arcturus
	git -C "$SRC" checkout -q "$COMMIT"
fi
[[ $(git -C "$SRC" rev-parse HEAD) == "$COMMIT" ]] || { echo "out/hakios is not at $COMMIT" >&2; exit 1; }
A=$SRC/graphics/arcturus
CXX=(clang++ -target arm64-apple-ios16.0 -isysroot "$SDK" -std=c++17 -O2 -Wall -Wextra -I"$A/include")
mkdir -p out/obj
for f in pm4 gpu command compute texture render link compiler metallib c_api fake_gpu iokit_transport; do
	"${CXX[@]}" -c "$A/src/$f.cpp" -o "out/obj/$f.o"
done
"${CXX[@]}" -fuse-ld=lld -Wl,-adhoc_codesign -o out/veux-arcturus-cp probe-cp.cpp out/obj/*.o \
	-framework IOKit -framework CoreFoundation -framework IOSurface
echo out/veux-arcturus-cp
