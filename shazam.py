"""
How does Shazam recognise a song?  A miniature Shazam in ~100 lines.

1. spectrogram (short-time Fourier transform)
2. constellation: the energy peaks of the spectrogram
3. fingerprints: pairs of peaks (f1, f2, dt), indexed in a hash table
4. recognition: shared fingerprints AND the same time offset

Usage: python shazam.py   (reads audio/*.ogg, writes results.json)
"""
import glob, json, os
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly, stft
from scipy.ndimage import maximum_filter

SR, NFFT, HOP = 11025, 1024, 512        # 93 ms per window, 46 ms between two columns
FAN, DT_MAX = 10, 64                     # each peak is paired with its next 10 neighbours (< 3 s)


def load(path):
    x, sr = sf.read(path, always_2d=True)
    return resample_poly(x.mean(axis=1), SR, sr)          # mono, 11,025 Hz


def spectrogram(x):
    _, _, Z = stft(x, nperseg=NFFT, noverlap=NFFT - HOP, boundary=None)
    return 20 * np.log10(np.abs(Z) + 1e-10)               # in dB: (frequency, time)


def constellation(S, size=(20, 10)):          # neighbourhood: 215 Hz x 0.46 s
    """Peaks = local maxima clearly above the mean level."""
    local_max = maximum_filter(S, size=size) == S
    peaks = local_max & (S > S.mean() + 10)
    f, t = np.nonzero(peaks)
    order = np.argsort(t)
    return f[order], t[order]                            # sorted in time


def fingerprints(f, t):
    """Each peak (anchor) is paired with the next FAN peaks: hash = (f1, f2, dt)."""
    out = []
    for i in range(len(t)):
        for j in range(i + 1, min(i + 1 + FAN, len(t))):
            dt = t[j] - t[i]
            if 0 < dt <= DT_MAX:
                out.append(((f[i], f[j], dt), t[i]))
    return out


def fingerprint_audio(x):
    return fingerprints(*constellation(spectrogram(x)))


def build_index(songs):
    index = {}
    for sid, x in enumerate(songs):
        for h, t in fingerprint_audio(x):
            index.setdefault(h, []).append((sid, t))
    return index


def match(index, x, n_songs):
    """For each track: histogram of the offsets t_track - t_snippet."""
    offsets = [[] for _ in range(n_songs)]
    for h, tq in fingerprint_audio(x):
        for sid, ts in index.get(h, []):
            offsets[sid].append(ts - tq)
    naive = np.array([len(o) for o in offsets])                     # shared fingerprints
    best = [np.bincount(np.array(o) - min(o)).max() if o else 0 for o in offsets]
    best_off = [np.bincount(np.array(o) - min(o)).argmax() + min(o) if o else 0 for o in offsets]
    return np.array(best), naive, np.array(best_off), offsets


if __name__ == "__main__":
    paths = sorted(glob.glob("audio/*.ogg"))
    names = [os.path.basename(p)[:-4] for p in paths]
    songs = [load(p) for p in paths]
    index = build_index(songs)
    n_fp = sum(len(v) for v in index.values())
    print(f"{len(songs)} tracks, {sum(len(s) for s in songs) / SR / 60:.1f} min, "
          f"{n_fp} fingerprints ({n_fp / (sum(len(s) for s in songs) / SR):.0f} per second)")

    rng = np.random.default_rng(0)
    durations, N = [0.5, 1, 1.5, 2, 3, 5], 30          # 30 random snippets per track
    res = {"durations": durations, "acc_offset_vote": [], "acc_naive": [], "position_error_s": []}
    for d in durations:
        ok, ok_naive, pos_err, contrast, contrast_naive = 0, 0, [], [], []
        for sid, x in enumerate(songs):
            for _ in range(N):
                start = rng.integers(0, len(x) - int(d * SR))      # not aligned with the window grid
                score, naive, off, _ = match(index, x[start:start + int(d * SR)], len(songs))
                ok += score.argmax() == sid
                ok_naive += naive.argmax() == sid
                pos_err.append(abs(off[sid] * HOP - start) / SR)  # where in the track?
                contrast.append(score[sid] / max(np.delete(score, sid).max(), 1))
                contrast_naive.append(naive[sid] / max(np.delete(naive, sid).max(), 1))
        n = N * len(songs)
        res["acc_offset_vote"].append(ok / n)
        res["acc_naive"].append(ok_naive / n)
        res["position_error_s"].append(float(np.median(pos_err)))
        res.setdefault("contrast", []).append(float(np.median(contrast)))
        res.setdefault("contrast_naive", []).append(float(np.median(contrast_naive)))
        print(f"{d:>4} s: offset vote {ok / n:6.1%} | fingerprints only {ok_naive / n:6.1%}"
              f" | contrast {np.median(contrast):.0f}x vs {np.median(contrast_naive):.0f}x"
              f" | position within {np.median(pos_err) * 1000:.0f} ms")
    res["min_duration_100pct"] = next((d for d, a in zip(durations, res["acc_offset_vote"]) if a == 1), None)
    res.update(tracks=names, fingerprints=n_fp, snippets_per_duration=N * len(songs))
    json.dump(res, open("results.json", "w"), indent=2)
