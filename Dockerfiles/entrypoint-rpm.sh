#!/bin/sh
set -eu


WORKDIR=/tmp/project-build
mkdir -p "${WORKDIR}"

# /src にソースがマウントされている前提
cp -a /src/. "${WORKDIR}/"
cd "${WORKDIR}"

echo "[entrypoint-rpm] autogen.sh / configure / update-po / dist / rpmbuild を実行します"

# 1. autotools と i18n 更新
./autogen.sh
./configure

# configure.ac の upstream version を生成済み Makefile から取得する。
PACKAGE_VERSION="$(sed -n 's/^PACKAGE_VERSION = //p' Makefile | head -n 1)"

if [ -z "${PACKAGE_VERSION}" ]; then
    echo "ERROR: configure で生成された PACKAGE_VERSION を取得できません" >&2
    exit 1
fi

# po カタログ更新
( cd po && make update-po )

# 2. 配布用ソースアーカイブ生成 (ptp-wait-ready-<version>.tar.gz)
make dist

TARBALL="$(ls -t *.tar.gz | head -n 1 || true)"

if [ -z "$TARBALL" ] || [ ! -f "$TARBALL" ]; then
    echo "ERROR: make dist で *.tar.gz が生成されていません" >&2
    exit 1
fi

echo "[entrypoint-rpm] TARBALL = $TARBALL"

EXPECTED_TARBALL="ptp-wait-ready-${PACKAGE_VERSION}.tar.gz"

if [ "${TARBALL}" != "${EXPECTED_TARBALL}" ]; then
    echo "ERROR: source archive version mismatch" >&2
    echo "  configure.ac: ${PACKAGE_VERSION}" >&2
    echo "  tarball:      ${TARBALL}" >&2
    exit 1
fi

SPEC_VERSION="$(sed -n 's/^Version:[[:space:]]*//p' rpm/ptp-wait-ready.spec | head -n 1)"

if [ "${SPEC_VERSION}" != "${PACKAGE_VERSION}" ]; then
    echo "ERROR: RPM spec version mismatch" >&2
    echo "  configure.ac: ${PACKAGE_VERSION}" >&2
    echo "  RPM spec:     ${SPEC_VERSION}" >&2
    exit 1
fi

# 3. rpmbuild 用ディレクトリ
TOPDIR=/tmp/rpmbuild
mkdir -p "$TOPDIR"/{BUILD,RPMS,SOURCES,SPECS,SRPMS}

# 4. rpmbuild -ta で RPM ビルド
echo "[entrypoint-rpm] rpmbuild -ta を実行します"
rpmbuild -ta "$TARBALL" \
  --define "_topdir $TOPDIR"

# 5. 生成された .rpm を /dist にコピー
echo "[entrypoint-rpm] /dist へ .rpm をコピーします"
mkdir -p /dist
find "$TOPDIR/RPMS" -type f -name '*.rpm' -print -exec cp -v {} /dist/ \;

echo "[entrypoint-rpm] 完了しました"
