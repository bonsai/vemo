# Voice Memo - 音声メモアプリ開発履歴

リアルタイム音声認識による高機能音声メモアプリケーションの開発プロジェクト

## 🎯 プロジェクト概要

Whisper AIを使用した高精度な音声認識機能を持つ音声メモアプリケーション。
デスクトップ版からWeb版まで、様々な形態で実装。

## 📁 バージョン構成

### V6 - 完全機能デスクトップ版
- **ファイル**: `V6/vemo.py`
- **特徴**: 
  - Tkinter GUI
  - リアルタイム音声検出
  - 複数モデル対応 (small/medium/large)
  - 多言語サポート
  - スマートフォン風UI
- **状態**: ✅ 完成・動作確認済み

### V7 - 日本語対応クリーンバージョン
- **ファイル**: `V7/vm7.py`
- **特徴**:
  - 日本語フォント対応
  - English/日本語切り替え
  - プロダクション向けクリーンコード
  - ファイルのみログ出力
- **状態**: ✅ 完成・動作確認済み

### V8 - Web版
- **ファイル**: `V8_web/`
- **特徴**:
  - Flask + WebSocket
  - HTML/CSS/JavaScript フロントエンド
  - WebRTC音声入力
  - レスポンシブデザイン
  - Large-v2専用設定
- **状態**: ✅ 完成・動作確認済み

### V9 - LLM統合版 (開発中)
- **ファイル**: `V9/llm.vm9.html`
- **特徴**:
  - LLM連携機能
  - 音声→テキスト→AI処理
- **状態**: 🚧 開発中

## 🚀 クイックスタート

### デスクトップ版 (V7推奨)
```bash
cd V7
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
python vm7.py
```

### Web版 (V8)
```bash
cd V8_web
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
python run.py
# ブラウザで http://localhost:5000
```

## 📊 機能比較

| 機能 | V6 | V7 | V8 | V9 |
|------|----|----|----|----|
| 音声認識 | ✅ | ✅ | ✅ | 🚧 |
| リアルタイム処理 | ✅ | ✅ | ✅ | 🚧 |
| 多言語対応 | ✅ | ✅ | ✅ | 🚧 |
| Web UI | ❌ | ❌ | ✅ | ✅ |
| モバイル対応 | ❌ | ❌ | ✅ | ✅ |
| LLM連携 | ❌ | ❌ | ❌ | 🚧 |
| 日本語UI | 部分的 | ✅ | ✅ | 🚧 |

## 🛠️ 技術スタック

### 共通
- **音声認識**: Faster-Whisper
- **音声検出**: WebRTC VAD
- **言語**: Python 3.10+

### デスクトップ版 (V6/V7)
- **GUI**: Tkinter
- **音声入力**: SoundDevice
- **データ処理**: NumPy

### Web版 (V8)
- **バックエンド**: Flask + SocketIO
- **フロントエンド**: HTML5 + CSS3 + JavaScript
- **音声入力**: WebRTC getUserMedia
- **通信**: WebSocket

## 📝 開発ログ

### 2026-01-03
- ✅ V6完成: フル機能デスクトップ版
- ✅ V7完成: 日本語対応クリーンバージョン
- ✅ V8完成: Web版実装
- ✅ Large-v2専用設定対応
- 🚧 V9開始: LLM統合検討

## 🎯 今後の予定

- [ ] V9: LLM統合機能完成
- [ ] モバイルアプリ版検討
- [ ] クラウド連携機能
- [ ] 音声コマンド機能

## 📄 ライセンス

MIT License

## 🤝 コントリビューション

プルリクエスト歓迎！

---

**Repository**: https://github.com/bonsai/vemo.git