# AlmaLinux 9 ベースの RPM ビルドコンテナ
FROM almalinux:9

#
# EPELリポジトリを有効化する
#
RUN dnf -y \
        --setopt=timeout=30 \
        --setopt=minrate=10240 \
        install epel-release \
    && dnf clean all

# 必要なツール類をインストール
RUN dnf -y \
        --setopt=timeout=30 \
        --setopt=minrate=10240 \
        --setopt=install_weak_deps=False \
        install \
        rpm-build \
        make \
        gcc \
        git \
        tar \
        gzip \
        xz \
        python3 \
        python3-devel \
        python3-pip \
        python3-pytest \
        python3-coverage \
        python3-pyyaml \
        python3-jsonschema \
        gettext \
        autoconf \
        automake \
        libtool \
        gettext-devel \
        pkgconf-pkg-config \
        glibc-langpack-en \
        glibc-langpack-ja \
    && dnf clean all

# ホスト側からソースツリーをマウントして使う想定
# (make rpm ターゲットで -v オプションを指定)
#
# コンテナ内では:
#   /src  : ptp-wait-ready のソースツリー
#   /dist : 出力 RPM を置くディレクトリ
#
# entrypoint-rpm.sh で:
#   cd /src
#   ./autogen.sh
#   ./configure
#   make
#   make rpm (あるいは rpmbuild 呼び出し) を実行する

# エントリスクリプトをコピー (リポジトリ内のファイルを使う場合)
COPY entrypoint-rpm.sh /usr/local/bin/entrypoint-rpm.sh
RUN chmod +x /usr/local/bin/entrypoint-rpm.sh

WORKDIR /src
ENTRYPOINT ["/usr/local/bin/entrypoint-rpm.sh"]
