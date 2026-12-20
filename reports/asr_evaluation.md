# ASR zero-shot evaluation

## casablanca

whisper.cpp Q5_1, cold start per clip

| Model | Clips | WER | CER | P95 seconds | RTF |
| --- | ---: | ---: | ---: | ---: | ---: |
| whisper-tiny | 24 | 0.958 | 0.527 | 17.101 | 1.366 |
| whisper-base | 24 | 0.876 | 0.460 | 28.618 | 2.926 |

Stable hash by spoken reference script. Bracketed non-speech events are excluded. Arabic language prompt fixed for all Egyptian clips.

## gigaspeechbench

whisper.cpp Q5_1, cold start per clip

| Model | Clips | WER | CER | P95 seconds | RTF |
| --- | ---: | ---: | ---: | ---: | ---: |
| whisper-tiny | 12 | 1.000 | 0.623 | 13.369 | 0.918 |
| whisper-base | 12 | 0.937 | 0.605 | 9.960 | 0.906 |

Stable hash by spoken reference script. Arabic language prompt fixed for all Egyptian clips.

Results are desktop pilot measurements from a bounded sample. A larger, independently reviewed language and noise evaluation remains necessary.
