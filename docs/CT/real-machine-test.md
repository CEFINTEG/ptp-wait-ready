# ptp-wait-ready 実機試験仕様書

## 変更履歴

| 版数 | 日付 | 更新者 | 更新内容 |
| --- | --- | --- | --- |
| 1.1 | 2026/08/26 | 加藤 | 実機試験をCTスクリプト方式へ変更し, パッケージライフサイクル, GRANDMASTER, CLIENT, systemd連携および一括実行の試験仕様を定義。 |
| 1.0 | 2026/08/26 | 加藤 | 初版作成。 |

## 目次

- [ptp-wait-ready 実機試験仕様書](#ptp-wait-ready-実機試験仕様書)
  - [変更履歴](#変更履歴)
  - [目次](#目次)
  - [1. 本書の目的](#1-本書の目的)
  - [2. 用語](#2-用語)
  - [3. 試験対象環境](#3-試験対象環境)
    - [3.1 試験対象環境設定ファイル](#31-試験対象環境設定ファイル)
  - [4. 試験スクリプト共通仕様](#4-試験スクリプト共通仕様)
  - [5. パッケージライフサイクル試験](#5-パッケージライフサイクル試験)
    - [5.1 CT-PKG-RPM-01 RPMパッケージの収録内容確認](#51-ct-pkg-rpm-01-rpmパッケージの収録内容確認)
    - [5.2 CT-PKG-RPM-02 RPMパッケージの新規導入とservice状態確認](#52-ct-pkg-rpm-02-rpmパッケージの新規導入とservice状態確認)
    - [5.3 CT-PKG-RPM-03 RPMパッケージ削除時の空ディレクトリ削除確認](#53-ct-pkg-rpm-03-rpmパッケージ削除時の空ディレクトリ削除確認)
    - [5.4 CT-PKG-RPM-04 RPMパッケージ削除時の利用者設定保持確認](#54-ct-pkg-rpm-04-rpmパッケージ削除時の利用者設定保持確認)
    - [5.5 CT-PKG-DEB-01 DEBパッケージの収録内容確認](#55-ct-pkg-deb-01-debパッケージの収録内容確認)
    - [5.6 CT-PKG-DEB-02 DEBパッケージの新規導入とservice状態確認](#56-ct-pkg-deb-02-debパッケージの新規導入とservice状態確認)
    - [5.7 CT-PKG-DEB-03 DEBパッケージ削除時の空ディレクトリ削除確認](#57-ct-pkg-deb-03-debパッケージ削除時の空ディレクトリ削除確認)
    - [5.8 CT-PKG-DEB-04 DEBパッケージ削除時の利用者設定保持確認](#58-ct-pkg-deb-04-debパッケージ削除時の利用者設定保持確認)
  - [6. 共通前提条件試験](#6-共通前提条件試験)
    - [6.1 CT-PREREQUISITE 機能試験前提条件確認](#61-ct-prerequisite-機能試験前提条件確認)
  - [7. 機能正常系試験](#7-機能正常系試験)
    - [7.1 CT-FUNC-GM-01 GRANDMASTER正常系](#71-ct-func-gm-01-grandmaster正常系)
    - [7.2 CT-FUNC-CLIENT-01 CLIENT正常系](#72-ct-func-client-01-client正常系)
  - [8. systemd連携試験](#8-systemd連携試験)
    - [8.1 CT-SYSTEMD-CLIENT-01 CLIENT service正常起動](#81-ct-systemd-client-01-client-service正常起動)
    - [8.2 CT-SYSTEMD-GM-01 GRANDMASTER service正常起動](#82-ct-systemd-gm-01-grandmaster-service正常起動)
  - [9. 一括実行](#9-一括実行)
  - [10. 実機試験対象外項目](#10-実機試験対象外項目)
  - [11. 参考資料](#11-参考資料)
    - [11.1 公式ドキュメント](#111-公式ドキュメント)

## 1. 本書の目的

本書は, `ptp-wait-ready` のRPMパッケージおよびDEBパッケージを実機へ導入し, `tests/ct/` に配置したCTスクリプトを用いて, パッケージの導入と削除, systemd連携, GRANDMASTERおよびCLIENTのreadiness判定を確認する実機試験仕様を定義する。

各CTスクリプトは, 試験操作, 確認および合否判定を実施し, 結果を標準出力へ出力する。本書は各CTの試験目的, 前提条件, 確認内容および合格条件を定義し, CTスクリプトの実装だけを試験仕様の根拠とはしない。

実機環境ではNICの物理的な切断および故障注入を実施できないため, NIC故障時の縮退動作, FAULTY episode上限超過, 全NIC FAILED等の故障系試験は本書の実機試験対象外とする。これらの動作はpytestによるモジュール試験で確認する。

## 2. 用語

本書で使用する用語を以下に定義する。

| 正式名称 | 略称 | 意味 |
| --- | --- | --- |
| Component Test | CT | 実機上で複数の機能を組み合わせて動作を確認する試験。本書では `tests/ct/` 配下のスクリプトで実施する。 |
| RPM Package Manager | RPM | RPM形式のソフトウェアパッケージを導入, 照会, 検証および削除する仕組み。 |
| Debian package | DEB | Debian系Linuxディストリビューションでソフトウェアを配布するためのパッケージ形式。 |
| Dandified YUM | DNF | RPMパッケージとその依存関係を管理する仕組み。 |
| Advanced Package Tool | APT | DEBパッケージとその依存関係を管理する仕組み。 |
| systemd | - | Linuxでサービスの起動, 停止および状態管理を行う仕組み。 |
| systemd service unit | - | systemdがサービスを管理する単位。本書では `ptp-wait-ready.service` および `ptp4l.service` を対象とする。 |
| Precision Time Protocol | PTP | ネットワークで接続されたクロックを高精度に同期するための通信規約。 |
| linuxptp | - | LinuxでPTPを利用するためのソフトウェア群。 |
| ptp4l | - | linuxptpに含まれ, PTPポートの状態管理と時刻同期を行うプログラム。 |
| PTP Hardware Clock | PHC | Linuxから利用可能なPTP用ハードウェアクロック。 |
| GRANDMASTER | - | 本書におけるnode roleの一つ。利用可能な監視対象PTPポートにSLAVEが存在せず, 1本以上がMASTERであり, その他がPASSIVEであるノードを表す。 |
| CLIENT | - | 本書におけるnode roleの一つ。利用可能な監視対象PTPポートのちょうど1本がSLAVEであり, MASTERが存在せず, その他がPASSIVEであるノードを表す。 |
| readiness | - | `ptp-wait-ready` が後続処理を開始可能と判定するノード状態。 |
| pytest | - | Pythonプログラムの自動試験を実行するためのソフトウェア。 |
| sudoコマンド | sudo | 指定したコマンドを管理者権限で実行するコマンド。 |
| rpmコマンド | rpm | RPMパッケージの情報および収録ファイルを確認するコマンド。 |
| dnfコマンド | dnf | AlmaLinux 9でRPMパッケージを導入および削除するコマンド。 |
| aptコマンド | apt | Ubuntu 24.04でDEBパッケージを導入および削除するコマンド。 |
| dpkg-queryコマンド | dpkg-query | Debian系Linuxで導入済みパッケージの情報を確認するコマンド。 |
| dpkg-debコマンド | dpkg-deb | DEBパッケージの情報および収録ファイルを確認するコマンド。 |
| systemctlコマンド | systemctl | systemd service unitの状態確認, 起動, 停止および有効化を行うコマンド。 |
| journalctlコマンド | journalctl | systemdが保存したログを表示するコマンド。 |
| pmcコマンド | pmc | linuxptpに含まれ, PTP管理情報を取得するコマンド。 |
| ethtoolコマンド | ethtool | NICの機能情報を確認するコマンド。本書ではhardware timestamping機能およびPHC番号の確認に使用する。 |
| ipコマンド | ip | Linuxのネットワークインターフェース状態を確認するコマンド。 |
| ptp-wait-readyコマンド | ptp-wait-ready | 本試験対象のコマンド。複数のPTPインターフェースを監視し, ノード単位のreadinessを判定する。 |

## 3. 試験対象環境

実機試験は以下の環境を対象とする。

| 項目 | GRANDMASTER環境 | CLIENT環境 |
| --- | --- | --- |
| Linuxディストリビューション | AlmaLinux 9または同等のRPM試験環境 | AlmaLinux 9またはUbuntu 24.04のCLIENT試験環境 |
| linuxptp | 4.4 | 4.4 |
| 監視対象NIC | `tsnnic0`, `tsnnic1` | `tsnnic0`, `tsnnic1` |
| 正常時PTPポート状態 | `MASTER`, `MASTER` | `PASSIVE`, `SLAVE` |
| ptp4l service | `ptp4l.service` | `ptp4l.service` |

BOUNDARY_CLOCKは試験対象となる実機構成が存在しないため, 本書の実機試験対象外とする。

### 3.1 試験対象環境設定ファイル

CTスクリプトが共通して使用する試験対象環境の設定値は, `tests/ct/ct-config.sh` に記載する。各CTスクリプトはこのファイルを読み込み, パッケージ名, systemd service unit名, 設定ファイルの配置先, 監視対象NICおよび同期品質の判定値を共通利用する。

`ct-config.sh` に設定する変数を以下に示す。

| 変数名 | 設定する内容 | 設定例 |
| --- | --- | --- |
| `CT_PACKAGE_NAME` | 試験対象パッケージの名称を指定する。 | `ptp-wait-ready` |
| `CT_PACKAGE_VERSION` | 試験対象パッケージの版数を指定する。 | `0.1.0` |
| `CT_RPM_RELEASE` | RPMパッケージのリリース番号を指定する。 | `1.el9` |
| `CT_DEB_REVISION` | DEBパッケージのDebian revisionを指定する。 | `1` |
| `CT_RPM_PACKAGE_FILE` | 実機試験で使用するRPMパッケージのファイル名を指定する。 | `ptp-wait-ready-0.1.0-1.el9.noarch.rpm` |
| `CT_DEB_PACKAGE_FILE` | 実機試験で使用するDEBパッケージのファイル名を指定する。 | `ptp-wait-ready_0.1.0-1_all.deb` |
| `CT_PACKAGE_DIR` | 試験対象パッケージを配置するディレクトリを指定する。環境変数で指定した値を優先し, 未指定時はカレントディレクトリを使用する。 | `.` |
| `CT_SYSTEMD_UNIT` | 試験対象となるptp-wait-readyのsystemd service unit名を指定する。 | `ptp-wait-ready.service` |
| `CT_PTP4L_UNIT` | 前提条件確認で稼働状態を確認するptp4lのsystemd service unit名を指定する。 | `ptp4l.service` |
| `CT_CONFIG_DIR` | ptp-wait-readyの実設定を配置するディレクトリを指定する。 | `/etc/ptp-wait-ready` |
| `CT_CONFIG_FILE` | systemd連携試験で使用するptp-wait-ready設定ファイルのパスを指定する。 | `/etc/ptp-wait-ready/ptp-wait-ready.yaml` |
| `CT_DOC_DIR` | パッケージがインストールする文書ディレクトリを指定する。 | `/usr/share/doc/ptp-wait-ready` |
| `CT_EXAMPLES_DIR` | パッケージがインストールするサンプル設定ファイルのディレクトリを指定する。 | `/usr/share/doc/ptp-wait-ready/examples` |
| `CT_RPM_PACKAGE_PATH` | `CT_PACKAGE_DIR` と `CT_RPM_PACKAGE_FILE` からRPMパッケージの参照パスを設定する。通常は式を変更しない。 | `${CT_PACKAGE_DIR%/}/${CT_RPM_PACKAGE_FILE}` |
| `CT_DEB_PACKAGE_PATH` | `CT_PACKAGE_DIR` と `CT_DEB_PACKAGE_FILE` からDEBパッケージの参照パスを設定する。通常は式を変更しない。 | `${CT_PACKAGE_DIR%/}/${CT_DEB_PACKAGE_FILE}` |
| `CT_INTERFACE_PRIMARY` | 実機試験で監視する第1のPTP用NIC名を指定する。 | `tsnnic0` |
| `CT_INTERFACE_SECONDARY` | 実機試験で監視する第2のPTP用NIC名を指定する。 | `tsnnic1` |
| `CT_MASTER_OFFSET_LIMIT_NS` | CLIENT正常系で許容する `master_offset` の絶対値上限をns単位で指定する。 | `1000` |

設定例を以下に示す。左端の番号は説明用の行番号であり, `ct-config.sh` には記載しない。

```text
 1  CT_PACKAGE_NAME="ptp-wait-ready"
 2  CT_PACKAGE_VERSION="0.1.0"
 3  CT_RPM_RELEASE="1.el9"
 4  CT_DEB_REVISION="1"
 5  CT_RPM_PACKAGE_FILE="ptp-wait-ready-0.1.0-1.el9.noarch.rpm"
 6  CT_DEB_PACKAGE_FILE="ptp-wait-ready_0.1.0-1_all.deb"
 7  CT_PACKAGE_DIR="${CT_PACKAGE_DIR:-.}"
 8  CT_SYSTEMD_UNIT="ptp-wait-ready.service"
 9  CT_PTP4L_UNIT="ptp4l.service"
10  CT_CONFIG_DIR="/etc/ptp-wait-ready"
11  CT_CONFIG_FILE="${CT_CONFIG_DIR}/ptp-wait-ready.yaml"
12  CT_DOC_DIR="/usr/share/doc/ptp-wait-ready"
13  CT_EXAMPLES_DIR="${CT_DOC_DIR}/examples"
14  CT_RPM_PACKAGE_PATH="${CT_PACKAGE_DIR%/}/${CT_RPM_PACKAGE_FILE}"
15  CT_DEB_PACKAGE_PATH="${CT_PACKAGE_DIR%/}/${CT_DEB_PACKAGE_FILE}"
16  CT_INTERFACE_PRIMARY="tsnnic0"
17  CT_INTERFACE_SECONDARY="tsnnic1"
18  CT_MASTER_OFFSET_LIMIT_NS=1000
```

| 行番号 | 設定値 | 有効になる動作 | 設定背景(未設定時/誤設定時の問題と防止理由) |
| --- | --- | --- | --- |
| 1 | `CT_PACKAGE_NAME="ptp-wait-ready"` | RPM/DEBの導入済みパッケージ照会および削除対象として `ptp-wait-ready` を使用する。 | 誤った名称を指定すると別パッケージの照会または削除を試みるため, 試験対象の正式なパッケージ名を指定する。 |
| 2 | `CT_PACKAGE_VERSION="0.1.0"` | パッケージ収録内容試験および導入後の版数確認で `0.1.0` を期待値として使用する。 | 実際の構築版数と異なる値を指定すると正常なパッケージをFAILと判定するため, `configure.ac` の版数と一致させる。 |
| 3 | `CT_RPM_RELEASE="1.el9"` | RPMパッケージのRelease期待値として `1.el9` を使用する。 | RPM specのReleaseと異なる値を指定すると正常なRPMをFAILと判定するため, 構築対象RPMのReleaseと一致させる。 |
| 4 | `CT_DEB_REVISION="1"` | DEBパッケージのDebian revision期待値として `1` を使用する。 | `debian/changelog` のrevisionと異なる値を指定すると正常なDEBをFAILと判定するため, 試験対象DEBと一致させる。 |
| 5 | `CT_RPM_PACKAGE_FILE="ptp-wait-ready-0.1.0-1.el9.noarch.rpm"` | RPM用CTが指定したファイル名を直接参照する。 | ファイル名を探索すると別版数のRPMを誤って試験する可能性があるため, 試験対象のファイル名を明示する。 |
| 6 | `CT_DEB_PACKAGE_FILE="ptp-wait-ready_0.1.0-1_all.deb"` | DEB用CTが指定したファイル名を直接参照する。 | ファイル名を探索すると別版数のDEBを誤って試験する可能性があるため, 試験対象のファイル名を明示する。 |
| 7 | `CT_PACKAGE_DIR="${CT_PACKAGE_DIR:-.}"` | `CT_PACKAGE_DIR` 環境変数が指定された場合はそのディレクトリを使用し, 未指定時はカレントディレクトリを使用する。 | パッケージ配置場所を変更できないと実機への持込み方法を制限するため変更可能とし, 未指定時の参照先を明確にする。 |
| 8 | `CT_SYSTEMD_UNIT="ptp-wait-ready.service"` | 導入後状態およびsystemd連携試験で対象service unitを指定する。 | 誤ったunit名を指定すると試験対象とは別のservice状態を判定するため, パッケージが提供するunit名を指定する。 |
| 9 | `CT_PTP4L_UNIT="ptp4l.service"` | 共通前提条件試験でptp4lの稼働状態を確認する。 | 実機で使用しているptp4l unitと異なる値を指定すると前提条件を正しく確認できないため, 実際のunit名を指定する。 |
| 10 | `CT_CONFIG_DIR="/etc/ptp-wait-ready"` | 設定ディレクトリの存在確認, 削除確認および利用者設定保持確認の対象を指定する。 | 誤ったパスを指定するとパッケージのディレクトリライフサイクルを検証できないため, 実際の設定配置先を指定する。 |
| 11 | `CT_CONFIG_FILE="${CT_CONFIG_DIR}/ptp-wait-ready.yaml"` | systemd連携試験で配置する実設定ファイルを指定する。 | `CT_CONFIG_DIR` と異なる場所を直接指定すると設定配置規則に不整合が生じるため, 設定ディレクトリから生成する。 |
| 12 | `CT_DOC_DIR="/usr/share/doc/ptp-wait-ready"` | 文書ディレクトリの収録確認およびアンインストール後の削除確認に使用する。 | 誤ったパスを指定すると空ディレクトリ削除仕様を確認できないため, パッケージの文書配置先を指定する。 |
| 13 | `CT_EXAMPLES_DIR="${CT_DOC_DIR}/examples"` | GRANDMASTER/CLIENT正常系とsystemd連携試験で配布サンプル設定の配置先を指定する。 | 文書ディレクトリと別に重複指定するとパス変更時に不整合が生じるため, `CT_DOC_DIR` から生成する。 |
| 14 | `CT_RPM_PACKAGE_PATH="${CT_PACKAGE_DIR%/}/${CT_RPM_PACKAGE_FILE}"` | RPM用CTが使用するパッケージファイルの参照パスを生成する。 | ディレクトリとファイル名を各CTで結合すると表記差が生じるため, 共通設定で一度だけ生成する。 |
| 15 | `CT_DEB_PACKAGE_PATH="${CT_PACKAGE_DIR%/}/${CT_DEB_PACKAGE_FILE}"` | DEB用CTが使用するパッケージファイルの参照パスを生成する。 | ディレクトリとファイル名を各CTで結合すると表記差が生じるため, 共通設定で一度だけ生成する。 |
| 16 | `CT_INTERFACE_PRIMARY="tsnnic0"` | GRANDMASTER/CLIENT正常系で第1の監視対象NICとして `tsnnic0` を確認する。 | 実機のPTP用NIC名と異なる値を指定するとPORT_PROPERTIES_NPおよびNIC機能確認の対象を特定できないため, 実機のNIC名を指定する。 |
| 17 | `CT_INTERFACE_SECONDARY="tsnnic1"` | GRANDMASTER/CLIENT正常系で第2の監視対象NICとして `tsnnic1` を確認する。 | 実機のPTP用NIC名と異なる値を指定すると複数NIC構成のreadiness条件を検証できないため, 実機のNIC名を指定する。 |
| 18 | `CT_MASTER_OFFSET_LIMIT_NS=1000` | CLIENT正常系で `master_offset` の絶対値が1000 ns以下であることを判定する。 | 実際のCLIENT設定と異なる上限を指定するとCLI試験とCT側の期待値が一致しないため, `client.yaml` の `max_master_offset_ns` と一致させる。 |

本書では, 試験対象パッケージ名は以下とする。CTスクリプトはパッケージ名を探索せず, `tests/ct/ct-config.sh` に記載した以下の名称を使用する。

| パッケージ形式 | ファイル名 |
| --- | --- |
| RPM | `ptp-wait-ready-0.1.0-1.el9.noarch.rpm` |
| DEB | `ptp-wait-ready_0.1.0-1_all.deb` |

実機では, 試験対象パッケージファイルをCTスクリプト実行時のカレントディレクトリへ配置する。別ディレクトリへ配置する場合は, 環境変数 `CT_PACKAGE_DIR` に配置ディレクトリを指定する。

## 4. 試験スクリプト共通仕様

CTスクリプトは以下の結果表示形式を使用する。

```text
[TEST] CT-PKG-RPM-03 RPM package removal with empty directories
[INFO] Removing RPM package ptp-wait-ready
[PASS] /etc/ptp-wait-ready does not exist
[RESULT] CT-PKG-RPM-03 PASS
```

異常を検出した場合は `[FAIL]` を出力し, 当該CTを終了ステータス1で終了する。コマンドライン引数の誤りは終了ステータス2とする。

一括実行スクリプトは, 個別CTの結果を集計し, 最後に以下の形式で表示する。

```text
[SUMMARY] PASS=7 FAIL=0 SKIP=0
[SUITE-RESULT] PASS
```

一括実行中に前提となるCTが失敗し, 後続CTを実施できない場合は `[RESULT] <CT-ID> SKIP` を出力する。一括実行全体で1件以上のFAILがある場合は終了ステータス1とする。

各個別CTは単独でも実行できる。ただし, 前提条件を満たしていない場合は前提条件不成立をFAILとして報告する。

## 5. パッケージライフサイクル試験

パッケージの導入と削除を機能試験より先に実施する。パッケージ削除試験では, パッケージが作成した空ディレクトリが残存しないことと, 利用者が作成した設定ファイルが誤って削除されないことを確認する。

### 5.1 CT-PKG-RPM-01 RPMパッケージの収録内容確認

試験目的は, RPMパッケージの名称, 版数, リリース番号, アーキテクチャ, 必須収録ファイル, 必須依存関係および弱依存関係が仕様どおりであることを確認することである。

前提条件は, `ptp-wait-ready-0.1.0-1.el9.noarch.rpm` がカレントディレクトリまたは `CT_PACKAGE_DIR` で指定したディレクトリに存在することである。

実行スクリプトを以下に示す。

```bash
sudo tests/ct/ct-pkg-rpm-01.sh
```

スクリプトは以下を確認する。

- パッケージ名が `ptp-wait-ready` であること。
- 版数が `0.1.0` であること。
- リリース番号が `1.el9` であること。
- アーキテクチャが `noarch` であること。
- 実行ファイル, systemd service unit, 設定ディレクトリ, Bash/Zsh補完, 3種類のサンプル設定, JSON Schemaが収録されること。
- `linuxptp`, `ethtool`, `systemd`, `python3-jsonschema`, `python3-pyyaml` が必須依存関係に含まれること。
- `bash-completion`, `zsh` が弱依存関係に含まれること。

合格条件は, すべての確認項目が成立し, `[RESULT] CT-PKG-RPM-01 PASS` を出力して終了ステータス0で終了することである。

### 5.2 CT-PKG-RPM-02 RPMパッケージの新規導入とservice状態確認

試験目的は, RPMパッケージを新規導入でき, 導入だけでは `ptp-wait-ready.service` が自動有効化および自動起動されないことを確認することである。

前提条件は, `ptp-wait-ready` が未導入であり, 試験対象RPMパッケージが存在することである。

実行スクリプトを以下に示す。

```bash
sudo tests/ct/ct-pkg-rpm-02.sh
```

スクリプトは以下を確認する。

- dnfコマンドによるRPMパッケージ導入が正常終了すること。
- 導入された版数が `0.1.0-1.el9` であること。
- `ptp-wait-ready.service` が `disabled` であること。
- `ptp-wait-ready.service` が `inactive` であること。

合格条件は, すべての確認項目が成立し, `[RESULT] CT-PKG-RPM-02 PASS` を出力して終了ステータス0で終了することである。

試験後は `ptp-wait-ready` が導入済みとなる。

### 5.3 CT-PKG-RPM-03 RPMパッケージ削除時の空ディレクトリ削除確認

試験目的は, 利用者設定ファイルが存在しない状態でRPMパッケージを削除した場合に, パッケージ管理対象ファイルと空ディレクトリが残存しないことを確認することである。

前提条件は, CT-PKG-RPM-02が完了し, `ptp-wait-ready` が導入済みであることである。

実行スクリプトを以下に示す。

```bash
sudo tests/ct/ct-pkg-rpm-03.sh
```

スクリプトは以下を確認する。

- 削除前に `/etc/ptp-wait-ready` が存在すること。
- 削除前に `/usr/share/doc/ptp-wait-ready` が存在すること。
- dnfコマンドによるRPMパッケージ削除が正常終了すること。
- 削除後に `/etc/ptp-wait-ready` が存在しないこと。
- 削除後に `/usr/share/doc/ptp-wait-ready` が存在しないこと。
- 削除後に `/usr/bin/ptp-wait-ready` が存在しないこと。
- 削除後に `/usr/lib/systemd/system/ptp-wait-ready.service` が存在しないこと。

合格条件は, すべての確認項目が成立し, `[RESULT] CT-PKG-RPM-03 PASS` を出力して終了ステータス0で終了することである。

試験後は `ptp-wait-ready` が未導入となる。

### 5.4 CT-PKG-RPM-04 RPMパッケージ削除時の利用者設定保持確認

試験目的は, 利用者が作成した `/etc/ptp-wait-ready/ptp-wait-ready.yaml` が存在する状態でRPMパッケージを削除した場合に, 利用者設定ファイルと設定ディレクトリが保持されることを確認することである。

前提条件は, `ptp-wait-ready` が未導入であり, 試験対象RPMパッケージが存在することである。

実行スクリプトを以下に示す。

```bash
sudo tests/ct/ct-pkg-rpm-04.sh
```

スクリプトは試験準備としてRPMパッケージを導入し, 試験専用の利用者設定ファイルをシェル処理で作成する。この設定ファイルはパッケージ削除動作だけを確認するためのファイルであり, `ptp-wait-ready` の機能試験には使用しない。

スクリプトは以下を確認する。

- 利用者設定ファイルを作成できること。
- dnfコマンドによるRPMパッケージ削除が正常終了すること。
- 削除後に `/etc/ptp-wait-ready` が残ること。
- 削除後に `/etc/ptp-wait-ready/ptp-wait-ready.yaml` が残ること。
- 削除後に `/usr/share/doc/ptp-wait-ready` が存在しないこと。

合格条件は, すべての確認項目が成立し, `[RESULT] CT-PKG-RPM-04 PASS` を出力して終了ステータス0で終了することである。

試験スクリプトは終了処理で試験専用の利用者設定ファイルと空になった設定ディレクトリを削除する。

### 5.5 CT-PKG-DEB-01 DEBパッケージの収録内容確認

試験目的は, DEBパッケージの名称, 版数, アーキテクチャ, 必須収録ファイル, 必須依存関係および推奨パッケージが仕様どおりであることを確認することである。

前提条件は, `ptp-wait-ready_0.1.0-1_all.deb` がカレントディレクトリまたは `CT_PACKAGE_DIR` で指定したディレクトリに存在することである。

実行スクリプトを以下に示す。

```bash
sudo tests/ct/ct-pkg-deb-01.sh
```

スクリプトは以下を確認する。

- パッケージ名が `ptp-wait-ready` であること。
- 版数が `0.1.0-1` であること。
- アーキテクチャが `all` であること。
- 実行ファイル, systemd service unit, 設定ディレクトリ, Bash/Zsh補完, 3種類のサンプル設定, JSON Schemaが収録されること。
- `python3`, `linuxptp`, `ethtool`, `systemd`, `python3-yaml`, `python3-jsonschema` が必須依存関係に含まれること。
- `bash-completion`, `zsh` が推奨パッケージに含まれること。

合格条件は, すべての確認項目が成立し, `[RESULT] CT-PKG-DEB-01 PASS` を出力して終了ステータス0で終了することである。

### 5.6 CT-PKG-DEB-02 DEBパッケージの新規導入とservice状態確認

試験目的は, DEBパッケージを新規導入でき, 導入だけでは `ptp-wait-ready.service` が自動有効化および自動起動されないことを確認することである。

前提条件は, `ptp-wait-ready` が未導入であり, 試験対象DEBパッケージが存在することである。

実行スクリプトを以下に示す。

```bash
sudo tests/ct/ct-pkg-deb-02.sh
```

スクリプトは以下を確認する。

- aptコマンドによるDEBパッケージ導入が正常終了すること。
- 導入された版数が `0.1.0-1` であること。
- `ptp-wait-ready.service` が `disabled` であること。
- `ptp-wait-ready.service` が `inactive` であること。

合格条件は, すべての確認項目が成立し, `[RESULT] CT-PKG-DEB-02 PASS` を出力して終了ステータス0で終了することである。

試験後は `ptp-wait-ready` が導入済みとなる。

### 5.7 CT-PKG-DEB-03 DEBパッケージ削除時の空ディレクトリ削除確認

試験目的は, 利用者設定ファイルが存在しない状態でDEBパッケージを削除した場合に, パッケージ管理対象ファイルと空ディレクトリが残存しないことを確認することである。

前提条件は, CT-PKG-DEB-02が完了し, `ptp-wait-ready` が導入済みであることである。

実行スクリプトを以下に示す。

```bash
sudo tests/ct/ct-pkg-deb-03.sh
```

スクリプトは以下を確認する。

- 削除前に `/etc/ptp-wait-ready` が存在すること。
- 削除前に `/usr/share/doc/ptp-wait-ready` が存在すること。
- aptコマンドによるDEBパッケージ削除が正常終了すること。
- 削除後に `/etc/ptp-wait-ready` が存在しないこと。
- 削除後に `/usr/share/doc/ptp-wait-ready` が存在しないこと。
- 削除後に `/usr/bin/ptp-wait-ready` が存在しないこと。
- 削除後に `/usr/lib/systemd/system/ptp-wait-ready.service` が存在しないこと。

合格条件は, すべての確認項目が成立し, `[RESULT] CT-PKG-DEB-03 PASS` を出力して終了ステータス0で終了することである。

試験後は `ptp-wait-ready` が未導入となる。

### 5.8 CT-PKG-DEB-04 DEBパッケージ削除時の利用者設定保持確認

試験目的は, 利用者が作成した `/etc/ptp-wait-ready/ptp-wait-ready.yaml` が存在する状態でDEBパッケージを削除した場合に, 利用者設定ファイルと設定ディレクトリが保持されることを確認することである。

前提条件は, `ptp-wait-ready` が未導入であり, 試験対象DEBパッケージが存在することである。

実行スクリプトを以下に示す。

```bash
sudo tests/ct/ct-pkg-deb-04.sh
```

スクリプトは試験準備としてDEBパッケージを導入し, 試験専用の利用者設定ファイルをシェル処理で作成する。この設定ファイルはパッケージ削除動作だけを確認するためのファイルであり, `ptp-wait-ready` の機能試験には使用しない。

スクリプトは以下を確認する。

- 利用者設定ファイルを作成できること。
- aptコマンドによるDEBパッケージ削除が正常終了すること。
- 削除後に `/etc/ptp-wait-ready` が残ること。
- 削除後に `/etc/ptp-wait-ready/ptp-wait-ready.yaml` が残ること。
- 削除後に `/usr/share/doc/ptp-wait-ready` が存在しないこと。

合格条件は, すべての確認項目が成立し, `[RESULT] CT-PKG-DEB-04 PASS` を出力して終了ステータス0で終了することである。

試験スクリプトは終了処理で試験専用の利用者設定ファイルと空になった設定ディレクトリを削除する。

## 6. 共通前提条件試験

### 6.1 CT-PREREQUISITE 機能試験前提条件確認

試験目的は, GRANDMASTERおよびCLIENTの機能正常系試験を実施するために必要な実行環境と, ネットワーク初期化, `ptp4l.service`, `ptp-wait-ready.service` の依存関係および起動順序が成立していることを確認することである。

前提条件は, `ptp-wait-ready` パッケージが導入済みであることである。

実行スクリプトを以下に示す。

```bash
sudo tests/ct/ct-prerequisite.sh
```

スクリプトは以下を確認する。

- `ptp4l`, `pmc`, `systemctl`, `ip`, `ethtool`, `ptp-wait-ready`, `awk`, `grep`, `tr` の各コマンドを利用できること。
- `ptp4l` の版数が `4.4` であること。
- `pmc` の版数が `4.4` であること。
- `ptp4l.service` が `active` であること。
- `ptp-wait-ready.service` の `Requires` に `network-online.target` が含まれること。
- `ptp-wait-ready.service` の `Requires` に `ptp4l.service` が含まれること。
- `ptp-wait-ready.service` の `After` に `network-online.target` が含まれること。
- `ptp-wait-ready.service` の `After` に `ptp4l.service` が含まれること。
- `ptp4l.service` の `After` に `network-online.target` が含まれること。

合格条件は, すべての確認項目が成立し, `[RESULT] CT-PREREQUISITE PASS` を出力して終了ステータス0で終了することである。

個々の確認項目が不成立の場合, CTスクリプトは `[FAIL]` を出力して失敗数を記録し, 継続可能な確認項目を実行する。すべての確認終了後に `ct_finish` が最終結果を判定し, 1件以上の失敗を記録した場合は `[RESULT] CT-PREREQUISITE FAIL` を出力して非0の終了ステータスで終了する。

## 7. 機能正常系試験

### 7.1 CT-FUNC-GM-01 GRANDMASTER正常系

試験目的は, GRANDMASTER実機のPTPポート構成とNIC機能が期待状態であり, 配布サンプル設定を使用した `ptp-wait-ready` がreadiness成立を判定できることを確認することである。

前提条件は, CT-PREREQUISITEがPASSであることである。

実行スクリプトを以下に示す。

```bash
sudo tests/ct/ct-func-gm-01.sh
```

スクリプトは以下を確認する。

- pmcコマンドで `PORT_PROPERTIES_NP` を取得できること。
- 実機固有の期待状態として `tsnnic0` および `tsnnic1` が `MASTER` であること。
- `tsnnic0` および `tsnnic1` のリンクが確立していること。
- `tsnnic0` および `tsnnic1` でhardware transmit timestamping, hardware receive timestampingおよびPHCを利用できること。
- `/usr/share/doc/ptp-wait-ready/examples/grandmaster.yaml` を使用したptp-wait-readyコマンドが終了ステータス0で終了すること。

上記の実機固有状態は, GRANDMASTERの一般条件である「SLAVEが0本, MASTERが1本以上, その他の利用可能なポートがPASSIVE」を満たす構成である。

合格条件は, すべての確認項目が成立し, `[RESULT] CT-FUNC-GM-01 PASS` を出力して終了ステータス0で終了することである。

### 7.2 CT-FUNC-CLIENT-01 CLIENT正常系

試験目的は, CLIENT実機のPTPポート構成, NIC機能および同期品質が期待状態であり, 配布サンプル設定を使用した `ptp-wait-ready` がreadiness成立を判定できることを確認することである。

前提条件は, CT-PREREQUISITEがPASSであることである。

実行スクリプトを以下に示す。

```bash
sudo tests/ct/ct-func-client-01.sh
```

スクリプトは以下を確認する。

- pmcコマンドで `PORT_PROPERTIES_NP` を取得できること。
- 実機固有の期待状態として `tsnnic0` が `PASSIVE`, `tsnnic1` が `SLAVE` であること。
- `tsnnic0` および `tsnnic1` のリンクが確立していること。
- `tsnnic0` および `tsnnic1` でhardware transmit timestamping, hardware receive timestampingおよびPHCを利用できること。
- pmcコマンドで `TIME_STATUS_NP` を取得できること。
- `master_offset` の絶対値が1000 ns以下であること。
- `/usr/share/doc/ptp-wait-ready/examples/client.yaml` を使用したptp-wait-readyコマンドが終了ステータス0で終了すること。

上記の実機固有状態は, CLIENTの一般条件である「SLAVEが1本, MASTERが0本, その他の利用可能なポートがPASSIVE」を満たす構成である。

合格条件は, すべての確認項目が成立し, `[RESULT] CT-FUNC-CLIENT-01 PASS` を出力して終了ステータス0で終了することである。

## 8. systemd連携試験

### 8.1 CT-SYSTEMD-CLIENT-01 CLIENT service正常起動

試験目的は, CLIENT用配布設定を実設定として配置した場合に, `ptp-wait-ready.service` がoneshot処理を正常終了し, `RemainAfterExit=yes` により `active (exited)` となることを確認することである。

前提条件は, CT-FUNC-CLIENT-01がPASSであり, `/etc/ptp-wait-ready/ptp-wait-ready.yaml` が存在しないことである。

実行スクリプトを以下に示す。

```bash
sudo tests/ct/ct-systemd-client-01.sh
```

スクリプトは以下を確認する。

- CLIENT用サンプル設定を `/etc/ptp-wait-ready/ptp-wait-ready.yaml` へ配置できること。
- `ptp-wait-ready.service` を正常に起動できること。
- serviceのActiveStateが `active` であること。
- serviceのSubStateが `exited` であること。
- journalに `PTP ready:` を含むreadiness成立メッセージが記録されること。

合格条件は, すべての確認項目が成立し, `[RESULT] CT-SYSTEMD-CLIENT-01 PASS` を出力して終了ステータス0で終了することである。

試験スクリプトは終了処理でserviceを停止し, 試験用に配置した設定ファイルを削除する。

### 8.2 CT-SYSTEMD-GM-01 GRANDMASTER service正常起動

試験目的は, GRANDMASTER用配布設定を実設定として配置した場合に, `ptp-wait-ready.service` がoneshot処理を正常終了し, `RemainAfterExit=yes` により `active (exited)` となることを確認することである。

前提条件は, CT-FUNC-GM-01がPASSであり, `/etc/ptp-wait-ready/ptp-wait-ready.yaml` が存在しないことである。

実行スクリプトを以下に示す。

```bash
sudo tests/ct/ct-systemd-gm-01.sh
```

スクリプトは以下を確認する。

- GRANDMASTER用サンプル設定を `/etc/ptp-wait-ready/ptp-wait-ready.yaml` へ配置できること。
- `ptp-wait-ready.service` を正常に起動できること。
- serviceのActiveStateが `active` であること。
- serviceのSubStateが `exited` であること。
- journalに `PTP ready:` を含むreadiness成立メッセージが記録されること。

合格条件は, すべての確認項目が成立し, `[RESULT] CT-SYSTEMD-GM-01 PASS` を出力して終了ステータス0で終了することである。

試験スクリプトは終了処理でserviceを停止し, 試験用に配置した設定ファイルを削除する。

## 9. 一括実行

RPM環境では以下の一括実行スクリプトを使用する。

```bash
sudo tests/ct/run-ct-rpm.sh GRANDMASTER
```

または,

```bash
sudo tests/ct/run-ct-rpm.sh CLIENT
```

DEB環境では以下を使用する。

```bash
sudo tests/ct/run-ct-deb.sh GRANDMASTER
```

または,

```bash
sudo tests/ct/run-ct-deb.sh CLIENT
```

一括実行スクリプトは以下の順序で試験する。

1. パッケージ収録内容確認。
2. パッケージ新規導入およびservice状態確認。
3. 空ディレクトリ削除確認。
4. 利用者設定保持確認。
5. 後続機能試験用のパッケージ再導入。
6. 共通前提条件確認。
7. 指定したnode roleの機能正常系試験。
8. 指定したnode roleのsystemd連携試験。

パッケージ導入試験が失敗した場合は, その導入状態を前提とする削除試験をSKIPする。共通前提条件試験が失敗した場合は, 機能正常系試験およびsystemd連携試験をSKIPする。機能正常系試験が失敗した場合は, 対応するsystemd連携試験をSKIPする。

一括実行の合格条件は, FAILが0件であり, `[SUITE-RESULT] PASS` を出力して終了ステータス0で終了することである。

## 10. 実機試験対象外項目

実機環境では故障注入を実施できないため, 以下を実機試験対象外とする。

| 項目 | 実機試験を実施しない理由 | 代替確認 |
| --- | --- | --- |
| PASSIVE NIC故障後の縮退継続 | NICリンク断または物理配線変更を実施できないため。 | `tests/mt/test_node_readiness_v2.py` のpytest試験で確認する。 |
| SLAVE NIC故障後のSLAVE切替 | NICリンク断または物理配線変更を実施できないため。 | `tests/mt/test_node_readiness_v2.py` のpytest試験で確認する。 |
| 全監視NIC FAILED時の即時異常終了 | 全PTPリンクの故障注入を実施できないため。 | `tests/mt/test_node_readiness_v2.py` のpytest試験で確認する。 |
| TRANSITIONINGからFAILEDへの遷移後の同一観測周期再評価 | timeoutを伴う故障状態を実機で生成できないため。 | `tests/mt/test_node_readiness_v2.py` のpytest試験で確認する。 |
| FAULTY episode上限超過 | FAULTYを必要回数だけ再現する操作を実施できないため。 | `tests/mt/test_node_readiness_v2.py` のpytest試験で確認する。 |
| BOUNDARY_CLOCK | 対象となる実機構成が存在しないため。 | `tests/mt/test_node_readiness_v2.py` のpytest試験で確認する。 |

pytestの全体結果は別途試験記録へ保存する。

## 11. 参考資料

### 11.1 公式ドキュメント

1. Component Test: [ISO/IEC/IEEE 24765:2017 Systems and software engineering - Vocabulary](https://www.iso.org/standard/71952.html)
2. RPM Package Managerおよびrpmコマンド: [rpm(8)](https://rpm.org/docs/4.20.x/man/rpm.8)
3. Dandified YUMおよびdnfコマンド: [DNF Command Reference](https://dnf.readthedocs.io/en/stable/command_ref.html)
4. Debian package, dpkg-queryコマンドおよびdpkg-debコマンド: [Debian dpkg documentation](https://www.debian.org/doc/manuals/debian-reference/ch02.en.html)
5. Advanced Package Toolおよびaptコマンド: [Ubuntu apt(8) manual page](https://manpages.ubuntu.com/manpages/noble/man8/apt.8.html)
6. systemdおよびsystemctlコマンド: [systemctl](https://www.freedesktop.org/software/systemd/man/latest/systemctl.html)
7. systemdおよびjournalctlコマンド: [journalctl](https://www.freedesktop.org/software/systemd/man/latest/journalctl.html)
8. Precision Time Protocol: [IEEE 1588 Working Group](https://sagroups.ieee.org/1588/)
9. linuxptpおよびptp4l: [linuxptp ptp4l manual page](https://github.com/richardcochran/linuxptp/blob/master/ptp4l.8)
10. linuxptpおよびpmcコマンド: [linuxptp pmc manual page](https://github.com/richardcochran/linuxptp/blob/master/pmc.8)
11. PTP Hardware Clock: [Linux kernel PTP hardware clock infrastructure](https://docs.kernel.org/driver-api/ptp.html)
12. ethtoolコマンド: [Linux kernel ethtool documentation](https://docs.kernel.org/networking/ethtool-netlink.html)
13. ipコマンド: [iproute2 repository](https://git.kernel.org/pub/scm/network/iproute2/iproute2.git/)
14. pytest: [pytest documentation](https://docs.pytest.org/)
15. sudoコマンド: [sudo manual](https://www.sudo.ws/docs/man/sudo.man/)
