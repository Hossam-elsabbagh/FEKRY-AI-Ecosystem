# FEKRY voice pilot

Run from the repository root in the existing Python environment with FFmpeg and FFprobe on PATH. The pilot also uses openpyxl, Matplotlib, NumPy and SciPy. The local ASR runner and weights use the same Whisper.cpp Q5_1 versions as the existing ASR evaluation.

```powershell
.venv/Scripts/python.exe -m scripts.voice_pilot
```

Use `--ffmpeg` and `--ffprobe` for explicit executable paths. Use `--prepare-only` to skip model inference. Use `--speaker Speaker_002` after collecting the next batch. Keep each speaker's reports and metadata exports in a distinct run root if retaining multiple copies of the reports.

Keep the data, workbook, predictions, dashboard, and checkpoints under the ignored pilot directory. The WAVs are mono 16 kHz signed 16-bit PCM and do not receive denoising or trimming. File order is a natural filename sort. An ID assigned by this sort conveys no verified prompt association. The renaming manifest traces the result to its original path and checksum.

The workbook keeps expected prompts, independently checked references, and model predictions in separate columns. Use the recording ID hyperlink to listen. Enter the reference in `actual_transcript` and set `transcript_review_status` to `VERIFIED` only after listening. Reruns preserve review entries for matching source paths and hashes. The folder-derived wake labels need listening review, and the current repository does not include a trained wake detector. Score only verified references.

The intent baseline uses its existing confidence threshold and slot checks for dry-run routing. A single speaker yields no speaker-independent performance estimate. No external tools or connectors are invoked.
