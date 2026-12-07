"""README figures and animation data. Prerequisite: python shazam.py"""
import glob, json, os
import numpy as np
import matplotlib.pyplot as plt
import shazam as S

paths = sorted(glob.glob("audio/*.ogg"))
songs = [S.load(p) for p in paths]
SHORT = {"waltz": "Sweet Waltz", "ragtime": "Pistachio Ragtime", "Hungarian": "Hungarian Dance No. 5",
         "Fishin": "Let's Go Fishin'", "Sugar_Plum": "Sugar Plum Fairy", "Vibe_Ace": "Vibe Ace", "Choice": "Choice"}
names = [next(v for k, v in SHORT.items() if k in p) for p in paths]
index = S.build_index(songs)
res = json.load(open("results.json"))
os.makedirs("figures", exist_ok=True)
SEC = S.HOP / S.SR                                   # seconds per spectrogram column

# 3-second snippet of "Vibe Ace" taken at 20.3 s
sid = next(i for i, p in enumerate(paths) if "Vibe_Ace" in p)
start, dur = int(20.3 * S.SR), 3.0
q = songs[sid][start:start + int(dur * S.SR)]
Sq = S.spectrogram(q)
fq, tq = S.constellation(Sq)
score, naive, off, offsets = S.match(index, q, len(songs))
wrong = int(np.argsort(score)[-2])

# 1. Spectrogram and constellation
fig, ax = plt.subplots(1, 2, figsize=(10, 3.4))
ext = [0, Sq.shape[1] * SEC, 0, S.SR / 2 / 1000]
ax[0].imshow(Sq, origin="lower", aspect="auto", extent=ext, cmap="magma", vmin=Sq.max() - 80)
ax[0].set(title="Spectrogram (3 s of \"Vibe Ace\")", xlabel="time (s)", ylabel="frequency (kHz)")
ax[1].scatter(tq * SEC, fq * S.SR / S.NFFT / 1000, s=8, c="#1f4e8c")
for h, t1 in S.fingerprints(fq, tq)[::7]:                     # only a few pairs
    i = np.nonzero((tq == t1) & (fq == h[0]))[0][0]
    ax[1].plot([t1 * SEC, (t1 + h[2]) * SEC], [h[0] * S.SR / S.NFFT / 1000, h[1] * S.SR / S.NFFT / 1000],
               c="#e8833a", lw=0.4, alpha=0.6)
ax[1].set(title=f"Constellation: {len(tq)} peaks, pairs linked", xlabel="time (s)", xlim=ext[:2], ylim=ext[2:])
fig.tight_layout(); fig.savefig("figures/constellation.png", dpi=200); plt.close(fig)

# 2. Offset histogram: correct track against the best of the others
fig, ax = plt.subplots(1, 2, figsize=(10, 3.2), sharey=True)
for a, k, c in [(ax[0], sid, "#1f4e8c"), (ax[1], wrong, "#999999")]:
    counts = np.bincount(np.array(offsets[k]) - min(offsets[k]))
    a.vlines((np.arange(len(counts)) + min(offsets[k])) * SEC, 0, counts, color=c, lw=1.2)
    a.set(title=f"{names[k]}: {len(offsets[k])} shared fingerprints\ntallest bar: {score[k]}",
          xlabel="offset t_track - t_snippet (s)")
ax[0].set_ylabel("number of fingerprints")
ax[0].annotate(f"{off[sid] * SEC:.2f} s\n(true start: 20.30 s)", (off[sid] * SEC, score[sid]),
               xytext=(15, -25), textcoords="offset points", fontsize=9)
fig.tight_layout(); fig.savefig("figures/offsets.png", dpi=200); plt.close(fig)

# 3. Recognition rate and contrast as a function of snippet length
d = res["durations"]
fig, ax = plt.subplots(1, 2, figsize=(10, 3.2))
ax[0].plot(d, np.array(res["acc_offset_vote"]) * 100, "o-", c="#1f4e8c", label="fingerprints + same offset")
ax[0].plot(d, np.array(res["acc_naive"]) * 100, "s--", c="#999999", label="shared fingerprints only")
ax[0].set(xlabel="snippet length (s)", ylabel="tracks correctly identified (%)",
          title=f"{res['snippets_per_duration']} random snippets per length"); ax[0].legend(fontsize=8)
ax[1].plot(d, res["contrast"], "o-", c="#1f4e8c", label="fingerprints + same offset")
ax[1].plot(d, res["contrast_naive"], "s--", c="#999999", label="shared fingerprints only")
ax[1].set(xlabel="snippet length (s)", ylabel="score correct / best wrong (median)",
          title="Margin between the correct track and the others"); ax[1].legend(fontsize=8)
fig.tight_layout(); fig.savefig("figures/results.png", dpi=200); plt.close(fig)

# Animation data
fps = S.fingerprints(fq, tq)
np.savez("scene_data.npz", wave=q[::20], spec=Sq, fq=fq, tq=tq,
         pairs=np.array([[h[0], t1, h[1], t1 + h[2]] for h, t1 in fps]),
         off_good=np.array(offsets[sid]), off_wrong=np.array(offsets[wrong]),
         names=np.array([names[sid], names[wrong]]), true_start=start / S.SR / SEC)
print("figures/ and scene_data.npz written;", names[sid], score[sid], "vs", names[wrong], score[wrong])
