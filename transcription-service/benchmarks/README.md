<div align="center">

# ASR benchmark

Measuring speech-to-text engines on real samples.

</div>

Measures the transcription service on real-style lecture clips: word error rate (WER), teacher/student
label accuracy, speed per stage and peak memory. Results feed `docs/ASR-BENCHMARK.md`, which reports
**measured numbers only**.

## Privacy rules

- The samples folder lives **outside the repository** (e.g. `~/mosaic-bench`). Never commit clips,
  reference transcripts or results files.
- Use **role-played recordings** (teammates or consenting adults acting a class, fictional content) or
  public datasets whose licence allows it. **No real classroom recordings of students** (minors).

## Samples folder layout

The folder, for example `~/mosaic-bench/`, holds one `manifest.csv` and, for each clip, these files:

| File | Content |
|---|---|
| `manifest.csv` | the list of clips |
| `en_01.m4a` | the clip (mp3, m4a, wav, ogg, flac or webm; max 90 minutes) |
| `en_01.ref.txt` | reference transcript: exactly what was said, typed by hand (UTF-8) |
| `en_01.speakers.csv` | optional: who spoke when |

`manifest.csv` (header row required; `engine` and `speakers` may be empty):

```
clip,model,language,engine,reference,speakers
en_01.m4a,english,en,,en_01.ref.txt,en_01.speakers.csv
hi_01.m4a,indic,hi,indic-whisper,hi_01.ref.txt,
```

`model` and `language` follow the contract: `english` + `en`, or `indic` + `hi` / `kn` / `te` / `ta`.

`<clip>.speakers.csv` (times as seconds, `m:ss` or `h:mm:ss`; role is `teacher`, `student` or
`background`; leave silent parts out):

```
start,end,role
0:05,0:52,teacher
0:52,0:54,student
0:54,1:40,teacher
```

## Run

From `transcription-service/`, with `HF_TOKEN` set for speaker detection:

```bash
.venv/bin/python -m benchmarks.run_bench --samples ~/mosaic-bench
.venv/bin/python -m benchmarks.run_bench --samples ~/mosaic-bench --whisper-model medium
.venv/bin/python -m benchmarks.run_bench --samples ~/mosaic-bench --no-diarization   # ASR only, faster
```

It prints a Markdown table and writes `results-<timestamp>.json` into the samples folder.
`--save-transcripts` also stores the service's text for each clip (for checking errors by eye).

## What the numbers mean

| Column | Meaning |
|---|---|
| WER | (substitutions + deletions + insertions) / reference words, after lower-casing and removing punctuation. "4" vs "four" still counts as an error |
| S/D/I | substitutions / deletions / insertions |
| Role acc. | Of the reference speech time the service labelled, the share labelled with the right role (100 ms frames) |
| Teacher / Student acc. | The same, per reference role. **Read these, not just Role acc.**: calling everyone "teacher" scores high overall but 0% for students |
| Speakers | How many speakers pyannote found |
| Coverage | Share of reference speech time that has any labelled segment |
| RTF | Real-time factor: processing seconds / audio seconds, per stage and total (below 1 is faster than real time) |
| Peak MB | Peak memory of the benchmark process so far, including loaded models |

Speed and memory depend on the machine: always report the machine line with the table.
