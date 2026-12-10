#!/bin/sh
set -eu

WORKDIR=/tmp/project-build
mkdir -p "${WORKDIR}"

cp -a /src/. "${WORKDIR}/"
cd "${WORKDIR}"

# Autotools 生成物をコンテナ内のパスで作り直し,
# dh_auto_clean の distclean がホストパスに触れないようにする。
echo "[entrypoint-deb] ./autogen.sh / ./configure を事前実行します"
./autogen.sh
./configure PYTHON=python3 --prefix=/usr --sysconfdir=/etc

# configure.ac の upstream version と debian/changelog の upstream version が
# 一致していることを確認する。Debian revision (-1 など) は比較対象外とする。
PACKAGE_VERSION="$(sed -n 's/^PACKAGE_VERSION = //p' Makefile | head -n 1)"
DEBIAN_VERSION="$(dpkg-parsechangelog --show-field Version)"
DEBIAN_VERSION_NO_EPOCH="${DEBIAN_VERSION#*:}"
DEBIAN_UPSTREAM_VERSION="${DEBIAN_VERSION_NO_EPOCH%-*}"

if [ -z "${PACKAGE_VERSION}" ]; then
    echo "ERROR: configure で生成された PACKAGE_VERSION を取得できません" >&2
    exit 1
fi

if [ "${PACKAGE_VERSION}" != "${DEBIAN_UPSTREAM_VERSION}" ]; then
    echo "ERROR: package version mismatch" >&2
    echo "  configure.ac:     ${PACKAGE_VERSION}" >&2
    echo "  debian/changelog: ${DEBIAN_VERSION}" >&2
    exit 1
fi

# distclean を先に流しておき, 後段の dpkg-buildpackage が同じ処理を行っても
# コンテナ内で完結するようにする。
echo "[entrypoint-deb] make distclean を先行実行します"
make distclean || true

echo "[entrypoint-deb] dpkg-buildpackage -us -uc -b を実行します"

dpkg-buildpackage -us -uc -b

echo "[entrypoint-deb] /dist に .deb をコピーします"
mkdir -p /dist
find .. -maxdepth 1 -type f -name '*.deb' -print -exec cp -v {} /dist/ \;

echo "[entrypoint-deb] 完了しました"
