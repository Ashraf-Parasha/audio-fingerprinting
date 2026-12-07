# How does Shazam recognise a song?

**A miniature Shazam (Wang's 2003 algorithm): spectral fingerprints, a hash table and a vote on time offsets.**
Signal processing · Fourier transform · hashing · probability · Python, NumPy, SciPy, Manim

![Peak constellation of a snippet](figures/constellation.png)

📄 [PDF report (8 pages)](shazam_report.pdf) · 🎬 [Explainer video (about 6 min)](shazam_explainer_video.mp4) · 🇫🇷 [French version of this project](https://github.com/Ashraf-Parasha/shazam-reconnaissance)

## Research question

Play a few seconds of a track to a phone and it returns the title, even from a database of tens of millions of songs.
**What mechanism makes this possible, and how many seconds are enough?**

## One-line answer

With a **3-second** snippet, the correct track is found in **210 trials out of 210** (96% with 1 second), and the start time
of the snippet is recovered to within **11 ms** (median). The secret: shared fingerprints must **all be shifted by the same
time**. This vote makes the gap between the correct track and the others grow with snippet length (×87 at 5 s), whereas
without the vote it levels off at ×9.

## Data

7 royalty-free tracks (8.4 min) from the example files of the librosa library (Free Music Archive, Freesound, ccMixter,
Musopen), under CC BY, CC BY-NC or public-domain licences. Detailed attributions in [audio/LICENSES.txt](audio/LICENSES.txt).

## Method

1. **Spectrogram**: sliding-window Fourier transform (93 ms window, 46 ms hop, 11,025 Hz).
2. **Constellation**: only local energy maxima are kept, 141 peaks for 3 s of music.
3. **Fingerprints**: each peak is paired with its next 10 neighbours; fingerprint = (f₁, f₂, Δt), stored in a hash table.
4. **Recognition**: for each shared fingerprint, the offset t_track − t_snippet is recorded. The correct track is the one in
   which a single offset receives the most votes.
5. **Validation**: the winning offset must recover the actual start time of the snippet. Control: the same search without the vote.

![Offset histogram](figures/offsets.png)

## Results

1,260 searches (210 per length), snippets drawn at random from the 7 tracks.

| Snippet length | Correct answers (vote) | Without vote | Margin (vote) | Margin (no vote) |
|---|---|---|---|---|
| 0.5 s | 91.9% | 86.7% | ×8 | ×4 |
| 1 s | 95.7% | 92.4% | ×17 | ×6 |
| 2 s | 99.5% | 98.1% | ×40 | ×8 |
| **3 s** | **100%** | 99.5% | ×57 | ×9 |
| 5 s | 100% | 100% | ×87 | ×9 |

![Recognition rate as a function of snippet length](figures/results.png)

## Limitations

- Clean snippets, with no noise or microphone: the study focuses on the mechanism, not on robustness.
- Small library (7 tracks); the margin is the indicator that extrapolates best to a large database.
- Hand-tuned parameters; no invariance to tempo or pitch.

## Reproduce

```bash
pip install -r requirements.txt
python shazam.py          # index + 1,260 searches (about 4 s), writes results.json
python figures.py         # figures/ and animation data
python figures_report.py  # report figures (figures_report/)
```

Video (optional, Manim):

```bash
manim -r 1920,1080 --fps 30 -o shazam_explainer_video scene_explainer.py ShazamExplication                  # English
VIDEO_LANG=fr manim -r 1920,1080 --fps 30 -o shazam_explainer_video_fr scene_explainer.py ShazamExplication  # French
```

Video soundtrack: the snippet heard is "Vibe Ace" by Kevin MacLeod (CC BY 3.0). The background music is a chord pad
**synthesised by [soundtrack.py](soundtrack.py)**, with no external source.

Report: `cd report && pdflatex report.tex` (shared style `report-ash.sty`).

## Repository structure

| File | Role |
|---|---|
| `shazam.py` | Spectrogram, constellation, fingerprints, index, search and evaluation |
| `figures.py`, `figures_report.py` | README and report figures |
| `scene_explainer.py`, `soundtrack.py` | Manim explainer video and its synthesised soundtrack |
| `audio/` | The 7 tracks and their licences |
| `shazam_report.pdf`, `report/` | 8-page report and its LaTeX source |

## Reference

A. Wang (2003), *An Industrial-Strength Audio Search Algorithm*, ISMIR.

---

Bilal Ashraf · Master's Degree in Mathematical Engineering, Université Côte d'Azur
