# ptp-wait-ready

## 概要

`ptp-wait-ready` は, linuxptpを使用するノードについて, 複数のPTPネットワークインターフェースをまとめて監視し, ノードとしてPTPを利用可能な状態に到達するまで待機するコマンドである。

ノードの役割として `GRANDMASTER`, `CLIENT`, `BOUNDARY_CLOCK` を指定できる。監視対象NICの一部が故障した場合は故障内容と冗長性低下をログへ出力し, 残存する利用可能なNICでreadiness条件が成立する場合は正常終了する。

詳細な機能仕様は `docs/FD/function-design.md` を参照する。

## 主な機能

主な機能は以下のとおりである。

- 複数の監視対象ネットワークインターフェースの存在確認
- リンクのcarrier UP待機
- hardware timestamping capabilityおよびPHCの確認
- `ptp4l` のsystemd service unit状態確認
- `pmc` によるPTP管理通信の利用可能待機
- `PORT_PROPERTIES_NP` によるLinuxインターフェース名, `portIdentity`, `portState`, timestamping方式の取得
- `GRANDMASTER`, `CLIENT`, `BOUNDARY_CLOCK` のnode role別readiness判定
- `CLIENT` / `BOUNDARY_CLOCK` の `TIME_STATUS_NP.master_offset` による同期品質確認
- インターフェース単位の `FAULTY` episode管理
- 故障NICを除外した縮退状態でのreadiness判定
- ノード単位の連続成功サンプルによる安定性確認
- YAML設定ファイルの読み込み
- JSON Schema Draft 7による設定ファイル検証
- ノード単位のsystemd serviceによる起動
- BashおよびZshのコマンド補完

`CLIENT` および `BOUNDARY_CLOCK` の同期品質判定では `gmPresent` を必須条件とせず, `master_offset` の絶対値が設定された許容値以下であることを確認する。

## 動作環境

本プロジェクトはPython 3.9以降を対象とする。

実行時には主として以下を使用する。

- Python 3
- linuxptp (ptp4l, pmc)
- PyYAML
- jsonschema
- systemd
- ethtool

RPMパッケージはAlmaLinux 9, DEBパッケージはUbuntu 24.04を使用するDocker構築環境を用意している。

## ソースからの構築

Autotoolsの生成ファイルを作成する。

```console
./autogen.sh
```

続いてconfigureを実行する。

```console
./configure
```

通常の構築は以下で実行する。

```console
make
```

テストは以下で実行する。

```console
make check
```

カバレッジを取得する場合は以下を実行する。

```console
make coverage
```

配布用tarballは以下で生成する。

```console
make dist
```

## RPMパッケージの作成

RPMパッケージはDocker内のAlmaLinux 9環境で作成する。

```console
make rpm
```

Docker image構築およびcontainer実行ではhost networkを使用する。生成物は `dist/` 配下に出力する。

## DEBパッケージの作成

DEBパッケージはDocker内のUbuntu 24.04環境で作成する。

```console
make deb
```

生成物は `dist/` 配下に出力する。通常の `make` ではRPM/DEBパッケージ作成用のDocker処理を実行しない。

## 基本的な使用方法

CLIのみでCLIENTとして実行する例を以下に示す。

```console
sudo ptp-wait-ready \
    --node-role CLIENT \
    --interface tsnnic0 \
    --interface tsnnic1 \
    --max-master-offset-ns 1000
```

BOUNDARY_CLOCKとしてMASTERポートを1本以上要求する例を以下に示す。

```console
sudo ptp-wait-ready \
    --node-role BOUNDARY_CLOCK \
    --interface tsnnic0 \
    --interface tsnnic1 \
    --interface tsnnic2 \
    --interface tsnnic3 \
    --max-master-offset-ns 1000 \
    --require-master-port
```

GRANDMASTERとして実行する例を以下に示す。

```console
sudo ptp-wait-ready \
    --node-role GRANDMASTER \
    --interface tsnnic0 \
    --interface tsnnic1
```

利用可能なコマンドラインオプションは以下で確認する。

```console
ptp-wait-ready --help
```

## YAML設定ファイル

`--config` を指定するとYAML形式の設定ファイルを読み込む。

```console
sudo ptp-wait-ready \
    --config /etc/ptp-wait-ready/ptp-wait-ready.yaml
```

`--config` を指定しない場合は設定ファイルを自動探索しない。

設定値の優先順位は以下のとおりである。

1. コマンドラインで明示的に指定した値
2. YAML設定ファイルの値
3. プログラムの組み込み既定値

設定ファイルはJSON Schema Draft 7に基づいて検証する。未知の設定キー, 型の不一致, 値域の不正などは設定エラーとして扱う。

サンプル設定ファイルはパッケージインストール後に以下へ配置する。

```text
/usr/share/doc/ptp-wait-ready/examples/
├── grandmaster.yaml
├── client.yaml
└── boundary-clock.yaml
```

運用設定はノード単位に以下へ作成する。

```text
/etc/ptp-wait-ready/ptp-wait-ready.yaml
```

設定例は `interfaces` にreadiness評価へ参加させるNICを列挙する。NIC本数は決め打ちせず, 実際のノード構成に応じて指定する。

## systemdからの使用

systemdではノード単位の `ptp-wait-ready.service` を使用する。

例えばCLIENT用サンプルから設定ファイルを作成する場合は以下を実行する。

```console
sudo install -d -m 0755 /etc/ptp-wait-ready
sudo cp \
    /usr/share/doc/ptp-wait-ready/examples/client.yaml \
    /etc/ptp-wait-ready/ptp-wait-ready.yaml
```

設定内容を対象ノードに合わせて変更した後, serviceを有効化して起動する。

```console
sudo systemctl enable --now ptp-wait-ready.service
```

状態は以下で確認する。

```console
systemctl status ptp-wait-ready.service
```

ログは以下で確認する。

```console
journalctl -u ptp-wait-ready.service -b
```

serviceは `Type=oneshot` および `RemainAfterExit=yes` を使用する。readinessが成立してコマンドが正常終了すると `active (exited)` の状態を維持する。

パッケージのインストール時にはserviceを自動的にenableまたはstartしない。

## 故障NICの扱い

監視対象NICが故障して利用不能と確定した場合, 当該NICについてERRORログを最初の1回だけ出力する。FAILEDとなったNIC集合が変化した場合は, 残存NIC本数をWARNINGログで通知する。

例を以下に示す。

```text
ERROR: PTP interface tsnnic3 is unavailable: link timeout exceeded
WARNING: Continuing PTP readiness evaluation with 3 of 4 configured interfaces
```

故障NICはnode role判定から除外し, 残存する利用可能なNICでreadiness条件を評価する。ただし `TRANSITIONING` のNICが残る間はreadiness成立としない。

## テスト

モジュール単体テストにはpytestを使用する。

```console
make check
```

開発環境でcoverageモジュールを利用できる場合は以下でカバレッジを確認する。

```console
make coverage
```

`make` 等の開発環境を持たない実機でpytestを直接実行する用途として `tests/mt/run-test-module-test.sh` を用意している。

## ドキュメント

コマンドの目的, 用語, CLI仕様, YAML設定ファイル仕様, node role別readiness判定, systemd連携, 終了コード, メッセージおよびトラブル内容の詳細は以下を参照する。

- [ptp-wait-ready 機能仕様書](docs/FD/function-design.md)

## ライセンス

本ソフトウェアはBSD 2-Clause Licenseの下で配布する。詳細はプロジェクト直下の `LICENSE` を参照する。

Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)
