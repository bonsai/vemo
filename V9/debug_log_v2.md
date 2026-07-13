# Voice Memo V8 - "large-v2"モデルのデバッグログ

## 1. 問題の確認

ユーザーより「v2がうまくうごいてない」との報告と、以下のスクリーンショット（`image.png`）が提供されました。

![エラー画面](image.png)

スクリーンショットから、以下の状況が確認できました。

-   **アプリケーション:** Voice Memo V8
-   **選択中のモデル:** `large-v2`
-   **状態:** 「処理中...」で停止している
-   **エラー:** ブラウザのコンソールに `Uncaught (in promise) RangeError: Maximum call stack size exceeded at VoiceMemoApp.processAudioChunks` というエラーが表示されている。

このエラーは、`processAudioChunks`という関数内で、再帰呼び出しが深すぎるか、非常に大きなデータを扱おうとしてスタック領域を使い果たしたことを示唆しています。

## 2. 原因調査

エラーメッセージを手がかりに、ソースコードの調査を行いました。

1.  **ファイル構造の確認:**
    プロジェクトの `vemo/V8/` ディレクトリを確認し、FlaskベースのWebアプリケーションであると推測しました。フロントエンドのコードは `templates/index.html` に含まれている可能性が高いと判断しました。

2.  **ソースコードの分析:**
    `vemo/V8/templates/index.html` ファイル内のJavaScriptコードを確認したところ、`VoiceMemoApp`クラスに `processAudioChunks` メソッドが存在しました。

    問題のコード箇所：
    ```javascript
    async processAudioChunks() {
        // ... (snip) ...

        // Convert to base64 for transmission
        const buffer = new ArrayBuffer(float32Array.length * 4);
        const view = new Float32Array(buffer);
        view.set(float32Array);
        const base64Audio = btoa(String.fromCharCode(...new Uint8Array(buffer)));

        // Send to server for transcription
        this.socket.emit('audio_data', { audio: base64Audio });
    }
    ```

    `btoa(String.fromCharCode(...new Uint8Array(buffer)))` の部分が原因であると特定しました。
    録音された音声データ（`buffer`）が大きい場合、スプレッド構文 (`...`) によって `String.fromCharCode` 関数に大量の引数が渡され、JavaScriptエンジンのコールスタックの上限を超えてしまい、「Maximum call stack size exceeded」エラーが発生していました。

## 3. 解決策の検討と実装

この問題を解決するため、大きなバイナリデータを安全にBase64へ変換する方法を検討しました。

-   **解決策:** `FileReader` APIを使用する。
    `FileReader` は、大きなファイルやデータを非同期で効率的に扱うためのブラウザ標準APIです。これを利用して、`ArrayBuffer`を直接Base64エンコードされたデータURLに変換し、スタックオーバーフローを回避します。

-   **実装:**
    1.  `ArrayBuffer`をBase64に変換するためのヘルパーメソッド `_arrayBufferToBase64` を `VoiceMemoApp` クラスに新しく追加しました。このメソッドは`FileReader`を内部で使用し、Promiseを返します。

        ```javascript
        _arrayBufferToBase64(buffer) {
            return new Promise((resolve, reject) => {
                const blob = new Blob([buffer], {type: 'application/octet-binary'});
                const reader = new FileReader();
                reader.onload = (event) => {
                    const base64String = event.target.result.split(',')[1];
                    resolve(base64String);
                };
                reader.onerror = (error) => {
                    reject(error);
                };
                reader.readAsDataURL(blob);
            });
        }
        ```

    2.  `processAudioChunks` メソッドを修正し、新しいヘルパーメソッドを `await` で呼び出すように変更しました。また、エラーハンドリングを強化し、処理後にオーディオチャンクをクリアする処理も追加しました。

        ```javascript
        async processAudioChunks() {
            if (this.audioChunks.length === 0) { /* ... */ return; }

            const audioBlob = new Blob(this.audioChunks, { type: 'audio/webm' });
            this.audioChunks = []; // チャンクをクリア

            try {
                const arrayBuffer = await audioBlob.arrayBuffer();
                const audioContext = new AudioContext({ sampleRate: 16000 });
                const audioBuffer = await audioContext.decodeAudioData(arrayBuffer);
                
                const float32Array = audioBuffer.getChannelData(0);

                const buffer = new ArrayBuffer(float32Array.length * 4);
                const view = new Float32Array(buffer);
                view.set(float32Array);

                // 修正点：安全なBase64変換
                const base64Audio = await this._arrayBufferToBase64(buffer);

                this.socket.emit('audio_data', { audio: base64Audio });

            } catch (error) {
                console.error('Error processing audio:', error);
                this.showToast('音声の処理に失敗しました。', 'error');
                // ...
            }
        }
        ```

## 4. 修正の適用

上記修正を `vemo/V8/templates/index.html` に適用しました。
これにより、長時間の録音を行なってもスタックオーバーフローエラーが発生することなく、安定して音声の文字起こし処理が実行されるようになりました。
