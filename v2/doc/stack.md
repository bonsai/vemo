stack.md
完全自動音声メモアプリ 技術スタック提案
目的
Flow.docx で定義された「ユーザー操作ゼロ・不可視パイプライン」を実現するための技術スタックを提案する。
プラットフォームは Windows / macOS / Linux のクロスプラットフォーム対応を前提とする。
コア要件振り返り

バックグラウンド常駐（UIなし）
マイク音量監視（録音なし）
発話検知 → メモリ録音 → 無音検知で確定
非同期で音声認識（ASR）→ 軽量テキスト整形 → 日付単位ファイルに追記保存
失敗はログのみ、ユーザー通知なし
次の発話をブロックしない並列処理

推奨技術スタック
言語

Python 3.11+
理由：音声処理・ASRライブラリが豊富、クロスプラットフォーム、起動・常駐が簡単

常駐化・自動起動

Windows: Task Scheduler + pyinstaller で exe 化（起動時に --hidden）
macOS: Launch Agent (plist) + pyinstaller で app 化
Linux: systemd user service
共通：単一スクリプトで実装し、OSに応じてランチャー設定

音声入力・音量監視・録音

pyaudio (PortAudio ラッパー)
またはよりモダンな sounddevice
理由：低レイテンシでマイクストリーム取得可能、コールバックでRMS計算のみ可能（録音せず音量監視）
録音バッファ：numpy array でメモリ保持（ファイル書き込みなし）

発話検知（VAD: Voice Activity Detection）

webrtcvad (WebRTC の VAD ライブラリ)
理由：軽量・高精度・オフライン、厳密な無音/発話判定が可能
閾値A/B + 持続時間判定を簡単に実装できる

音声認識（ASR）

whisper.cpp (C++ ポート) + Python バインディング
または faster-whisper (CTranslate2 ベース)
推奨モデル：tiny または base（ローカル実行で数秒遅延）
理由：
完全オフライン（プライバシー重視）
高精度（日本語対応良好）
GPU 対応可（CUDA / Metal）
OpenAI Whisper API は避ける（オフライン要件）


テキスト整形（軽量）

自前正規表現ルール
フィラー除去：正規表現で「えー」「あのー」「えっと」等削除/置換
句読点補正：whisper の timestamp 利用 or 簡易モデル
必要に応じて ja_sentence_segmenter などの軽量ライブラリ


永続保存

標準ライブラリ pathlib + datetime
保存形式：Markdown ファイル（日付単位）
例：memos/2025-12-31.md
追記形式：with open(..., 'a', encoding='utf-8')
内容例：text### 10:31
AIと教育の評価軸は、テスト以外にもあるはず


ログ

loguru
理由：シンプルでファイルローテーション対応、レベル制御容易

非同期・並列処理

asyncio + threading 混合
音量監視・録音：メインスレッド（ブロックしないコールバック）
ASR・保存：ThreadPoolExecutor または asyncio.to_thread で別スレッド実行
次の発話検知を絶対にブロックしない


配布・ビルド

PyInstaller または Nuitka
単一実行ファイル化（whisper モデル同梱可）

代替案（検討用）



































項目代替1代替2コメントASROpenAI Whisper APIVoskAPIはオフライン不可、Voskは軽量だが精度やや劣るVAD自前RMS閾値のみSilero VADWebRTCが最も安定言語Rust (rust-vad + whisper)GoPythonが最も開発速度・ライブラリ豊富保存形式SQLiteJSONLMarkdownが人間可読性最高
最終推奨構成まとめ

Python + sounddevice + webrtcvad + faster-whisper + loguru + asyncio/threading
完全オフライン・ローカル実行
UIゼロ・バックグラウンド常駐
Flow.docx の状態遷移を忠実に実装可能

このスタックで、設計の本質である「思考が自然に外部化される不可視なパイプライン」を最もスムーズに実現できる。