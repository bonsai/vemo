# debug.ipynb（単一ノートブック設計）

目的：
00〜08 に分かれていた検証ノートブックを **1つの ipynb** に統合し、
セル単位で段階的に実行・停止・観察できるようにする。
教育用途を前提に「壊しながら理解できる」構成とする。

---

## Cell 0 : Setup / Environment Check
**対応元**: 00_setup.ipynb

内容:
- Python バージョン確認
- OS 判定（Win / macOS / Linux）
- 依存ライブラリ import テスト（sounddevice / webrtcvad / whisper 等）

### DEBUG POINTS
- ❌ import 失敗 → 以降のセルは全てスキップ
- ✅ ここで GPU / Metal / CUDA の有無を print で確認

---

## Cell 1 : Input Stub（音量監視の仮想化）
**対応元**: 01_input.ipynb

内容:
- 実マイクは使わず、疑似音量値を生成
- 時系列で「無音 → 発話 → 無音」を再現

### DEBUG POINTS
- 実マイク未接続でも進められる
- 音量グラフを print / plot して視覚確認

---

## Cell 2 : VAD 判定ロジック検証
**対応元**: 02_detection.ipynb

内容:
- webrtcvad or 疑似 VAD 判定
- 発話開始 / 終了イベントの検出

### DEBUG POINTS
- ❗ 無音が続いた場合に「確定」へ遷移するか
- ❗ ノイズだけの入力を発話と誤検知しないか

---

## Cell 3 : Buffering 設計検証
**対応元**: 03_buffering.ipynb

内容:
- メモリ上に音声チャンクを蓄積
- 発話単位でバッファを切り出す

### DEBUG POINTS
- バッファが解放されず肥大化しないか
- 発話途中で次の検知をブロックしていないか

---

## Cell 4 : ASR 単体検証（スタブ可）
**対応元**: 04_processing.ipynb

内容:
- whisper / faster-whisper の単体実行
- 失敗時はダミーテキストを返す

### DEBUG POINTS
- ❗ ASR が遅くても次の発話検知が止まらないか
- ❗ モデル未ロード時の例外処理

---

## Cell 5 : Storage 検証
**対応元**: 05_storage.ipynb

内容:
- 日付単位 Markdown ファイルへ追記
- タイムスタンプ付与

### DEBUG POINTS
- ファイルロックが起きないか
- 同時書き込み時に内容が壊れないか

---

## Cell 6 : Orchestration（非同期制御）
**対応元**: 06_orchestration.ipynb

内容:
- asyncio + thread の役割分離
- 検知 / 処理 / 保存を並列化

### DEBUG POINTS
- ❗ await の位置ミスで全体が停止しないか
- ❗ 例外がメインループを殺していないか

---

## Cell 7 : Minimal Integration
**対応元**: 07_integration.ipynb

内容:
- 疑似入力 → 検知 → ASR → 保存 の最小パイプライン

### DEBUG POINTS
- ログだけ出て UI が一切出ないこと
- 失敗してもプロセスが生き続けること

---

## Cell 8 : Build Preparation
**対応元**: 08_build.ipynb

内容:
- entrypoint 明示
- PyInstaller / Nuitka 用設定確認
- モデルファイルの配置戦略

### DEBUG POINTS
- 相対パス問題
- exe 実行時にカレントディレクトリ依存していないか

---

## 教育的メッセージ
このノートブックは「完成品を作るため」ではなく、
**不可視なアプリがどう壊れ、どう直るかを体感するための設計図**である。

セルを1つずつ止め、壊し、観察せよ。
それがそのまま exe の安定性になる。

