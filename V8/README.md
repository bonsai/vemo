# Voice Memo V8 - Web版

HTMLとJavaScriptで作られたモダンなWeb版音声メモアプリです。

## 🌟 特徴

### 🎨 モダンなWebUI
- **レスポンシブデザイン**: スマートフォン・タブレット・PC対応
- **リアルタイム音声可視化**: 音量に応じて動的に変化するドット
- **スムーズアニメーション**: CSS3とJavaScriptによる滑らかな動作
- **日本語フォント対応**: Noto Sans JPで美しい日本語表示

### 🎙️ 高度な音声処理
- **WebRTC音声入力**: ブラウザネイティブの高品質音声取得
- **リアルタイム音声検出**: 自動録音開始・停止
- **Whisper AI**: 高精度な音声認識
- **多言語対応**: 日本語・英語の切り替え

### 🔄 リアルタイム通信
- **WebSocket**: サーバーとのリアルタイム双方向通信
- **即座の文字起こし**: 音声処理完了と同時にUI更新
- **接続状態表示**: サーバー接続状況をリアルタイム表示

## 🚀 セットアップ

### 1. 仮想環境作成
```bash
cd WIN/huusen/src/huusenPY/V8_web
python -m venv venv
```

### 2. 依存関係インストール
```bash
# Windows
.\venv\Scripts\activate
pip install -r requirements.txt

# macOS/Linux
source venv/bin/activate
pip install -r requirements.txt
```

### 3. アプリケーション起動
```bash
python run.py
```

### 4. ブラウザでアクセス
```
http://localhost:5000
```

## 📱 使い方

### 基本操作
1. **マイク許可**: 初回アクセス時にマイクへのアクセスを許可
2. **自動録音**: 音声を検出すると自動で録音開始
3. **文字起こし**: 無音状態が続くと自動で文字起こし実行
4. **結果表示**: リアルタイムで文字起こし結果をカード表示

### コントロール
- **🗑️ すべて削除**: 全ての録音と文字起こしを削除
- **🌐 言語切替**: 日本語 ↔ English
- **🔄 SWAP**: small ↔ medium モデル切り替え
- **📋 コピー**: 各文字起こし結果をクリップボードにコピー

## 🏗️ アーキテクチャ

### フロントエンド (HTML/CSS/JavaScript)
```
📁 templates/
└── index.html          # メインUI (HTML + CSS + JavaScript)
    ├── WebRTC Audio     # ブラウザ音声入力
    ├── Socket.IO Client # リアルタイム通信
    ├── Voice Detection  # 音声活動検出
    └── UI Animations    # スムーズなアニメーション
```

### バックエンド (Python Flask)
```
📁 V8_web/
├── app.py              # Flask + SocketIO サーバー
├── WebVoiceEngine      # 音声処理エンジン
├── Whisper AI          # 音声認識
└── File Management     # 録音・文字起こしファイル管理
```

### 通信フロー
```
Browser → WebRTC → JavaScript → Socket.IO → Flask → Whisper → Response
   ↑                                                              ↓
   ←─────────────── Real-time UI Update ←─────────────────────────┘
```

## 🎯 技術スタック

### フロントエンド
- **HTML5**: セマンティックマークアップ
- **CSS3**: Flexbox, Grid, Animations, Gradients
- **JavaScript ES6+**: Async/Await, Classes, Modules
- **WebRTC**: getUserMedia, MediaRecorder
- **Socket.IO**: リアルタイム双方向通信
- **Web Audio API**: 音声解析・可視化

### バックエンド
- **Flask**: 軽量Webフレームワーク
- **Flask-SocketIO**: WebSocket対応
- **Faster-Whisper**: 高速音声認識
- **WebRTC VAD**: 音声活動検出
- **NumPy**: 音声データ処理

## 🔧 カスタマイズ

### UI テーマ変更
```css
/* templates/index.html の <style> セクション */
:root {
    --primary-gradient: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    --card-background: rgba(255, 255, 255, 0.95);
    --text-color: #495057;
}
```

### 音声検出感度調整
```javascript
// templates/index.html の JavaScript セクション
if (average > 30) { // この値を調整 (10-100)
    // 録音開始
}
```

### モデル追加・変更
```python
# app.py の WebVoiceEngine クラス
def swap_model(self):
    models = ["small", "medium", "large"]  # tiny, base も追加可能
    current_index = models.index(self.model_size)
    self.model_size = models[(current_index + 1) % len(models)]
    # ...
```

### モデル比較表
| モデル | サイズ | 速度 | 精度 | 推奨用途 |
|--------|--------|------|------|----------|
| small  | ~244MB | 高速 | 良好 | リアルタイム用途 |
| medium | ~769MB | 中速 | 高精度 | バランス重視 |
| large  | ~1550MB | 低速 | 最高精度 | 品質最優先 |

## 📊 パフォーマンス

### 推奨環境
- **CPU**: 2コア以上
- **RAM**: 4GB以上
- **ブラウザ**: Chrome 80+, Firefox 75+, Safari 13+
- **ネットワーク**: ローカル環境推奨

### 最適化ポイント
- **モデルサイズ**: small (244MB) vs medium (769MB)
- **音声品質**: 16kHz, モノラル
- **リアルタイム処理**: WebSocket + 非同期処理

## 🔒 セキュリティ

### プライバシー保護
- **ローカル処理**: 音声データはローカルサーバーで処理
- **一時保存**: 必要最小限のファイル保存
- **HTTPS対応**: 本番環境では HTTPS 必須

### CORS設定
```python
# app.py
socketio = SocketIO(app, cors_allowed_origins="*")  # 本番では制限推奨
```

## 🚀 本番デプロイ

### Docker対応
```dockerfile
FROM python:3.10-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["python", "run.py"]
```

### HTTPS設定
```python
# app.py
if __name__ == '__main__':
    socketio.run(app, 
                debug=False, 
                host='0.0.0.0', 
                port=5000,
                ssl_context='adhoc')  # HTTPS有効化
```

## 🎉 まとめ

Voice Memo V8 Web版は、最新のWeb技術を活用した高機能な音声メモアプリです：

- ✅ **モダンUI**: レスポンシブ・アニメーション対応
- ✅ **高精度AI**: Whisper音声認識
- ✅ **リアルタイム**: WebSocket通信
- ✅ **クロスプラットフォーム**: ブラウザがあれば動作
- ✅ **日本語対応**: 完全な日本語サポート

デスクトップアプリ（V7）とWeb版（V8）の両方が利用可能になりました！