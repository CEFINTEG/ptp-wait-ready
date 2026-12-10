# ptp-wait-ready 機能仕様書

## 変更履歴

|版数|日付|更新者|更新内容|
|---|---|---|---|
|1.0|2026/08/24|加藤|初版作成|
|1.1|2026/08/24|加藤|YAML設定ファイル仕様およびsystemd連携仕様を追加|
|1.2|2026/08/24|加藤|ソフトウェアおよびパッケージの版数管理仕様を追加|
|1.3|2026/08/24|加藤|複数PTPインターフェースを対象とするノード単位readiness仕様を追加し, YAML設定形式をversion 2へ変更|
|1.4|2026/08/25|加藤|ノード単位systemd service, node role別サンプル設定, CLI補完および実装済みログ/終了ステータスを反映|

## 目次

- [ptp-wait-ready 機能仕様書](#ptp-wait-ready-機能仕様書)
  - [変更履歴](#変更履歴)
  - [目次](#目次)
  - [用語](#用語)
  - [1. はじめに](#1-はじめに)
    - [1.1 本書の目的](#11-本書の目的)
  - [2. `ptp-wait-ready` コマンドの目的](#2-ptp-wait-ready-コマンドの目的)
  - [3. 提供機能概要](#3-提供機能概要)
    - [3.1 PTP利用前提条件の確認](#31-ptp利用前提条件の確認)
    - [3.2 監視対象インターフェースの確認](#32-監視対象インターフェースの確認)
    - [3.3 pmc利用可能待機](#33-pmc利用可能待機)
    - [3.4 PTPポート情報取得](#34-ptpポート情報取得)
    - [3.5 インターフェース状態分類](#35-インターフェース状態分類)
    - [3.6 node role別readiness判定](#36-node-role別readiness判定)
    - [3.7 同期品質確認](#37-同期品質確認)
    - [3.8 タイムアウトおよび復旧回数制限](#38-タイムアウトおよび復旧回数制限)
  - [4. コマンド仕様](#4-コマンド仕様)
    - [4.1 概要](#41-概要)
    - [4.2 書式](#42-書式)
    - [4.3 コマンドラインオプション](#43-コマンドラインオプション)
    - [4.4 設定ファイル仕様](#44-設定ファイル仕様)
      - [4.4.1 概要](#441-概要)
      - [4.4.2 ファイル形式と配置](#442-ファイル形式と配置)
      - [4.4.3 YAMLキー仕様](#443-yamlキー仕様)
      - [4.4.4 設定例](#444-設定例)
      - [4.4.5 スキーマ検証](#445-スキーマ検証)
      - [4.4.6 YAML上のエラー位置表示](#446-yaml上のエラー位置表示)
      - [4.4.7 最終設定の意味検証](#447-最終設定の意味検証)
    - [4.5 readiness判定](#45-readiness判定)
      - [GRANDMASTER](#grandmaster)
      - [CLIENT](#client)
      - [BOUNDARY\_CLOCK](#boundary_clock)
    - [4.6 状態別の扱い](#46-状態別の扱い)
    - [4.7 終了ステータス](#47-終了ステータス)
    - [4.8 ログ出力仕様](#48-ログ出力仕様)
    - [4.9 メッセージ一覧](#49-メッセージ一覧)
  - [5. systemd連携仕様](#5-systemd連携仕様)
    - [5.1 概要](#51-概要)
    - [5.2 unit仕様](#52-unit仕様)
    - [5.3 設定ファイル](#53-設定ファイル)
    - [5.4 有効化および起動](#54-有効化および起動)
    - [5.5 状態確認](#55-状態確認)
    - [5.6 ログ確認](#56-ログ確認)
  - [6. ソフトウェアおよびパッケージの版数](#6-ソフトウェアおよびパッケージの版数)
    - [6.1 版数管理方針](#61-版数管理方針)
    - [6.2 RPMパッケージ](#62-rpmパッケージ)
    - [6.3 DEBパッケージ](#63-debパッケージ)
      - [6.3.1 DEBパッケージの版数仕様](#631-debパッケージの版数仕様)
      - [6.3.2 DEBパッケージ版数指定方式策定の背景](#632-debパッケージ版数指定方式策定の背景)
    - [6.4 ソース配布アーカイブおよびPythonモジュール](#64-ソース配布アーカイブおよびpythonモジュール)
  - [7. 動作仕様](#7-動作仕様)
    - [7.1 起動からreadiness成立まで](#71-起動からreadiness成立まで)
    - [7.2 インターフェース状態の扱い](#72-インターフェース状態の扱い)
    - [7.3 FAULTYの扱い](#73-faultyの扱い)
    - [7.4 node role別readiness](#74-node-role別readiness)
  - [8. 運用上の考え方](#8-運用上の考え方)
    - [8.1 自然復旧を待つ状態](#81-自然復旧を待つ状態)
    - [8.2 故障インターフェースの扱い](#82-故障インターフェースの扱い)
    - [8.3 ノード全体を異常終了とする条件](#83-ノード全体を異常終了とする条件)
  - [9. トラブルシューティング](#9-トラブルシューティング)
    - [9.1 PTPポート状態の確認手順](#91-ptpポート状態の確認手順)
    - [9.2 監視対象NICのhardware timestamping機能とPHCの確認手順](#92-監視対象nicのhardware-timestamping機能とphcの確認手順)
    - [9.3 監視対象NICのリンク状態確認手順](#93-監視対象nicのリンク状態確認手順)
    - [9.4 PTPサービスの稼働状態確認手順](#94-ptpサービスの稼働状態確認手順)
    - [9.5 PTP同期品質の確認手順](#95-ptp同期品質の確認手順)
    - [9.6 復旧操作](#96-復旧操作)
  - [10. 留意事項](#10-留意事項)
    - [10.1 起動途中の状態](#101-起動途中の状態)
    - [10.2 NIC故障時の扱い](#102-nic故障時の扱い)
    - [10.3 FAULTY発生時の扱い](#103-faulty発生時の扱い)
  - [11. 本ツール作成契機となったトラブル事例について](#11-本ツール作成契機となったトラブル事例について)
      - [11.1 現象](#111-現象)
      - [11.2 条件](#112-条件)
      - [11.3 原因概要](#113-原因概要)
      - [11.4 対処概要](#114-対処概要)
  - [12. 参考資料](#12-参考資料)
    - [12.1 公式ドキュメント](#121-公式ドキュメント)

## 用語

本書で使用する用語を以下のように定義する。
なお, 略称列の'-' は略称を使用しないことを意味する。

| 正式名称 | 略称 | 意味 |
| --- | --- | --- |
| Precision Time Protocol | PTP | IEEE 1588で標準化された, ネットワーク上のクロックを高精度に同期するためのプロトコル。 |
| PTPドメイン ( PTP domain ) | - | PTPにおいて, 互いに独立した時刻同期系を構成するための論理的な範囲。同じPTPドメインに属する機器間でPTPメッセージを交換して時刻同期を行う。 |
| Grandmaster Clock | Grandmaster, または, GM | PTPドメイン内で時刻の基準として選択され, 他のPTPクロックへ時刻を供給するクロック。 |
| PTP ポート | - | PTPクロックがPTPメッセージを送受信する論理的な通信点。PTPの状態機械はポート単位で状態を管理する。 |
| PTP ポート状態 | - | PTPポートの状態機械が保持する現在状態。本書では `portState` で取得される `MASTER`, `SLAVE`, `FAULTY` 等の状態を指す。 |
| YAML Ain't Markup Language | YAML | 構造化データを人間が読みやすいように表現するためのデータ形式。プログラムの設定ファイルの記述形式として使用する。本書では `ptp-wait-ready` の設定ファイル形式として使用する。 |
| JavaScript Object Notation | JSON | テキスト形式のデータ交換フォーマット。キーと値のペアで構成され, 設定ファイルやAPI レスポンスに広く使用される。 |
| JSON Schema | - | JSON形式のデータ構造, 型, 必須項目, 値域等の制約を記述するための仕様。本書ではYAML設定ファイルを読み込んで得られたデータ構造の検証に使用する。 |
| PyYAML | - | PythonからYAMLを読み書きするためのライブラリ。本コマンドでは安全なYAML読込とYAML上の位置情報取得に使用する。 |
| jsonschema | - | PythonからJSON Schemaによる検証を行うためのライブラリ。本コマンドではJSON Schema Draft 7による設定値検証に使用する。 |
| linuxptp | - | Linux上でIEEE 1588 PTPを実装するオープンソースソフトウェアパッケージ。`ptp4l`, `pmc`, `phc2sys` 等を含む。 |
| Unix Domain Socket | UDS | 同一ホスト上のプロセス間通信に用いるソケット。本書では主に `pmc` と `ptp4l` の管理通信に使用するソケットを指す。 |
| 管理 socket | - | `ptp4l` が管理メッセージを送受信するために提供するUDS。本書では `pmc` が `ptp4l` の管理情報を取得する際の通信経路を指す。 |
| Network Interface Card | NIC | サーバ等をEthernetなどのネットワークへ接続するためのハードウェア。 |
| Physical Layer | PHY | Ethernet等の物理層を実装し, 電気信号または光信号とデータリンク層側の信号との変換やリンク確立を行う装置または回路。 |
| キャリア (carrier) | - | Linuxネットワークインターフェースにおいて, 物理リンクが確立して通信媒体を利用できることを示す状態。本書では キャリア UP をリンク確立済み, キャリア DOWN を未確立として扱う。 |
| PTP Hardware Clock | PHC | LinuxのPTP clock infrastructureを介して利用できるハードウェアクロック。通常は `/dev/ptpN` として公開され, NICやPHY等で取得したハードウェアタイムスタンプの時刻基準として利用される。 |
| Local Area Network | LAN | 建物や構内などの限定された範囲で機器を相互接続するネットワーク。 |
| node role | - | 本書において, ノード全体として期待するPTP上の役割。`GRANDMASTER`, `CLIENT`, `BOUNDARY_CLOCK` のいずれかを指定する。 |
| GRANDMASTER | - | 本書におけるnode roleの一つ。利用可能な監視対象PTPポートにSLAVEが存在せず, 1本以上がMASTERとなり, その他がPASSIVEとなるノードを表す。 |
| CLIENT | - | 本書におけるnode roleの一つ。利用可能な監視対象PTPポートのちょうど1本がSLAVEとなり, MASTERが存在せず, その他がPASSIVEとなるノードを表す。 |
| Boundary Clock | - | 複数のPTPポートを持ち, あるポートで上流の時刻へ同期し, 別のポートから下流へ時刻を供給できるPTPクロック。 |
| BOUNDARY_CLOCK | - | 本書におけるnode roleの一つ。利用可能な監視対象PTPポートのちょうど1本がSLAVEとなり, その他がMASTERまたはPASSIVEとなるノードを表す。 |
| AVAILABLE | - | 監視対象インターフェースについてPTPポート情報を正常に取得でき, node roleのreadiness判定へ使用できる状態。 |
| TRANSITIONING | - | インターフェースまたはPTPポートが起動, 状態遷移, または障害復旧の途中であり, readinessをまだ確定できない状態。 |
| FAILED | - | 監視対象インターフェースが故障または継続的な異常により利用できず, そのインターフェースをnode roleのreadiness判定対象から除外する状態。 |
| readiness | - | 本コマンドが後続処理を開始可能と判定するノード状態。監視対象インターフェースのうちFAILEDを除くポートについてnode role固有の条件を満たし, TRANSITIONINGのポートが存在せず, 必要な同期品質条件が規定回数連続して成立した状態を指す。 |
| administratively UP | - | 管理設定上ネットワークインターフェースが有効化されている状態。物理リンクの確立を意味する キャリア UP とは区別する。 |
| UP | - | 本書では主に キャリア が検出され, ネットワークインターフェースの物理リンクが確立している状態を指す。 |
| DOWN | - | 本書では主に キャリア が検出されず, ネットワークインターフェースの物理リンクが確立していない状態を指す。 |
| MASTER | - | IEEE 1588のPTPポート状態の一つ。ポートが時刻同期情報を他のPTPクロックへ供給する側として動作している状態。本書ではMASTER側のreadiness判定対象状態である。 |
| SLAVE | - | IEEE 1588のPTPポート状態の一つ。ポートが選択されたmasterから時刻同期情報を受け, ローカルクロックを同期する側として動作している状態。本書ではSLAVE側のreadiness判定対象状態である。 |
| PORT_PROPERTIES_NP | - | linuxptpが提供する非標準の管理データセット。本書では `pmc` の `GET PORT_PROPERTIES_NP` によりPTPポートの `portIdentity`, `portState`, timestamping方式, 対応するLinuxインターフェース名を取得する。 |
| PORT_DATA_SET | - | IEEE 1588で定義されるポート単位のデータセット。 |
| portIdentity | - | PTPポートを識別する識別子。クロック識別子とポート番号から構成される。本コマンドはLinuxインターフェースとの対応を `PORT_PROPERTIES_NP.interface` から取得し, `portIdentity` の値やport numberから推測しない。 |
| portState | - | PTPポートの現在の状態を示す値。本書では主に `PORT_PROPERTIES_NP` から取得する。 |
| FAULTY | - | IEEE 1588のPTPポート状態の一つ。PTPポートで障害が検出され, 通常のPTPメッセージ交換を行えない状態。本書では直ちに終了せず, linuxptpによるfault recoveryを一定条件まで待機する。 |
| fault recovery | - | linuxptpがPTPポートのfault発生後に一定時間待機し, ポートを再初期化して通常状態への復帰を試みる処理。 |
| fault episode | - | 本書で用いる用語。`FAULTY` 以外の状態から `FAULTY` に入ってから, `FAULTY` 以外へ復旧するまでの一連の期間を1回として数える障害発生単位。 |
| INITIALIZING | - | IEEE 1588のPTPポート状態の一つ。ポートの初期化処理中であり, 通常のPTP動作を開始する前の状態。 |
| LISTENING | - | IEEE 1588のPTPポート状態の一つ。Announceメッセージ等を受信してmaster選択に必要な情報を収集する状態。 |
| PRE_MASTER | - | IEEE 1588のPTPポート状態の一つ。MASTERへ遷移する前の過渡状態。 |
| PASSIVE | - | IEEE 1588のPTPポート状態の一つ。冗長なmaster送信を抑止するため, masterとしては送信せずPTPメッセージを監視する状態。 |
| UNCALIBRATED | - | IEEE 1588のPTPポート状態の一つ。slaveとして使用するmasterは選択されているが, ローカルクロックの同期がまだ確立していない状態。 |
| DISABLED | - | IEEE 1588のPTPポート状態の一つ。PTPポートが無効化され, PTPプロトコル動作を行わない状態。 |
| TIME_STATUS_NP | - | linuxptpが提供する非標準の管理データセット。本書では `pmc` で取得し, `master_offset`, `gmPresent`, `gmIdentity` 等の同期状態診断情報を参照する。 |
| master_offset | - | `TIME_STATUS_NP` に含まれる, ローカルクロックと現在のmasterとの時刻差をナノ秒単位で表す値。本書ではCLIENTおよびBOUNDARY_CLOCKの同期品質判定に絶対値を使用する。 |
| gmPresent | - | `TIME_STATUS_NP` に含まれる, Grandmasterが存在するとlinuxptpが認識しているかを示す真偽値。本書では診断情報として扱い, readinessの必須条件とはしない。 |
| gmIdentity | - | `TIME_STATUS_NP` に含まれる, 現在のGrandmasterのclock identityを示す値。本書では診断情報として扱い, readinessの必須条件とはしない。 |
| transportSpecific | - | IEEE 1588 PTPメッセージヘッダに含まれるフィールド。特定のtransportまたはprofileで使用される値であり, 本書では `pmc` の `-t` オプションへ渡す値を指す。 |
| hardware timestamping | - | パケットの送受信時刻をソフトウェア処理ではなくNIC, MACまたはPHY等のハードウェアで取得する仕組み。 |
| hardware timestamping capability | - | NIC, MAC, PHYおよびそのドライバが送受信パケットのhardware timestampingを提供できる能力。本書では `ethtool -T` の情報を用いて確認する。 |
| NIC capability | - | 本書ではNICおよびそのドライバが提供する機能能力を指し, 特にPTP/PHCおよびhardware timestampingへの対応状況を意味する。 |
| timestamp | - | 事象が発生した時刻を表す時刻情報。本書では主にPTPパケットの送受信時刻を指す。 |
| Pdelay | - | PTPのpeer-to-peer delay mechanismで隣接PTPポート間の伝搬遅延を測定するためのpeer delay処理。 |
| PTP profile | - | 特定の用途またはネットワーク環境向けに, IEEE 1588の属性値やオプションの使用方法を規定したPTP運用規則。 |
| PTP domain | - | 同一ネットワーク上で互いに独立して動作できるPTPシステムを識別するための論理的な領域。 |
| PTP servo | - | masterとの時刻差や周波数差を基に, ローカルクロックをmasterへ追従させるための制御処理。本書では同期品質が収束しない場合の調査対象として扱う。 |
| Linux OS | - | 無償で利用可能な基本ソフトウエアの一種。 |
| Linux カーネル | - | Linux OSの中核となるソフトウエアのこと。 |
| Linuxディストリビューション | - | Linuxカーネルとその他ソフトウェア群を1つにまとめ, 利用者が容易にインストール・利用できるようにしたもの。 |
| systemd | - | Linuxディストリビューションのシステム管理を担うソフトウェア群のこと。 |
| systemd service unit | - | systemdがサービスプロセスの起動, 停止および状態管理の単位, または, サービスプロセスの起動, 停止などに関する設定を記載した設定ファイルのこと。|
| PTP Management Message | - | IEEE 1588で規定されるPTPメッセージの一種であり, PTPクロックが保持する管理情報の取得・設定や管理操作を行うために使用するメッセージ。|
| PTP Management Client | - | PTP Management Messageを使用してPTPノードへ管理要求を送信し, 管理情報の取得・設定等を行うクライアント。本書ではlinuxptpパッケージのpmcコマンドがこれに該当する。 |
| ptp4l コマンド | ptp4l | linuxptpに含まれるプログラム。PTPメッセージを処理し, PTPポートの状態管理およびクロック同期を行う。 |
| pmcコマンド | pmc | linuxptpに含まれるPTP management client。PTP management messageを送信し, `ptp4l` 等から管理データセットを取得または設定するために使用する。 |
| phc2sys コマンド | phc2sys | linuxptpに含まれるプログラム。PHCとシステムクロック等のクロック間を同期するために使用する。 |
| systemctl コマンド | systemctl | systemdを操作し, unitの状態確認, 起動, 停止, 再起動等を行うコマンド。本書では主に `ptp4l` サービスの稼働確認に使用する。 |
| journalctl コマンド | journalctl | systemd journalに保存されたログを検索・表示するコマンド。本書では `ptp4l` サービスの障害原因調査に使用する。 |
| ethtool コマンド | ethtool | Ethernetデバイスおよびドライバの設定・状態・機能情報を取得または変更するLinuxのコマンド。本書では `ethtool -T` によりtimestamping capabilityとPHC情報を確認する。 |

## 1. はじめに

### 1.1 本書の目的

本書は, `ptp-wait-ready` コマンドが利用者および運用者に提供する機能と, その外部仕様を定義する。

本コマンドは, Time Sensitive Networking (TSN) を構成するノードの起動時に, PTP (Precision Time Protocol) の時刻同期処理が利用可能な状態へ遷移するまで待機し, 起動直後に発生し得る一時的な `FAULTY` 状態等を即座に致命的障害とは扱わず, linuxptp の復旧処理を考慮して readiness を判定するために使用する。

本書では, コマンド利用者から見える動作, 入力, 出力, 終了条件および運用時の対処を記載する。

PTP のプロトコル仕様, linuxptp 自体の詳細仕様, および TSN ネットワーク全体の設計については本書の対象外とする。

## 2. `ptp-wait-ready` コマンドの目的

ノード起動時には, 複数のネットワークインターフェース, PHY, PTP Hardware Clock (PHC), `ptp4l`, PTP隣接ノード等が同時には利用可能にならない場合がある。

また, 複数のPTPポートを持つノードでは, PTPの状態選択結果により各ポートが `MASTER`, `SLAVE`, `PASSIVE` 等の異なる状態となる。したがって, 特定の1本のNICが特定のPTPポート状態になることだけでは, ノード全体としてPTPを利用可能かを判定できない。

`ptp-wait-ready` は, 設定された複数のPTPインターフェースをまとめて監視し, ノードに指定された `GRANDMASTER`, `CLIENT` または `BOUNDARY_CLOCK` のnode roleに応じてreadinessを判定する。

本コマンドは以下を実現する。

1. PTPを利用するための静的な前提条件を確認する。
2. 設定された監視対象インターフェースについてリンク確立およびPTPポート登録を待機する。
3. `ptp4l` と `pmc` による管理通信が利用可能になるまで待機する。
4. `GET PORT_PROPERTIES_NP` によりLinuxインターフェース名とPTPポート状態の対応を取得する。
5. 各監視対象インターフェースを `AVAILABLE`, `TRANSITIONING`, `FAILED` に分類する。
6. `AVAILABLE` なPTPポート集合についてnode role固有のreadiness条件を評価する。
7. `CLIENT` および `BOUNDARY_CLOCK` では `TIME_STATUS_NP.master_offset` により同期品質を確認する。
8. 一部NICが故障した場合はその事実をエラーとして通知し, 故障NICを除く利用可能なNICでreadiness条件が成立するかを引き続き評価する。
9. readiness条件が規定回数連続して成立した場合に正常終了する。

本コマンドは, readinessの確認と異常検出を行い, その結果を終了ステータスおよびメッセージとして運用者へ通知する。

本コマンドはPTPの設定変更, ネットワークインターフェースの再起動, `ptp4l` の再起動等によって障害を修復する機能は提供しない。

## 3. 提供機能概要

### 3.1 PTP利用前提条件の確認

設定された監視対象インターフェースについて, PTP readinessを確認するために必要な前提条件を検査する。

主な確認対象は以下である。

- 監視対象インターフェースのLinux上での存在状態
- NICのhardware timestamping capabilityおよびPHC
- `ptp4l` サービスの動作状態
- `pmc` による管理通信の利用可否

個々のNICで異常を検出しても, 他のNICでnode role条件を満たせる可能性がある場合はノード全体を直ちに異常終了させず, 当該NICをFAILEDとして扱った上でreadiness評価を継続する。

### 3.2 監視対象インターフェースの確認

監視対象はYAML設定またはコマンドラインで指定された `interfaces` の集合とする。NIC本数は固定しない。

監視対象インターフェースごとにLinux上の存在, キャリア, hardware timestamping capability, PHC等を確認する。

Linux上から確認可能なネットワークインターフェース内に存在しない等の理由で利用不能と確定したNICはFAILEDとして記録し, ERRORレベルのログを出力する。FAILEDとなったNICはnode roleのreadiness判定から除外する。

キャリア DOWNやptp4lへのポート登録待ち等, 起動過程で改善する可能性がある状態はTRANSITIONINGとして待機する。

### 3.3 pmc利用可能待機

`ptp4l` のプロセスが起動していても, 起動直後には `pmc` による管理通信が一時的に利用できない場合がある。

本コマンドは一時的な `pmc` 通信失敗について再試行する。`pmc` コマンド自体が利用できない場合, `ptp4l` が停止している場合, または管理応答全体を解釈できない場合はノード単位の監視を継続できないため異常として扱う。

### 3.4 PTPポート情報取得

本コマンドは `pmc` の `GET PORT_PROPERTIES_NP` を使用し, linuxptpが管理するPTPポートについて以下を取得する。

- `portIdentity`
- `portState`
- timestamping方式
- 対応するLinuxインターフェース名 (`interface`)

設定されたLinuxインターフェース名と `PORT_PROPERTIES_NP.interface` を照合して監視対象PTPポートを決定する。`portIdentity` の値またはport numberからLinuxインターフェースとの対応を推測しない。

`PORT_PROPERTIES_NP` に設定外のインターフェースが含まれる場合, そのポートはreadiness判定対象としない。

### 3.5 インターフェース状態分類

各監視対象インターフェースを以下の状態に分類する。

| 分類 | 意味 | readiness上の扱い |
|---|---|---|
| `AVAILABLE` | PTPポート情報を取得でき, node role判定へ使用可能である。 | node role判定へ含める。 |
| `TRANSITIONING` | リンク確立, ptp4l登録, PTP状態遷移, または障害復旧の途中である。 | readiness未成立として待機する。 |
| `FAILED` | 故障または継続的な異常により利用できない。 | ERRORを出力し, node role判定から除外する。 |

`FAULTY` は直ちにFAILEDとはしない。linuxptpの復旧処理 (fault recovery)を許容し, インターフェース単位のfault episode上限を超えた場合にFAILEDへ分類する。

監視対象にTRANSITIONINGが1本以上残る間は, 後からPTP状態構成が変化する可能性があるためreadiness成立とはしない。

### 3.6 node role別readiness判定

FAILEDを除くAVAILABLEな監視対象PTPポートに対してnode role別条件を評価する。

| node role | SLAVE | MASTER | その他の許容状態 |
|---|---:|---:|---|
| `GRANDMASTER` | 0 | 1以上 | `PASSIVE` |
| `CLIENT` | 1 | 0 | `PASSIVE` |
| `BOUNDARY_CLOCK` | 1 | 0以上 | `MASTER`, `PASSIVE` |

`BOUNDARY_CLOCK` で `readiness.require_master_port: true` の場合は `MASTER` が1本以上存在することを追加条件とする。

一部NICがFAILEDでも, 残存するAVAILABLEなPTPポート集合で上記条件を満たせる場合はnode role条件を成立可能とする。

### 3.7 同期品質確認

`CLIENT` および `BOUNDARY_CLOCK` ではnode role条件が成立したサンプルごとに `TIME_STATUS_NP` をノード単位で1回取得し, `master_offset` の絶対値が設定された許容値以下であることを確認する。

`GRANDMASTER` では `master_offset` をreadiness条件に使用しない。

`gmPresent` および `gmIdentity` は診断情報として扱い, readinessの必須条件とはしない。

### 3.8 タイムアウトおよび復旧回数制限

起動途中の状態を無期限には待機しない。

主な待機上限は以下である。

- リンクアップ待機
- `PORT_PROPERTIES_NP` へのPTPポート登録待機
- `pmc` 利用可能待機
- ノード単位readiness成立待機

`FAULTY` episodeはインターフェース単位で管理する。同一の連続した `FAULTY` は1 episodeとして扱い, 一度 `FAULTY` 以外へ復旧した後に再度 `FAULTY` へ入った場合に新しいepisodeとして数える。

fault episode上限を超えたインターフェースはFAILEDとし, 他の利用可能なNICでreadiness条件を満たせるかを引き続き評価する。

## 4. コマンド仕様

### 4.1 概要

`ptp-wait-ready` は, 複数のTSN/PTPネットワークインターフェースをノード単位で監視し, 設定されたnode role (`GRANDMASTER`, `CLIENT`, `BOUNDARY_CLOCK`) のreadiness成立を確認するコマンドである。

通常はノード起動シーケンスから実行し, 終了ステータス `0` を後続処理の開始条件として使用する。

### 4.2 書式

設定ファイルを使用する基本書式を以下に示す。

```text
ptp-wait-ready --config <path> [options]
```

CLIのみで指定する場合は `--node-role` と1個以上の `--interface` を指定する。

```bash
sudo ptp-wait-ready \
    --node-role CLIENT \
    --interface tsnnic0 \
    --interface tsnnic1 \
    --max-master-offset-ns 1000
```

systemdから実行する場合は以下を使用する。

```bash
sudo ptp-wait-ready \
    --config /etc/ptp-wait-ready/ptp-wait-ready.yaml
```

### 4.3 コマンドラインオプション

| オプション | 意味 | 例 |
|---|---|---|
| `--config <path>` | YAML形式の設定ファイルを指定する。未指定時は自動探索しない。 | `--config /etc/ptp-wait-ready/ptp-wait-ready.yaml` |
| `--node-role <role>` | ノード全体で期待するPTP上の役割を指定する。 | `--node-role BOUNDARY_CLOCK` |
| `--interface <name>` | readiness評価対象インターフェースを指定する。複数回指定できる。 | `--interface tsnnic0 --interface tsnnic1` |
| `--ptp4l-service <name>` | `systemctl is-active` で確認するsystemd service unitを指定する。空文字列指定時は確認を省略する。 | `--ptp4l-service ptp4l.service` |
| `--pmc <command>` | 使用する `pmc` コマンドを指定する。 | `--pmc pmc` |
| `--pmc-socket <path>` | `pmc` に `-s` で渡すUDSを指定する。 | `--pmc-socket /var/run/ptp4l` |
| `--transport-specific <value>` | `pmc` の `-t` に渡す `transportSpecific` 値を指定する。 | `--transport-specific 1` |
| `--link-timeout <seconds>` | キャリア UPを待機する最大秒数を指定する。 | `--link-timeout 60` |
| `--port-registration-timeout <seconds>` | キャリア UP後に対象インターフェースが `PORT_PROPERTIES_NP` に現れるまでの最大待機秒数を指定する。 | `--port-registration-timeout 30` |
| `--pmc-timeout <seconds>` | 初回 `pmc` 応答を待機する最大秒数を指定する。 | `--pmc-timeout 60` |
| `--sync-timeout <seconds>` | ノード単位readiness成立を待機する最大秒数を指定する。 | `--sync-timeout 180` |
| `--command-timeout <seconds>` | 外部コマンド1回当たりの最大実行秒数を指定する。 | `--command-timeout 10` |
| `--poll-interval <seconds>` | 状態を再確認する間隔を秒単位で指定する。 | `--poll-interval 1` |
| `--max-fault-episodes <count>` | インターフェースごとに許容する独立した `FAULTY` episode数を指定する。 | `--max-fault-episodes 3` |
| `--stable-samples <count>` | node readiness成立に必要な連続成功サンプル数を指定する。 | `--stable-samples 3` |
| `--max-master-offset-ns <ns>` | `CLIENT` / `BOUNDARY_CLOCK` で許容する `master_offset` の絶対値上限をns単位で指定する。 | `--max-master-offset-ns 1000` |
| `--require-master-port` | `BOUNDARY_CLOCK` で1本以上のMASTERポートをreadiness条件として要求する。 | `--require-master-port` |
| `--skip-hw-timestamp-check` | `ethtool` およびPHCによるhardware timestamping capability確認を省略する。 | `--skip-hw-timestamp-check` |
| `--verbose` | DEBUGレベルの詳細ログを有効にする。 | `--verbose` |
| `--help` | コマンドの使用方法を表示して終了する。 | `ptp-wait-ready --help` |

`--expected-state` および `--port-identity` は単一PTPポートを前提とした設定であるためversion 2では使用しない。

### 4.4 設定ファイル仕様

#### 4.4.1 概要

`ptp-wait-ready` はYAML形式の設定ファイルを読み込む。

設定ファイルは `--config <path>` により明示的に指定する。`--config` 未指定時は設定ファイルを自動探索せず, コマンドライン指定値とプログラム組み込み既定値のみを使用する。

systemdから実行する場合は以下を明示指定する。

```text
/etc/ptp-wait-ready/ptp-wait-ready.yaml
```

設定値の優先順位は, コマンドライン指定値が最も優先され, コマンドラインから指定されなかった場合は, YAML設定ファイル中の設定値が使用され, どちらも設定されていない場合は, プログラム内に定義された規定値(プログラム組込み既定値)が使用される(下図参照)。

```mermaid
graph TD;
A[コマンドライン指定値] -- 優先 --> B[YAML設定ファイル設定値]
B -- 優先 --> C[プログラム組込み既定値]
```

`--verbose` は恒常的な運用設定ではなく実行時の診断指定であるため設定ファイルには記載しない。

#### 4.4.2 ファイル形式と配置

| 項目 | 仕様 |
|---|---|
| ファイル形式 | YAML |
| 文字コード | UTF-8 |
| YAMLドキュメント数 | 1ファイルにつき1ドキュメント。 |
| コメント | `#` によるYAMLコメントを許可する。 |
| YAMLアンカー/エイリアス | 許可する。ただし配布サンプルでは使用しない。 |
| Boolean表記 | `true` / `false` を使用する。 |
| 空ファイル | 不正として扱う。 |
| コメントのみのファイル | 不正として扱う。 |
| 未知キー | 不正として扱う。 |
| `null` | 原則不正。明示的に許可された項目のみ使用可能。 |
| systemd用設定配置 | `/etc/ptp-wait-ready/ptp-wait-ready.yaml` |
| サンプル配置 | `/usr/share/doc/ptp-wait-ready/examples/` |
| スキーマ配置 | ソースツリーでは `src/ptp_wait_ready/schema/ptp-wait-ready.schema.json` に配置し, インストール時には `ptp_wait_ready` のPythonモジュールと同じディレクトリ配下に配置する。 |

サンプルはnode roleごとに分けて配布する。

```text
/usr/share/doc/ptp-wait-ready/examples/grandmaster.yaml
/usr/share/doc/ptp-wait-ready/examples/client.yaml
/usr/share/doc/ptp-wait-ready/examples/boundary-clock.yaml
```

#### 4.4.3 YAMLキー仕様

設定形式version 2では `version`, `node_role`, `interfaces` を必須とする。

| YAMLキー | 型 | 必須/任意 | 既定値 | 対応CLIオプション | 意味 | 制約 |
|---|---|---|---|---|---|---|
| `version` | 整数 | 必須 | なし | なし | 設定ファイル形式のversion。 | `2` のみ |
| `node_role` | 文字列 | 必須 | なし | `--node-role` | ノード全体で期待するPTP上の役割。 | `GRANDMASTER`, `CLIENT`, `BOUNDARY_CLOCK` |
| `interfaces` | 文字列配列 | 必須 | なし | `--interface` | readiness評価に参加させるLinuxインターフェースの集合。 | 1要素以上, 空文字列および重複禁止 |
| `ptp4l.service` | 文字列または`null` | 任意 | `ptp4l.service` | `--ptp4l-service` | 稼働確認対象のsystemd service unit。 | `null` で確認省略。空文字列不正 |
| `pmc.command` | 文字列 | 任意 | `pmc` | `--pmc` | 実行する `pmc` コマンド。 | 空文字列不可 |
| `pmc.socket` | 文字列または`null` | 任意 | `null` | `--pmc-socket` | `pmc` に `-s` で渡すUDS。 | 文字列の場合は空文字列不可 |
| `pmc.transport_specific` | 整数 | 任意 | `1` | `--transport-specific` | `pmc` の `-t` に渡す値。 | 0以上15以下 |
| `readiness.stable_samples` | 整数 | 任意 | `3` | `--stable-samples` | node readiness成立に必要な連続成功サンプル数。 | 1以上 |
| `readiness.max_fault_episodes` | 整数 | 任意 | `3` | `--max-fault-episodes` | インターフェースごとの `FAULTY` episode許容数。 | 0以上 |
| `readiness.max_master_offset_ns` | 整数または`null` | 条件付き必須 | `null` | `--max-master-offset-ns` | `CLIENT` / `BOUNDARY_CLOCK` で許容する `master_offset` の絶対値上限。 | 0以上。最終node roleがCLIENTまたはBOUNDARY_CLOCKなら必須 |
| `readiness.require_master_port` | 真偽値 | 任意 | `false` | `--require-master-port` | BOUNDARY_CLOCKで1本以上のMASTERを要求する。 | BOUNDARY_CLOCKでのみ指定可能 |
| `timeout.link` | 数値 | 任意 | `30.0` | `--link-timeout` | キャリア UP待機秒数。 | 0より大きい |
| `timeout.port_registration` | 数値 | 任意 | `30.0` | `--port-registration-timeout` | キャリア UP後, `PORT_PROPERTIES_NP` に対象IFが現れるまでの待機秒数。 | 0より大きい |
| `timeout.pmc` | 数値 | 任意 | `30.0` | `--pmc-timeout` | 初回pmc応答待機秒数。 | 0より大きい |
| `timeout.sync` | 数値 | 任意 | `180.0` | `--sync-timeout` | node readiness全体の待機秒数。 | 0より大きい |
| `timeout.command` | 数値 | 任意 | `5.0` | `--command-timeout` | 外部コマンド1回のtimeout。 | 0より大きい |
| `poll_interval` | 数値 | 任意 | `1.0` | `--poll-interval` | ポーリング間隔。 | 0より大きい |
| `hardware_timestamp.check` | 真偽値 | 任意 | `true` | `--skip-hw-timestamp-check` | hardware timestampingおよびPHC確認を行うか。 | `false` はCLIのskip指定と同じ意味 |

#### 4.4.4 設定例

CLIENTの設定例を以下に示す。

```yaml
version: 2
node_role: CLIENT

interfaces:
  - tsnnic0
  - tsnnic1
  - tsnnic2
  - tsnnic3

readiness:
  stable_samples: 3
  max_fault_episodes: 3
  max_master_offset_ns: 1000
```

BOUNDARY_CLOCKの設定例を以下に示す。

```yaml
version: 2
node_role: BOUNDARY_CLOCK

interfaces:
  - tsnnic0
  - tsnnic1
  - tsnnic2
  - tsnnic3

readiness:
  stable_samples: 3
  max_fault_episodes: 3
  max_master_offset_ns: 1000
  require_master_port: true
```

GRANDMASTERの設定例を以下に示す。

```yaml
version: 2
node_role: GRANDMASTER

interfaces:
  - tsnnic0
  - tsnnic1
  - tsnnic2
  - tsnnic3

readiness:
  stable_samples: 3
  max_fault_episodes: 3
```

#### 4.4.5 スキーマ検証

YAML設定ファイルはPyYAMLで読み込み, JSON Schema Draft 7を用いて検証する。JSON Schemaの検証にはPythonの `jsonschema` ライブラリを使用する。

スキーマでは主に以下を検証する。

- `version` の存在と値
- `node_role` の列挙値
- `interfaces` の存在, 1要素以上, 重複禁止
- 未知キーの禁止
- 各キーの型
- 数値の下限および上限
- `null` を許可する項目
- 空文字列を許可しない項目

スキーマはJSON Schema Draft 7として定義し, プログラム起動時に `Draft7Validator.check_schema()` 相当の検査によってスキーマ自体の妥当性も確認する。

#### 4.4.6 YAML上のエラー位置表示

通常のYAML読込結果からは元YAMLの行番号および列番号が失われるため, PyYAMLのNodeに保持されるsource markを併用して設定項目とYAML上の位置の対応を保持する。

設定ファイルの構文エラーまたはスキーマ検証エラーを検出した場合は, 可能な限り設定ファイル名, 行番号, 列番号, 対象YAMLキー, エラー内容をメッセージへ出力する。

例:

```text
/etc/ptp-wait-ready/ptp-wait-ready.yaml:8:5: interfaces: duplicate interface name 'tsnnic1'
```

複数のスキーマ違反が存在する場合は最初の1件だけで終了せず, 検出したエラーをYAML上の位置順に列挙する。

#### 4.4.7 最終設定の意味検証

YAML設定ファイル単体のスキーマ検証後, CLI指定値をマージし, 最終的に採用される設定値について意味的な整合性を検証する。

代表的な検証条件は以下である。

- `interfaces` が1個以上存在し重複しないこと
- 最終node roleが `CLIENT` または `BOUNDARY_CLOCK` の場合は `max_master_offset_ns` が設定されていること
- `require_master_port` は `BOUNDARY_CLOCK` でのみ有効であること
- `ptp4l.service` が文字列の場合は空文字列ではないこと
- `pmc.command` が空文字列ではないこと
- 各timeoutおよび `poll_interval` が正の値であること
- `stable_samples` が1以上であること
- `max_fault_episodes` が0以上であること
- `transport_specific` が0以上15以下であること

`--verbose` 指定時はCLI・YAML・組み込み既定値を統合した最終設定値をDEBUGログへ出力する。ただし将来の機密情報追加を考慮し, YAMLデータ全体を無条件にそのまま出力しない。

設定ファイルの不存在, YAML構文不正, JSON Schema違反, 未対応 `version`, CLIマージ後の意味的不整合は `CONFIGURATION_ERROR` で終了する。インストールされたスキーマファイル自体が存在しない場合またはスキーマ自体が不正な場合は `INTERNAL_ERROR` で終了する。

### 4.5 readiness判定

readinessはFAILEDを除くAVAILABLEな監視対象PTPポート集合に対して評価する。TRANSITIONINGのインターフェースが1本以上存在する場合はreadiness未成立とする。

#### GRANDMASTER

以下をすべて満たすこと。

- `SLAVE` が0本であること。
- `MASTER` が1本以上であること。
- その他のAVAILABLEポートがすべて `PASSIVE` であること。

#### CLIENT

以下をすべて満たすこと。

- `SLAVE` がちょうど1本であること。
- `MASTER` が0本であること。
- その他のAVAILABLEポートがすべて `PASSIVE` であること。
- `TIME_STATUS_NP.master_offset` の絶対値が `max_master_offset_ns` 以下であること。

#### BOUNDARY_CLOCK

以下をすべて満たすこと。

- `SLAVE` がちょうど1本であること。
- その他のAVAILABLEポートがすべて `MASTER` または `PASSIVE` であること。
- `TIME_STATUS_NP.master_offset` の絶対値が `max_master_offset_ns` 以下であること。
- `require_master_port` が `true` の場合は `MASTER` が1本以上存在すること。

上記node role条件と必要な同期品質条件が `stable_samples` 回連続して成立した場合にreadiness成立とする。

### 4.6 状態別の扱い

| 状態・条件 | 分類/扱い | 利用者から見た動作 |
|---|---|---|
| `MASTER`, `SLAVE`, `PASSIVE` | `AVAILABLE` | node role条件へ含める。 |
| `INITIALIZING`, `LISTENING`, `UNCALIBRATED`, `PRE_MASTER` | `TRANSITIONING` | readiness未成立として待機する。 |
| 許容episode数以内の `FAULTY` | `TRANSITIONING` | linuxptpの自己復旧を待機する。 |
| `FAULTY` episode上限超過 | `FAILED` | ERRORを出力し当該IFをnode role判定から除外する。 |
| `DISABLED` | `FAILED` | ERRORを出力し当該IFをnode role判定から除外する。 |
| Linux上にNICが存在しない | `FAILED` | ERRORを出力し当該IFをnode role判定から除外する。 |
| キャリア DOWN | `TRANSITIONING` | link timeoutまでは待機し, timeout後はFAILEDとする。 |
| キャリア UPだが `PORT_PROPERTIES_NP` に未出現 | `TRANSITIONING` | port registration timeoutまでは待機し, timeout後はFAILEDとする。 |
| 設定外のPTPポート | 判定対象外 | 無視する。 |

FAILEDのインターフェースが存在すること自体はノード全体の異常終了条件ではない。残存するAVAILABLEなインターフェースでnode role条件を満たせる場合はreadiness成立を許容する。

### 4.7 終了ステータス

ノード単位readiness実行経路から返す終了ステータスを以下に示す。インターフェース単位の障害は直ちにノード全体の異常終了とせず, `FAILED` として除外した上で残存インターフェースによるreadiness評価を継続する。

| 終了コード | 名称 | 意味 | 運用者の対処 |
|---:|---|---|---|
| 0 | `SUCCESS` | node readinessが成立した。FAILEDのインターフェースが存在する場合でも, 残存インターフェースで条件が成立すれば0で終了する。 | 後続のノード起動処理を継続する。WARNINGまたはERRORが記録されている場合は冗長性低下の原因を確認する。 |
| 20 | `PTP4L_NOT_RUNNING` | 設定された `ptp4l` serviceがactiveではない。 | `systemctl status` および `journalctl` で起動失敗原因を確認する。 |
| 21 | `PMC_UNAVAILABLE` | `pmc` を実行できない, または規定時間内に `PORT_PROPERTIES_NP` を取得できない。 | `pmc` の導入状態, 権限, `ptp4l`, 管理socketを確認する。 |
| 22 | `PMC_OUTPUT_ERROR` | `PORT_PROPERTIES_NP` または `TIME_STATUS_NP` の応答を必要な形式で解析できない。 | `pmc` の実出力とlinuxptpの版数を確認する。 |
| 31 | `PTP_STATE_TIMEOUT` | 規定時間内にnode role条件が安定して成立しない, または全監視対象インターフェースがFAILEDとなった。 | 各インターフェースのERROR/WARNING, PTP profile, domain, 対向装置, PTPパケット到達性を確認する。 |
| 34 | `SYNC_QUALITY_TIMEOUT` | `CLIENT` または `BOUNDARY_CLOCK` でnode role条件は成立したが, 同期品質が規定時間内に成立しない。 | Grandmaster, ネットワーク品質, timestamping, PTP設定を確認する。 |
| 40 | `CONFIGURATION_ERROR` | `--config` で指定した設定ファイルの不存在, YAML構文不正, スキーマ違反, 未対応version, またはCLIマージ後の設定値不整合を検出した。 | エラーメッセージに表示されたファイル名, 行番号, 列番号, YAMLキーおよび設定内容を確認して修正する。 |
| 99 | `INTERNAL_ERROR` | 想定外の内部異常, またはインストールされた設定スキーマの欠落や破損を検出した。 | tracebackと実行条件を保存し, パッケージの再インストールまたはプログラム障害調査を行う。 |
| 130 | - | 利用者等によって処理が中断された。 | 意図した中断なら対処不要。意図しない場合はsignalの送信元を確認する。 |

### 4.8 ログ出力仕様

`ptp-wait-ready` は独自のログファイルを作成しない。

ログメッセージは標準エラー出力へ出力する。systemd serviceから実行した場合はsystemd-journaldが収集するため, `journalctl` コマンドで参照できる。本コマンド自身はログメッセージへ日時を付加しない。

通常時のログレベルはINFOとし, `--verbose` を指定した場合はDEBUGレベルのメッセージも出力する。

FAILEDへ初めて遷移したインターフェースについてERRORを1回だけ出力する。派生する同一障害を各pollで繰り返し出力せず, 最初にFAILEDへ遷移させた原因を保持する。

FAILED集合が変化して冗長性が低下した場合はWARNINGを1回出力する。同一FAILED集合のまま継続している場合は同じWARNINGを繰り返さない。

systemd unit名は `ptp-wait-ready.service` とする。以下のコマンドでログメッセージを参照できる。

```bash
journalctl -u ptp-wait-ready.service
```

現在のブートに限定する場合は以下のコマンドを実行する。

```bash
journalctl -u ptp-wait-ready.service -b
```

### 4.9 メッセージ一覧

| メッセージまたはメッセージ種別 | 意味 | 運用者の対処 |
|---|---|---|
| `Network interface exists: ...` | 初期検査で監視対象インターフェースの存在確認に成功した。 | 対処不要。 |
| `Hardware timestamping available: ...` | 初期検査でhardware timestamping capabilityとPHCの確認に成功した。 | 対処不要。 |
| `Waiting for pmc response: ...` | 起動直後等に `PORT_PROPERTIES_NP` を取得できないため, `pmc_timeout` の範囲内で再試行している。 | 短時間なら対処不要。継続する場合は `ptp4l` と管理socketを確認する。 |
| `pmc available: ports=...` | `PORT_PROPERTIES_NP` を取得でき, PTP管理通信が利用可能になった。 | 対処不要。 |
| `PTP interface ... is unavailable: network interface does not exist` | 初期検査で設定されたインターフェースが存在せずFAILEDとなった。 | 設定したインターフェース名, NIC, ドライバを確認する。 |
| `PTP interface ... is unavailable: hardware timestamping is unavailable` | hardware timestamping capabilityを満たさずFAILEDとなった。 | NIC capability, ドライバ, `ethtool -T` の出力を確認する。 |
| `PTP interface ... is unavailable: PTP Hardware Clock is unavailable` | PHCを利用できずFAILEDとなった。 | `ethtool -T` と `/dev/ptpN` を確認する。 |
| `PTP interface ... is unavailable: link timeout exceeded` | carrier DOWNが `link_timeout` を超えたためFAILEDとなった。 | ケーブル, 対向装置, PHY, NIC, リンク設定を確認する。 |
| `PTP interface ... is unavailable: PORT_PROPERTIES_NP registration timeout exceeded` | carrier UP後も対象インターフェースが `PORT_PROPERTIES_NP` に現れずFAILEDとなった。 | `ptp4l` 設定, 対象インターフェース指定, `pmc` 出力を確認する。 |
| `PTP interface ... is unavailable: FAULTY episode limit exceeded` | 独立した `FAULTY` episode数が `max_fault_episodes` を超えたためFAILEDとなった。 | `ptp4l` ログ, timestamping, Pdelay, リンク, 対向装置を調査する。 |
| `PTP interface ... is unavailable: PTP port is DISABLED` | PTPポートが `DISABLED` でありFAILEDとなった。 | `ptp4l` 設定と対象インターフェースを確認する。 |
| `Continuing PTP readiness evaluation with ... of ... configured interfaces` | 一部インターフェースがFAILEDとなったが, 残存インターフェースでreadiness評価を継続している。 | ノードは継続評価中である。併記されたERRORから故障NICの原因を確認する。 |
| `Temporary PORT_PROPERTIES_NP query failure: ...` | readiness監視中の `PORT_PROPERTIES_NP` 取得が一時的に失敗し, 次のpollで再試行する。 | 単発なら経過観察する。継続する場合は `ptp4l`, 管理socket, 権限を確認する。 |
| `Invalid pmc PORT_PROPERTIES_NP response: ...` | `PORT_PROPERTIES_NP` 応答を必要な形式で解釈できなかった。 | `pmc -u -b 0 -t 1 'GET PORT_PROPERTIES_NP'` の出力とlinuxptpの版数を確認する。 |
| `Temporary TIME_STATUS_NP query failure: ...` | `CLIENT` / `BOUNDARY_CLOCK` の同期品質確認で管理通信が一時的に失敗し, 次のpollで再試行する。 | 単発なら経過観察する。継続する場合は `ptp4l` と `pmc` の通信状態を確認する。 |
| `Invalid pmc TIME_STATUS_NP response: ...` | `TIME_STATUS_NP` に同期品質判定に必要な `master_offset` がない等, 応答を必要な形式で解釈できなかった。 | `pmc -u -b 0 -t 1 'GET TIME_STATUS_NP'` の出力とlinuxptpの版数を確認する。 |
| `Node synchronization sample OK: ...` | `CLIENT` / `BOUNDARY_CLOCK` の `master_offset` が許容範囲内である。`gmPresent` は診断情報でありreadiness必須条件ではない。 | 対処不要。 |
| `Node synchronization not ready: ...` | node role条件は成立しているが `master_offset` が許容範囲外である。 | 収束を待つ。継続する場合はGrandmaster, ネットワーク品質, timestampingを確認する。 |
| `Node readiness sample: ...` | 現在のnode role別ポート数, FAILED/TRANSITIONING数, stable samplesを示す。 | 通常は対処不要。値が収束しない場合は各インターフェース状態を確認する。 |
| `All configured PTP interfaces are unavailable` | 監視対象インターフェースがすべてFAILEDとなり, node role評価を継続できない。 | 直前の各インターフェースERRORを確認し, 故障原因を修正する。 |
| `Timed out waiting for node PTP readiness; ...` | `sync_timeout` までにnode readinessが規定回数連続して成立しなかった。 | node role別ポート状態, PTP profile/domain, 対向装置, 同期品質を確認する。 |
| `PTP ready: ...` | 最終的なnode readiness成立結果であり, role, AVAILABLE/FAILED数, MASTER/SLAVE/PASSIVE数を示す。同期roleでは `master_offset` も表示する。 | 後続処理を継続する。FAILEDが0以外の場合は冗長性低下を別途確認する。 |
| `PTP service is not active: ...` | 対象 `ptp4l` serviceがactiveではない。 | `systemctl status` と `journalctl -u` で原因を確認する。 |
| `pmc command not found: ...`, `pmc command failed: ...` | `pmc` 自体を利用できない。 | linuxptpの導入状態, PATH, 権限, `ptp4l`, 管理socketを確認する。 |
| `Command timed out after ...`, `Failed to execute ...` | 必要な外部コマンドを規定時間内に実行できない, または起動できない。 | 対象コマンドの存在, 実行権限, システム負荷を確認する。 |
| 設定ファイルが存在しないことを示すエラー | `--config` で明示された設定ファイルを読み込めない。 | 指定パス, ファイルの存在, 権限を確認する。 |
| YAML構文エラーを示すエラー | YAMLとして解釈できない記述がある。 | 表示されたファイル名, 行番号, 列番号を基にYAML構文を修正する。 |
| YAMLスキーマ検証エラーを示すエラー | 未知キー, 型不正, 値域違反等がある。 | 表示されたYAMLキー, 行番号, 列番号および内容を確認して修正する。 |
| 設定形式バージョン不一致を示すエラー | `version` が本コマンドでサポートする設定形式ではない。 | version 2形式へ更新する。 |
| 設定スキーマ読込/検証失敗を示すエラー | インストールされたJSON Schemaを利用できないか, スキーマ自体が不正である。 | パッケージの破損を疑い, 再インストールまたは管理者への連絡を行う。 |
| `Interrupted` | 処理が割り込みによって終了した。 | 意図した中断なら対処不要。 |
| `Runtime error: ...`, `Unexpected internal error: ...` | 実行中に想定外の内部異常が発生した。 | tracebackと再現条件を保存し, プログラム障害として調査する。 |
| `PTP readiness check finished` | readiness確認処理が終了したことを示すDEBUGメッセージである。 | 通常は対処不要。 |

## 5. systemd連携仕様

### 5.1 概要

RPM/DEBパッケージは `ptp-wait-ready` をノード起動シーケンスへ組み込むためのsystemd service unitを提供する。

unitファイル名は以下とする。

```text
ptp-wait-ready.service
```

パッケージのインストール時にはserviceを自動的にenableまたはstartしない。利用者がノード設定ファイルを作成した後, 明示的に有効化する。

### 5.2 unit仕様

serviceは一度readinessを確認して終了するため `Type=oneshot` とする。正常終了後も当該ブート中にreadiness確認済みであることをsystemd上で保持するため `RemainAfterExit=yes` とする。

基本形を以下に示す。

```ini
[Unit]
Description=Wait for node PTP readiness

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/usr/bin/ptp-wait-ready \
    --config /etc/ptp-wait-ready/ptp-wait-ready.yaml

[Install]
WantedBy=multi-user.target
```

`ptp4l.service` を `Requires=` や `After=` でunit側で固定的に設定しない。これは, 監視対象のservice名はYAML設定の `ptp4l.service` で指定できることから, 二重管理を避けるための仕様である。

### 5.3 設定ファイル

systemdから実行するノード単位設定ファイルは以下とする。

```text
/etc/ptp-wait-ready/ptp-wait-ready.yaml
```

本パッケージでは, 設定ファイルを自動生成しない。利用者は `/usr/share/doc/ptp-wait-ready/examples/` のnode role別サンプルを参考に設定ファイルを作成する。

例:

```bash
sudo install -d -m 0755 /etc/ptp-wait-ready
sudo cp \
    /usr/share/doc/ptp-wait-ready/examples/client.yaml \
    /etc/ptp-wait-ready/ptp-wait-ready.yaml
sudo vi /etc/ptp-wait-ready/ptp-wait-ready.yaml
```

設定ファイルは秘密情報を含むことを前提としないため, 典型的には `root:root`, mode `0644` で運用可能である。

### 5.4 有効化および起動

```bash
sudo systemctl enable ptp-wait-ready.service
sudo systemctl start ptp-wait-ready.service
```

有効化と同時に起動する場合は以下とする。

```bash
sudo systemctl enable --now ptp-wait-ready.service
```

### 5.5 状態確認

```bash
systemctl status ptp-wait-ready.service
```

readinessが正常に成立した場合, `RemainAfterExit=yes` によりserviceは `active (exited)` として保持される。

一部NICがFAILEDであっても残存NICでreadiness条件が成立した場合はコマンドが0で終了するためserviceは `active (exited)` となる。故障NICの情報はログで確認する。

ノード全体としてreadinessを成立できず `ptp-wait-ready` が非0で終了した場合, serviceはfailedとなる。

### 5.6 ログ確認

```bash
journalctl -u ptp-wait-ready.service
```

現在のブートに限定する場合は以下とする。

```bash
journalctl -u ptp-wait-ready.service -b
```

## 6. ソフトウェアおよびパッケージの版数

### 6.1 版数管理方針

本ソフトウェアの版数は, `configure.ac` の `AC_INIT` に指定した版数を正本とする。

RPMパッケージ, DEBパッケージ, Pythonモジュールおよび `make dist` で生成するソース配布アーカイブでは, この版数を本ソフトウェアの版数 (upstream version) として使用する。

版数の決定関係を以下に示す。

```mermaid
flowchart TD
    AC["configure.ac<br/>AC_INIT(...0.2.0...)"]

    DIST["ソース配布アーカイブ<br/>ptp-wait-ready-0.2.0.tar.gz"]
    CONFIG["_config.py<br/>PACKAGE_VERSION = 0.2.0"]
    RPM["RPMパッケージ<br/>Version: 0.2.0"]
    PYVER["Pythonモジュール<br/>__version__ = 0.2.0"]

    DEB["debian/changelog<br/>0.2.0-1"]
    CHECK["DEBパッケージ構築時<br/>upstream versionの一致を確認"]

    AC --> DIST
    AC --> CONFIG
    AC --> RPM
    CONFIG --> PYVER

    AC --> CHECK
    DEB --> CHECK
```

RPMパッケージ固有のリリース番号およびDEBパッケージ固有のDebian revisionは, 本ソフトウェアの版数とは分離して管理する。

### 6.2 RPMパッケージ

RPMパッケージの `Version` は, `configure.ac` の `AC_INIT` に指定した版数から決定する。

RPMパッケージ固有のリリース番号は `Release` として管理し, 本ソフトウェアの版数とは分離する。

例えば, 本ソフトウェアの版数が `0.2.0`, RPMパッケージのリリース番号が `1` の場合, RPMの版数情報は以下となる。

```text
Version: 0.2.0
Release: 1%{?dist}
```

この場合, `0.2.0` は `configure.ac` で管理し, `1` はRPMパッケージ固有のリリース番号として管理する。

RPMパッケージ構築時には, `configure.ac` から生成されたRPM specの `Version` と, `make dist` で生成したソース配布アーカイブの版数が一致することを確認する。不一致の場合は版数設定の誤りとしてパッケージ構築を中止する。

### 6.3 DEBパッケージ

本節では, DEBパッケージの版数の指定方法について述べる。

#### 6.3.1 DEBパッケージの版数仕様

DEBパッケージの版数は, `debian/changelog` に記載する。

DEBパッケージ版数のうち, Debian revisionを除いたupstream versionは, `configure.ac` の `AC_INIT` に指定した版数と一致しなければならない。

例えば, 以下の場合, `0.2.0` がupstream version, `-1` がDebian revisionである。

```text
configure.ac:
    0.2.0

debian/changelog:
    0.2.0-1
```

Debian revisionはDEBパッケージ固有の版数として管理し, `configure.ac` では管理しない。

DEBパッケージ構築時には, `debian/changelog` のupstream versionと `configure.ac` で定義した版数との一致を確認する。不一致の場合は版数設定の誤りとしてパッケージ構築を中止する。

#### 6.3.2 DEBパッケージ版数指定方式策定の背景

Debian系のパッケージ生成ツール (`dpkg-buildpackage`) は構築開始時のかなり早い段階で debian/changelog を読み込むため, configureによるパッケージ版数の自動同期処理を実施することは適切ではない。

これは, debian/changelog は単なる版数情報ファイルではなく, Debianのパッケージ処理に関する以下の情報を管理するメタデータとして扱われるためである。

- 版数
- Debian revision
- 変更履歴
- distribution (Debianリリース名等)
- urgency (更新重要度種別)
- 日時
- maintainer

上記背景から, Debianパッケージの版数情報を完全自動生成せず, 版数不一致を機械的に検出する処理を実施する仕様とした。

### 6.4 ソース配布アーカイブおよびPythonモジュール

`make dist` で生成するソース配布アーカイブの版数, およびPythonモジュールが公開する `__version__` は, `configure.ac` の `AC_INIT` に指定した版数から決定する。

例えば, `configure.ac` の版数が `0.2.0` の場合, 各版数は以下となる。

| 対象 | 版数または生成例 |
|---|---|
| `configure.ac` | `0.2.0` |
| ソース配布アーカイブ | `ptp-wait-ready-0.2.0.tar.gz` |
| Python `PACKAGE_VERSION` | `0.2.0` |
| Python `__version__` | `0.2.0` |
| RPM `Version` | `0.2.0` |
| RPM `Release` | RPMパッケージ側で管理 |
| DEB upstream version | `0.2.0` |
| DEB Debian revision | DEBパッケージ側で管理 (例: `-1`) |

## 7. 動作仕様

### 7.1 起動からreadiness成立まで

```mermaid
flowchart TD
    A[ptp-wait-ready 起動] --> B[設定されたinterfacesを確認]
    B --> C[各IFの存在・carrier・timestamping/PHCを確認]
    C --> D[利用不能IFはFAILEDとしてERROR報告]
    C --> E[起動途中IFはTRANSITIONINGとして待機]
    C --> F[利用可能IFについてpmc管理通信を確認]
    F --> G[GET PORT_PROPERTIES_NPを取得]
    G --> H[interface名で監視対象PTPポートを対応付け]
    H --> I{TRANSITIONINGが残っているか}
    I -- はい --> G
    I -- いいえ --> J[AVAILABLEポートでnode role条件を評価]
    J --> K{role条件成立か}
    K -- いいえ --> L{sync timeoutか}
    L -- いいえ --> G
    L -- はい --> X[ノードreadiness異常終了]
    K -- はい --> M{CLIENTまたはBOUNDARY_CLOCKか}
    M -- はい --> N[TIME_STATUS_NPを1回取得しmaster_offset確認]
    M -- いいえ --> O[node stable sample成立]
    N --> P{offset許容範囲内か}
    P -- いいえ --> G
    P -- はい --> O
    O --> Q{stable_samples回連続したか}
    Q -- いいえ --> G
    Q -- はい --> R[正常終了]
```

### 7.2 インターフェース状態の扱い

```mermaid
stateDiagram-v2
    [*] --> TRANSITIONING

    TRANSITIONING --> AVAILABLE: MASTER / SLAVE / PASSIVEを取得
    TRANSITIONING --> TRANSITIONING: INITIALIZING / LISTENING / UNCALIBRATED / PRE_MASTER
    TRANSITIONING --> TRANSITIONING: 許容範囲内のFAULTY recovery
    TRANSITIONING --> FAILED: link timeout
    TRANSITIONING --> FAILED: port registration timeout
    TRANSITIONING --> FAILED: FAULTY episode上限超過
    TRANSITIONING --> FAILED: DISABLED

    AVAILABLE --> TRANSITIONING: 一時的な状態遷移
    AVAILABLE --> FAILED: 継続障害

    FAILED --> [*]
```

FAILEDは当該インターフェースのreadiness評価からの除外を意味し, ノード全体の即時異常終了を意味しない。

### 7.3 FAULTYの扱い

FAULTY episodeはインターフェース単位で管理する。

```mermaid
flowchart TD
    A[対象IFでFAULTYを観測] --> B{新しいfault episodeか}
    B -- いいえ --> C[linuxptpの復旧を待機]
    B -- はい --> D[当該IFのfault episodeを加算]
    D --> E{許容回数を超えたか}
    E -- いいえ --> C
    E -- はい --> F[当該IFをFAILEDへ分類しERROR報告]
    C --> G{FAULTY以外へ遷移したか}
    G -- いいえ --> C
    G -- はい --> H[当該IFの状態監視を継続]
    F --> I[残存AVAILABLE IFでnode role条件を評価]
```

### 7.4 node role別readiness

1回のnode sampleは, TRANSITIONINGが存在せず, AVAILABLEなポート集合がnode role条件を満たし, 必要な同期品質条件も成立した場合に成功とする。

```mermaid
flowchart TD
    A[AVAILABLEポート集合] --> B{node_role}
    B -- GRANDMASTER --> C[SLAVE=0<br/>MASTER>=1<br/>その他PASSIVE]
    B -- CLIENT --> D[SLAVE=1<br/>MASTER=0<br/>その他PASSIVE]
    B -- BOUNDARY_CLOCK --> E[SLAVE=1<br/>その他MASTER/PASSIVE]
    E --> F{require_master_port}
    F -- true --> G[MASTER>=1を追加要求]
    F -- false --> H[MASTER本数を追加要求しない]
    D --> I[TIME_STATUS_NPでmaster_offset確認]
    G --> I
    H --> I
    C --> J[node sample成功]
    I --> J
    J --> K{stable_samples回連続}
    K -- はい --> L[readiness成立]
    K -- いいえ --> A
```

FAILEDなNICが存在していても, 残存AVAILABLEポートでnode role条件を満たす場合はnode sampleを成功として扱う。

## 8. 運用上の考え方

### 8.1 自然復旧を待つ状態

起動直後の以下の状態は, 原則としてTRANSITIONINGとして一定時間待機する。

- キャリア DOWN
- PHYのリンクネゴシエーション中
- キャリア UP後の `PORT_PROPERTIES_NP` 登録待ち
- `ptp4l` 起動直後の一時的な `FAULTY`
- `INITIALIZING`
- `LISTENING`
- `UNCALIBRATED`
- `PRE_MASTER`
- Pdelay相手の起動待ち
- Grandmasterまたは上流PTPノードの起動待ち
- 一時的なtimestamp取得失敗

これらは無期限には待たず, 各timeoutまたはfault episode上限によってFAILEDまたはノード全体の異常へ遷移する。

### 8.2 故障インターフェースの扱い

監視対象NICの一部が故障している場合, 当該NICをFAILEDとしてERRORレベルで報告する。

FAILEDなNICが存在すること自体はノードreadiness失敗条件としない。FAILEDを除くAVAILABLEなNIC集合でnode role条件を満たせる場合はreadiness成立を許容する。

例えばCLIENTで以下の状態はreadiness成立可能である。

```text
tsnnic0  SLAVE
tsnnic1  PASSIVE
tsnnic2  FAILED
tsnnic3  FAILED
```

上記の場合でも `master_offset` 条件およびstable sample条件を満たす必要がある。

一方, 故障したSLAVEポートの代わりとなるSLAVEが存在せず, 残存ポートがすべてPASSIVEの場合はCLIENT条件を満たさないためreadinessは成立しない。

### 8.3 ノード全体を異常終了とする条件

代表的なノード全体の異常条件は以下である。

- `ptp4l` または `pmc` が利用できずノード全体のPTP情報を取得できない。
- FAILEDを除外した結果, node role条件を成立可能なPTPポートが残らない。
- 規定時間内にTRANSITIONING状態が解消しない。
- 規定時間内にnode role条件が成立しない。
- `CLIENT` / `BOUNDARY_CLOCK` で同期品質が規定時間内に成立しない。
- 設定ファイルまたはコマンドライン設定が不正である。

設定外のPTPポートはreadiness判定へ含めない。

## 9. トラブルシューティング

本コマンドは, ノード起動時にPTPポートが一時的にFAULTY等の状態となる場合や, 複数の監視対象NICの一部が利用不能となる場合でも, ノード全体としてPTP readinessを安全に判定するために使用する。
本節では, PTP readinessに到達しなかった場合の確認事項について述べる。

### 9.1 PTPポート状態の確認手順

運用者は, PTPポート状態を確認する場合, pmcコマンドでPORT_PROPERTIES_NPを取得する。

**実行するコマンド**:
```console
sudo pmc -u -b 0 -t 1 'GET PORT_PROPERTIES_NP'
```

確認対象は, 設定ファイルの `interfaces` に指定した各Linuxインターフェース名に対応する `interface`, `portIdentity`, `portState`, `timestamping` である。本コマンドは `PORT_PROPERTIES_NP.interface` と設定されたLinuxインターフェース名を照合する。

**GRANDMASTERでの実行例**:
```bash
$ sudo pmc -u -b 0 -t 1 'GET PORT_PROPERTIES_NP'
sending: GET PORT_PROPERTIES_NP
        245ebe.fffe.920af2-1 seq 0 RESPONSE MANAGEMENT PORT_PROPERTIES_NP
                portIdentity            245ebe.fffe.920af2-1
                portState               MASTER
                timestamping            HARDWARE
                interface               tsnnic0
        245ebe.fffe.920af2-2 seq 0 RESPONSE MANAGEMENT PORT_PROPERTIES_NP
                portIdentity            245ebe.fffe.920af2-2
                portState               MASTER
                timestamping            HARDWARE
                interface               tsnnic1
```

上記の例では, インターフェース名 `tsnnic0`, `tsnnic1`それぞれで, `portState`が`MASTER`として取得できることが確認できる。

**CLIENTでの実行例**:
```bash
$ sudo pmc -u -b 0 -t 1 'GET PORT_PROPERTIES_NP'
sending: GET PORT_PROPERTIES_NP
        245ebe.fffe.92091a-1 seq 0 RESPONSE MANAGEMENT PORT_PROPERTIES_NP
                portIdentity            245ebe.fffe.92091a-1
                portState               PASSIVE
                timestamping            HARDWARE
                interface               tsnnic0
        245ebe.fffe.92091a-2 seq 0 RESPONSE MANAGEMENT PORT_PROPERTIES_NP
                portIdentity            245ebe.fffe.92091a-2
                portState               SLAVE
                timestamping            HARDWARE
                interface               tsnnic1
```

上記の例では, インターフェース名 `tsnnic0` の `portState` が `PASSIVE`, `tsnnic1`  `portState` が `SLAVE` として取得できることが確認できる。

### 9.2 監視対象NICのhardware timestamping機能とPHCの確認手順

監視対象NICのhardware timestamping機能とPHCを確認する場合, ethtoolコマンドを使用する。

**実行するコマンドの例**:
確認対象となるインターフェース名に応じて以下の`<インターフェース名>`を置き換えて実行する。
```console
ethtool -T <インターフェース名>
```

例えば, `tsnnic0` のhardware timestamping機能とPHCを確認する場合, 以下のコマンドを実行する:
```console
ethtool -T tsnnic0
```

**実行結果の例**:
```bash
$ ethtool -T tsnnic0
Time stamping parameters for tsnnic0:
Capabilities:
        hardware-transmit
        software-transmit
        hardware-receive
        software-receive
        software-system-clock
        hardware-raw-clock
PTP Hardware Clock: 1
Hardware Transmit Timestamp Modes:
        off
        on
Hardware Receive Filter Modes:
        none
        all
```

上記例では, インターフェース `tsnnic0` で `hardware-transmit`, `hardware-receive`, `hardware-raw-clock` がCapabilitiesに含まれ, `PTP Hardware Clock` にPHC番号が表示されることを確認している。

### 9.3 監視対象NICのリンク状態確認手順

監視対象NICのリンク状態を確認する場合, ipコマンドを使用する。

**実行するコマンドの例**:
確認対象となるインターフェース名に応じて以下の`<インターフェース名>`を置き換えて実行する。
```console
ip link show dev <インターフェース名>
```
例えば, `tsnnic0` のリンク状態を確認する場合, 以下のコマンドを実行する:
```console
ip link show dev tsnnic0
```

**実行結果の例**:
```bash
$ ip link show dev tsnnic0
4: tsnnic0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc taprio state UP mode DEFAULT group default qlen 1000
    link/ether 24:5e:be:92:0a:f2 brd ff:ff:ff:ff:ff:ff
```

正常時は, 対象NICに `UP` および `LOWER_UP` が表示され, `state UP` であることを確認する。

### 9.4 PTPサービスの稼働状態確認手順

PTPサービスの稼働状態を確認する場合, systemctlコマンドを使用する。

**実行するコマンド**:
```console
systemctl status ptp4l.service --no-pager
```

**GRANDMASTERでの実行例**:
```bash
$ systemctl status ptp4l.service --no-pager
● ptp4l.service - Precision Time Protocol (PTP) service
     Loaded: loaded (/etc/systemd/system/ptp4l.service; enabled; preset: disabled)
     Active: active (running) since Thu 2026-07-02 17:17:15 JST; 1 month 23 days ago
   Main PID: 1368 (ptp4l)
      Tasks: 1 (limit: 164809)
     Memory: 960.0K
        CPU: 1h 23min 46.259s
     CGroup: /system.slice/ptp4l.service
             └─1368 /usr/sbin/ptp4l -f /etc/ptp4l.conf

Aug 03 02:55:06 aist01-wkr01 ptp4l[1368]: [2713082.853] port 2 (tsnnic1): link down
Aug 03 02:55:06 aist01-wkr01 ptp4l[1368]: [2713082.853] port 2 (tsnnic1): GRAND_MASTER to FAULTY on FAULT_DETECTED (FT_UNSPECIFIED)
Aug 03 02:55:06 aist01-wkr01 ptp4l[1368]: [2713082.869] selected local clock 245ebe.fffe.920af2 as best master
Aug 03 02:55:06 aist01-wkr01 ptp4l[1368]: [2713082.869] port 1 (tsnnic0): assuming the grand master role
Aug 03 02:55:06 aist01-wkr01 ptp4l[1368]: [2713082.869] port 2 (tsnnic1): assuming the grand master role
Aug 03 02:55:09 aist01-wkr01 ptp4l[1368]: [2713086.313] port 2 (tsnnic1): link up
Aug 03 02:55:09 aist01-wkr01 ptp4l[1368]: [2713086.341] port 2 (tsnnic1): FAULTY to LISTENING on INIT_COMPLETE
Aug 03 02:55:25 aist01-wkr01 ptp4l[1368]: [2713101.576] port 2 (tsnnic1): LISTENING to MASTER on ANNOUNCE_RECEIPT_TIMEOUT_EXPIRES
Aug 03 02:55:25 aist01-wkr01 ptp4l[1368]: [2713101.576] port 1 (tsnnic0): assuming the grand master role
Aug 03 02:55:25 aist01-wkr01 ptp4l[1368]: [2713101.576] port 2 (tsnnic1): assuming the grand master role
```

**CLIENTでの実行例**:
```bash
$ systemctl status ptp4l.service --no-pager
● ptp4l.service - Precision Time Protocol (PTP) service
     Loaded: loaded (/etc/systemd/system/ptp4l.service; enabled; preset: disabled)
     Active: active (running) since Thu 2026-07-02 18:05:46 JST; 1 month 22 days ago
   Main PID: 1366 (ptp4l)
      Tasks: 1 (limit: 164809)
     Memory: 968.0K
        CPU: 1h 34min 33.779s
     CGroup: /system.slice/ptp4l.service
             └─1366 /usr/sbin/ptp4l -f /etc/ptp4l.conf

Aug 25 04:01:41 aist01-wkr02 ptp4l[1366]: [4614964.774] rms    9 max   27 freq  -1007 +/-  14 delay    42 +/-   1
Aug 25 04:02:45 aist01-wkr02 ptp4l[1366]: [4615028.801] rms    9 max   29 freq  -1008 +/-  13 delay    41 +/-   1
Aug 25 04:03:49 aist01-wkr02 ptp4l[1366]: [4615092.829] rms    9 max   28 freq  -1008 +/-  14 delay    42 +/-   1
Aug 25 04:04:53 aist01-wkr02 ptp4l[1366]: [4615156.859] rms    9 max   32 freq  -1008 +/-  13 delay    41 +/-   0
Aug 25 04:05:57 aist01-wkr02 ptp4l[1366]: [4615220.891] rms    9 max   26 freq  -1006 +/-  13 delay    42 +/-   1
Aug 25 04:07:01 aist01-wkr02 ptp4l[1366]: [4615284.921] rms    8 max   25 freq  -1005 +/-  12 delay    41 +/-   1
Aug 25 04:08:05 aist01-wkr02 ptp4l[1366]: [4615348.948] rms    9 max   31 freq  -1004 +/-  13 delay    41 +/-   1
Aug 25 04:09:09 aist01-wkr02 ptp4l[1366]: [4615412.974] rms   10 max   32 freq  -1005 +/-  15 delay    41 +/-   1
Aug 25 04:10:13 aist01-wkr02 ptp4l[1366]: [4615477.006] rms   10 max   42 freq  -1005 +/-  16 delay    42 +/-   1
Aug 25 04:11:17 aist01-wkr02 ptp4l[1366]: [4615541.045] rms   10 max   39 freq  -1069 +/-  15 delay    42 +/-   1
```

`ptp4l.service` が `active (running)` であり, `/usr/sbin/ptp4l -f /etc/ptp4l.conf` として動作していることを確認している。

### 9.5 PTP同期品質の確認手順

CLIENTおよびBOUNDARY_CLOCKでは, PTPポート構成がnode role条件を満たした後, pmcコマンドでTIME_STATUS_NPを取得して同期品質を確認する。

**実行するコマンド**:
```console
sudo pmc -u -b 0 -t 1 'GET TIME_STATUS_NP'
```

**CLIENTでの実行例**:
```bash
$ sudo pmc -u -b 0 -t 1 'GET TIME_STATUS_NP'
sending: GET TIME_STATUS_NP
        245ebe.fffe.92091a-0 seq 0 RESPONSE MANAGEMENT TIME_STATUS_NP
                master_offset              -2
                ingress_time               1787598873173544797
                cumulativeScaledRateOffset +0.000000005
                scaledLastGmPhaseChange    0
                gmTimeBaseIndicator        0
                lastGmPhaseChange          0x0000'0000000000000000.0000
                gmPresent                  true
                gmIdentity                 245ebe.fffe.920af2
```

`master_offset` が所定のオフセット以下に収まっていることを確認する。

### 9.6 復旧操作

本コマンドの待機処理でreadinessが成立せず, NICまたはlinuxptpの状態に継続的な異常がある場合は, 運用者が原因を確認した上で対象NICおよびPTPサービスの復旧操作を実施する。

暫定的な復旧操作として対象NICのリンク状態を再設定し, `ptp4l` および `phc2sys` を再起動することでFAULTY状態を解消する。

```console
sudo ip link set tsnnic0 down
sudo ip link set tsnnic0 up
sudo systemctl restart ptp4l
sudo systemctl restart phc2sys
```

この操作はreadinessの通常判定手順ではなく, 障害原因を確認した後に実施する復旧操作である。

## 10. 留意事項

本節では, 本ツールの動作に関する留意事項について述べる。

### 10.1 起動途中の状態

ノード起動直後に `INITIALIZING`, `LISTENING`, `PRE_MASTER`, `UNCALIBRATED`, または許容回数以内の `FAULTY` を検出した場合, 本コマンドは対象NICをTRANSITIONINGとして扱い, 直ちにノード全体を異常終了させない。

carrier DOWNまたはPORT_PROPERTIES_NPへの未登録についても, 規定時間内はTRANSITIONINGとして待機する。規定時間を超えて利用可能にならない場合は, 対象NICをFAILEDとして扱う。

TRANSITIONINGのNICが1本以上存在する間は, 他のNICだけでnode role条件を満たしていてもreadiness成立とは判定しない。

### 10.2 NIC故障時の扱い

監視対象NICの一部が利用不能と確定した場合, 本コマンドは対象NICがFAILEDへ最初に遷移した時点でERRORレベルのログを1回出力する。同じ障害を各監視周期で繰り返し出力しないことで, 最初に検出した障害原因と後続事象を区別できるようにする。

ログ出力例を以下に示す。

```text
ERROR: PTP interface tsnnic2 is unavailable: link timeout exceeded
```

FAILEDとなったNICは, そのコマンド実行中はreadiness判定対象から除外する。残存する利用可能なNICでnode role条件を満たせる場合, ノード全体のreadiness評価を継続する。

FAILEDとなるNICが増加して利用可能なNIC構成が変化した場合, 本コマンドは冗長性低下をWARNINGレベルで通知する。同じFAILED集合についてWARNINGを各監視周期で繰り返し出力しない。

```text
WARNING: Continuing PTP readiness evaluation with 3 of 4 configured interfaces
```

CLIENTでPASSIVEとして動作していたNICがFAILEDとなった場合でも, 残存する利用可能なNICについてSLAVEがちょうど1本, MASTERが0本, その他がPASSIVEという条件と同期品質条件を満たす場合はreadiness成立が可能である。

SLAVEとして動作していたNICがFAILEDとなった場合は, 残存NICのBMCAによる状態遷移を待機する。別の利用可能なNICがSLAVEへ遷移し, node role条件と同期品質条件が規定回数連続して成立した場合はreadiness成立と判定する。

すべての監視対象NICがFAILEDとなった場合は, その実行中にreadiness成立へ到達する可能性がないため, sync timeoutの満了を待たずに異常終了する。

### 10.3 FAULTY発生時の扱い

FAULTYは直ちにNIC故障と同一視せず, インターフェース単位でFAULTY episodeを管理する。同一の連続したFAULTYは1 episodeとして数える。

FAULTYが許容範囲内である間はTRANSITIONINGとして自然復旧を待機する。FAULTY episode数が `max_fault_episodes` を超えた場合は, そのNICをFAILEDとして扱い, 残存NICでnode role条件を再評価する。

GRANDMASTERでは, `tsnnic1` のリンク断に伴って `GRAND_MASTER to FAULTY` が記録された後, リンク復旧により `FAULTY to LISTENING`, その後 `LISTENING to MASTER` へ遷移した事例を確認している。この事例からも, FAULTYを検出した時点で直ちにNICを恒久的な故障と判断せず, 規定範囲内では状態遷移を監視する必要がある。

NICがFAILEDへ遷移した観測周期では, 次の監視周期まで余分に待機せず, 同じ周期ですでに取得した残存NICの観測結果を使用してnode roleを再評価する。ただし, FAILED集合または利用可能なNICの `(interface, portState)` 構成が変化した場合はstable samplesをリセットし, 新しい構成について規定回数連続したreadiness成立を確認する。

## 11. 本ツール作成契機となったトラブル事例について

本節では, 本ツール作成契機となったトラブル事例について述べる。

#### 11.1 現象

Worker NodeのOSを再起動すると, TSN NICのPortStateがFAULTYになることがあります。

参考) pmcコマンドにより状態を確認した結果:
```bash
$ sudo pmc -u -b 0 -t 1 'GET PORT_DATA_SET'
sending: GET PORT_DATA_SET

        245ebe.fffe.88ab57-2 seq 0 RESPONSE MANAGEMENT PORT_DATA_SET
                portIdentity            245ebe.fffe.88ab57-2
                portState               FAULTY
                logMinDelayReqInterval  0
                peerMeanPathDelay       0
                logAnnounceInterval     0
                announceReceiptTimeout  15
                logSyncInterval         -3
                delayMechanism          2
                logMinPdelayReqInterval 0
                versionNumber           2
```

#### 11.2 条件

- Kubernetesのワーカーノードを起動した場合

#### 11.3 原因概要

ノード起動処理時のTSNNICの状態, ptp4lサービスの状態, PTP時刻同期状態の確認手順に誤りがありました。

#### 11.4 対処概要

ノード起動処理時のTSNNICの状態, ptp4lサービスの状態, PTP時刻同期状態の確認手順を修正します。


暫定対処として, TSNNICのIFを以下のコマンドにより再起動し, 再起動後TSNNICのPortStateのFAULTY状態が解消することを確認しています。

```bash
sudo ip link set tsnnic0 down
sudo ip link set tsnnic0 up
sudo systemctl restart ptp4l
sudo systemctl restart phc2sys
```

## 12. 参考資料

### 12.1 公式ドキュメント

1. linuxptp `ptp4l(8)`: [ptp4l manual page](https://github.com/richardcochran/linuxptp/blob/master/ptp4l.8)
2. linuxptp `PORT_PROPERTIES_NP`: [linuxptp tlv.h](https://github.com/richardcochran/linuxptp/blob/master/tlv.h)
3. linuxptp PTP管理通信: [linuxptp pmc.c](https://github.com/richardcochran/linuxptp/blob/master/pmc.c)
4. linuxptp PTP管理通信処理: [linuxptp pmc_agent.c](https://github.com/richardcochran/linuxptp/blob/master/pmc_agent.c)
5. linuxptp P2P Transparent Clock: [linuxptp p2p_tc.c](https://github.com/richardcochran/linuxptp/blob/master/p2p_tc.c)
6. linuxptp `ptp4l` implementation: [linuxptp ptp4l.c](https://github.com/richardcochran/linuxptp/blob/master/ptp4l.c)
7. RHEL 9 RPM systemd scriptlet macros: [Red Hat Enterprise Linux 9 Packaging and distributing software - Scriptlets Macros](https://docs.redhat.com/ja/documentation/red_hat_enterprise_linux/9/html/packaging_and_distributing_software/scriptlets-macros_epoch-scriplets-and-triggers)
