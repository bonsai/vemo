# map.md

## 目的
本ドキュメントは、
**tree.md（責務構造） × flow.md（時間軸） × stack.md（技術選定）** を対応づけ、

- いま触っているのは「どの責務」か
- それは「いつ」動き
- 「どの技術」で支えられているか

を一望できる **設計マップ** を提供する。

教育用途では「迷子にならない地図」、
実装用途では「壊してはいけない接続図」を目的とする。

---

## 全体対応マップ（俯瞰）

### 責務×時間×技術 マーメイド図

```mermaid
flowchart LR
    Mic[Microphone]
    Input[Input
(sounddevice)]
    Detect[Detection
(webrtcvad)]
    Buffer[Buffering
(numpy)]
    Proc[Processing
(faster-whisper)]
    Store[Storage
(Markdown)]

    Orch[Orchestration
(asyncio/threading)]
    Obs[Observability
(loguru)]

    Mic --> Input
    Input --> Detect
    Detect --> Buffer
    Buffer --> Proc
    Proc --> Store

    Orch -. controls .-> Input
    Orch -. controls .-> Detect
    Orch -. controls .-> Buffer
    Orch -. controls .-> Proc
    Orch -. controls .-> Store

    Input -. logs .-> Obs
    Detect -. logs .-> Obs
    Proc -. logs .-> Obs
    Store -. logs .-> Obs
```

**読み方**
- 実線：データの流れ（音→文字→記憶）
- 破線：制御・観測（UXを止めないための裏側）

---

## 全体対応マップ（俯瞰）

| 責務（tree） | フェーズ（flow） | 主な技術（stack） | 役割の要点 |
|---|---|---|---|
| Input | 常時 | sounddevice / pyaudio | 音を受け取るだけ。意味を持たせない |
| Detection | Listening | webrtcvad | 発話の開始と終了を見つける |
| Buffering | Listening → Processing | numpy | 一時保持。失敗しても捨てられる |
| Processing | Processing | faster-whisper / whisper.cpp | 重たい処理を裏で行う |
| Storage | Finalize | pathlib / Markdown | 人が読める形で残す |
| Orchestration | 全体 | asyncio / threading | 流れを止めない |
| Observability | 全体 | loguru | 見せずに記録する |
| Deployment | 起動前/後 | PyInstaller / CI | 存在し続ける |

---

## フェーズ別 詳細マッピング

### 1. Idle（待機）

- 関与コンポーネント
  - Input
  - Orchestration
  - Observability

- 技術
  - sounddevice
  - asyncio event loop

- 教育的ポイント
  - 何も起きていない時間が最も長い
  - 無駄な処理をしない設計

---

### 2. Listening（発話検知）

- 関与コンポーネント
  - Input
  - Detection
  - Buffering

- 技術
  - sounddevice callback
  - webrtcvad
  - numpy ring buffer

- 教育的ポイント
  - 「録音していない」のに音を見ている
  - 境界判定がUXを決める

---

### 3. Processing（裏処理）

- 関与コンポーネント
  - Processing
  - Orchestration

- 技術
  - faster-whisper
  - ThreadPoolExecutor

- 教育的ポイント
  - 非同期は速度ではなく分離のため
  - 次の発話を絶対に止めない

---

### 4. Finalize（保存）

- 関与コンポーネント
  - Storage
  - Observability

- 技術
  - pathlib
  - Markdown

- 教育的ポイント
  - 保存形式は未来の自分への配慮

---

## よくある破壊ポイント（教育用注意）

- Detection で文字処理を始める
- Processing 内でファイルI/Oを同期実行
- Orchestration が各処理の中身を知りすぎる
- Observability を UI に昇格させてしまう

---

## Mermaid図 詳細解説（教育用）

このマーメイド図は、単なる処理フローではなく、
**UXを壊さないための責務分離そのもの**を可視化している。

---

### 1. データの流れ（実線）

**Mic → Input → Detection → Buffering → Processing → Storage**

これは「人間の思考が外部化される最短経路」を表す。

- Mic
  - 現実世界。人間側の行為
- Input
  - 音を意味づけせず数値として受け取る
- Detection
  - 意味ではなく「変化」を検知する
- Buffering
  - 失われないように一時的に抱える
- Processing
  - AIが関与する唯一の重たい領域
- Storage
  - 人間が後から読める形で固定化

重要なのは、**この流れに制御ロジックを混ぜないこと**。

---

### 2. 制御の流れ（破線）

**Orchestration → 各コンポーネント**

Orchestration は司令塔だが、
中身を理解してはいけない。

- 役割は「いつ」「どこで」動かすかのみ
- 処理内容には立ち入らない

これにより、
- ASRが遅れても
- 保存が一瞬失敗しても

**Input / Detection が止まらない**構造が保たれる。

---

### 3. 観測の流れ（破線）

**各コンポーネント → Observability**

ログはUXのためではなく、
**設計者のため**に存在する。

- ユーザー通知は一切しない
- 失敗は裏で静かに残す

これにより、
「失敗しても信頼を失わない」設計が成立する。

---

## よくある誤解（教育用注意）

- Orchestration にビジネスロジックを入れる
- Processing の中で状態管理を始める
- Observability をダッシュボード化する

これらはすべて、
**不可視UXを破壊する典型例**である。

---

## Colab で exe ビルドへ進むための視点

この設計図群（tree / flow / stack / map）は、
そのまま **Colab 上での実装・ビルド工程**に接続できる。

### なぜ Colab なのか

- ローカル環境差分を排除
- GPU / CPU を選ばない検証
- 教育用途で再現性が高い

---

### Colab 実装時の対応関係

- tree.md → Python モジュール分割方針
- flow.md → 非同期・スレッド設計
- stack.md → ライブラリ選定
- map.md → 接続テスト観点

---

### exe ビルドまでの大まかな流れ（予告）

1. Colab で最小構成プロトタイプ作成
2. tree 構造に沿ってファイル分割
3. ローカル実行テスト
4. PyInstaller 用 spec 作成
5. Windows 向け exe ビルド

※ 実装時も、この map.md が
「壊していないか」のチェックリストになる。

---

## 教育的まとめ

このマップは、
**実装を始める前に完成している設計図**である。

コードは後からでも書ける。
しかし、

- どこでAIを使い
- どこで使わず
- どこで人間に委ねるか

を決めるのは今しかできない。

この図を理解できた時点で、
exe はすでに半分できている。

この map.md は、
**「いま自分は何を作っているのか」**を
常に確認するためのチェックポイントである。

tree が構造を、
flow が時間を、
stack が現実解を与える。

3つが同時に見えていれば、
実装は自然に正しい方向へ進む。

