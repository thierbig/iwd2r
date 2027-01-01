#!/bin/bash
# innoextract for the Mac download: the launcher unpacks GOG's Windows
# installer with it. Built with nothing beyond the system's own libraries.
#
#   tools/innoextract.sh BUILD      into BUILD/innoextract, its work beside it
#
# Every download has its hash here; another file is refused.
set -euo pipefail
[ $# = 1 ] || { echo "usage: tools/innoextract.sh BUILD" >&2; exit 1; }
mkdir -p "$1/innoextract-work/dl"
out="$(cd "$1" && pwd)"
work="$out/innoextract-work"

get() { # url sha256 -> $work/dl/<sha256>
  local f="$work/dl/$2"
  [ -f "$f" ] && return
  echo "  ${1##*/}"
  curl -fsSL --retry 3 -o "$f.part" "$1"
  [ "$(shasum -a 256 <"$f.part" | cut -d' ' -f1)" = "$2" ] || { echo "Another file than expected: $1" >&2; exit 1; }
  mv "$f.part" "$f"
}

xz=7393bd41ebac79c9817547f27b599a55db5574978f5902453f5a9e6665fec789
boost=1baff5ff15cf3a36b09711761b2487bab4ad8a32b752419e60ea0c99ee04320f
inno=6344a69fc1ed847d4ed3e272e0da5998948c6b828cb7af39c6321aba6cf88126
# innoextract's own fixes for newer CMake and Boost versions.
fixes="83d0bf4365b09ddd17dddb400ba5d262ddf16fb8 fe5299d1fdea5c66287aef2f70fee41d86aedc460c5b165da621d699353db07d
264c2fe6b84f90f6290c670e5f676660ec7b2387 f968a9c0521083dd4076ce5eed56127099a9c9888113fc50f476b914396045cc
882796e0e9b134b02deeaae4bbfe92920adb6fe2 d5af3e86eb2b74bff559885440d330678e5dbb028ce165bb836ddb14224af201"
if [ "$(cat "$work/done" 2>/dev/null)" = $inno ] && [ -f "$out/innoextract" ]; then exit; fi
get https://github.com/tukaani-project/xz/releases/download/v5.8.5/xz-5.8.5.tar.gz $xz
get https://github.com/boostorg/boost/releases/download/boost-1.93.0/boost-1.93.0-b2-nodocs.tar.xz $boost
get https://constexpr.org/innoextract/files/innoextract-1.9.tar.gz $inno
rm -rf "${work:?}"/{xz,boost,inno,prefix}
mkdir "$work"/{xz,boost,inno}
tar -xf "$work/dl/$xz" -C "$work/xz" --strip-components 1
tar -xf "$work/dl/$boost" -C "$work/boost" --strip-components 1
tar -xf "$work/dl/$inno" -C "$work/inno" --strip-components 1
echo "$fixes" | while read -r id hash; do
  get "https://github.com/dscharrer/innoextract/commit/$id.patch?full_index=1" "$hash"
  patch -s -p1 -d "$work/inno" <"$work/dl/$hash"
done
export MACOSX_DEPLOYMENT_TARGET=14.0
p="$work/prefix"
{
  cmake -S "$work/xz" -B "$work/xz/b" -G Ninja -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=OFF -DCMAKE_INSTALL_PREFIX="$p" -DXZ_NLS=OFF
  cmake --build "$work/xz/b" --target install
  (cd "$work/boost" && ./bootstrap.sh --with-toolset=clang --prefix="$p" \
    && ./b2 -q -j"$(sysctl -n hw.ncpu)" link=static threading=multi variant=release cxxflags="-std=c++17" -s NO_ZSTD=1 -s NO_LZMA=1 \
      --with-iostreams --with-filesystem --with-date_time --with-program_options install)
  cmake -S "$work/inno" -B "$work/inno/b" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_PREFIX_PATH="$p" -DCMAKE_IGNORE_PREFIX_PATH="/opt/homebrew;/usr/local" \
    -DCMAKE_POLICY_VERSION_MINIMUM=3.5 -DBoost_USE_STATIC_LIBS=ON -DLZMA_USE_STATIC_LIBS=ON -DCMAKE_CXX_STANDARD=17 -DUSE_LDGOLD=OFF -DCMAKE_SKIP_RPATH=ON
  cmake --build "$work/inno/b" --target innoextract
} >"$work/log" 2>&1 || { tail -20 "$work/log"; exit 1; }
# Only the system's own libraries may be left.
if otool -L "$work/inno/b/innoextract" | tail -n +2 | grep -v '^[[:space:]]*\(/usr/lib\|/System\)/'; then echo "innoextract needs more than the system has" >&2; exit 1; fi
strip -o "$out/innoextract" "$work/inno/b/innoextract"
# What the packer puts beside it.
{
  cat "$work/inno/LICENSE"
  printf '\n\nBoost, linked into innoextract\n\n'
  cat "$work/boost/LICENSE_1_0.txt"
  printf '\n\nliblzma, linked into innoextract\n\n'
  cat "$work/xz/COPYING.0BSD"
} >"$out/innoextract-LICENSE.txt"
echo $inno >"$work/done"
