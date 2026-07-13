# Vemo V9 Development Tasks

This document outlines the tasks for developing Vemo V9 based on user requirements.

## Current To-Do List

- [x] Create vemo/V9/data directory.
- [x] Modify app.py to render ui.html instead of index.html.
- [x] Modify app.py: Implement VAD to cut silence from .wav files before saving.
- [x] Modify app.py: Update data storage logic to save .wav and .json files in vemo/V9/data.
- [x] Modify app.py: Update get_recent_transactions to read from .json files in vemo/V9/data.
- [x] Modify app.py: Update clear_all_recordings to remove .wav and .json files in vemo/V9/data.
- [x] Modify app.py: Implement saving STT content to vemo/V9/data/transcripts.txt (new entries at top, separated by two newlines).
- [x] Modify vemo.html (formerly index.html): Update title from "Voice Memo V8" to "Vemo V9".
- [x] Modify vemo.html: Adjust UI to reflect reading from transcripts.txt if necessary (loadTransactions, addTransactionCard).
- [x] 時間を表示する (Display time)
    - [x] アイドルタイム (Idle time)
    - [x] 録音タイム (Recording time)
    - [x] EST処理予想タイム (Estimated STT processing time)



すべて英語化する

