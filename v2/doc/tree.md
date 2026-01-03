# tree.md

## 目的
本ドキュメントは、完全自動音声メモアプリを構成する**コンポーネントを役割ごとに整理**し、
設計・実装・教育のいずれの視点からも
「いま何を触っているのか」が即座に分かる構造を示す。

コード構造ではなく、**責務構造（Role-based Tree）**を主軸にする。

---

## 全体構成（責務ツリー）

System
├─ Input（外界から入ってくるもの）
├─ Detection（意味のある変化を見つける）
├─ Buffering（失われないように一時保持）
├─ Processing（重たい処理を裏で行う）
├─ Storage（記憶として定着させる）
├─ Orchestration（流れを止めない制御）
├─ Observability（見えないが把握はできる）
└─ Deployment（存在させ続ける）

---

## Input｜音を受け取る責務

- MicrophoneStream
  - OSマイクデバイス接続
  - 常時ストリーム取得
  - 録音はしない（あくまで観測）

- VolumeMonitor
  - RMS / dB 計算
  - 音量の時間変化を検出

**責務の境界**
- 音の意味は考えない
- ただ受け取り、数値にするだけ

---

## Detection｜発話を見つける責務

- VoiceActivityDetector
  - 無音 / 発話 判定
  - 持続時間による確定

- SpeechBoundary
  - 発話開始・終了イベント生成

**責務の境界**
- 文字化しない
- 保存もしない

---

## Buffering｜記憶前の一時保持

- AudioBuffer
  - メモリ上のリングバッファ
  - 発話単位で切り出し

- SegmentAssembler
  - チャンク結合
  - ASR向け整形

**責務の境界**
- 永続化しない
- 失敗しても破棄可能

---

## Processing｜重たい処理を裏で行う

- ASRWorker
  - 音声 → テキスト変換
  - 非同期実行

- TextNormalizer
  - フィラー除去
  - 軽量整形

**責務の境界**
- UXをブロックしない
- 遅延は許容、停止は不可

---

## Storage｜記憶として定着させる

- MemoWriter
  - 日付単位ファイル追記
  - タイムスタンプ付与

- FileOrganizer
  - フォルダ管理
  - 将来の同期前提

**責務の境界**
- 人が読める形式を守る

---

## Orchestration｜流れを止めない制御

- StateController
  - Idle / Listening / Processing

- TaskDispatcher
  - スレッド・非同期制御

**責務の境界**
- 個別処理に立ち入らない

---

## Observability｜見えないが把握できる

- Logger
  - 失敗のみ記録
  - ユーザー通知なし

- Metrics (optional)
  - 遅延・処理時間

**責務の境界**
- 見せない
- しかし残す

---

## Deployment｜存在させ続ける

- Launcher
  - OS起動時自動開始

- Packager
  - 単一バイナリ化

- CI Pipeline
  - 自動ビルド・配布

**責務の境界**
- 使わせない
- ただ、居る

---

## 教育的まとめ

このツリーは、
「ファイル構成」ではなく
**責務の分離を学ぶための地図**である。

どの言語で実装しても、
この役割分担が守られていれば、
プロダクトの思想は壊れない。

