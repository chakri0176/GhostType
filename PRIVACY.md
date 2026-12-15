# GhostType privacy

- **Audio** is captured from your microphone only while you hold the hotkey (plus a 0.3 s
  pre-roll), processed in memory on your computer, and discarded. It is never saved or uploaded.
- **Transcription** runs locally with faster-whisper. No cloud speech service is used.
- **Network use:** only to download the speech model from Hugging Face the first time.
  Set `"offline_only": true` in `config.json` afterwards to forbid even that.
- **Ask mode (optional):** if you use it, the *text* of your spoken question is sent to the AI provider you
  configured (Anthropic or OpenAI) and their answer comes back. Audio is never sent. Dictation without
  the trigger phrase never contacts any AI provider. Your API key is stored in `config.json` in plain text.
- **No telemetry, analytics or crash reporting** is sent anywhere.
- **Logs** (`%APPDATA%\GhostType\logs`, rotating, max ~4 MB) record events and errors but **not
  what you said** unless you set `"log_transcripts": true`.
- **Clipboard:** to paste, GhostType briefly places the transcript on the clipboard, then restores
  your previous *text* clipboard contents (images/files on the clipboard are not preserved).
- **Keyboard:** it listens for global key events only to detect the hotkey; keystrokes are not recorded.
