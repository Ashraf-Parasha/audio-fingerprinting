"""Colour figures for the report, using the shared palette (blue = spectrogram, orange = peaks, green = fingerprints, plum = vote, grey = chance). Prerequisite: python shazam.py"""
import glob, os
import numpy as np
import matplotlib.pyplot as plt
import shazam as S

plt.rcParams.update({"font.family": "serif", "font.serif": ["Latin Modern Roman", "DejaVu Serif"], "font.size": 10})
paths = sorted(glob.glob("audio/*.ogg"))
songs = [S.load(p) for p in paths]
index = S.build_index(songs)
SEC = S.HOP / S.SR
os.makedirs("figures_report", exist_ok=True)
from matplotlib.colors import LinearSegmentedColormap
A, B, C, Dp, E = "#1F5A8C", "#D9822B", "#2E8B6E", "#9C3D6B", "#7A808C"
HEAT = LinearSegmentedColormap.from_list("heat", ["white", "#9db6cc", A, "#5e2541"])

sid = next(i for i, p in enumerate(paths) if "Vibe_Ace" in p)
start = int(20.3 * S.SR)
q = songs[sid][start:start + 3 * S.SR]
Sq = S.spectrogram(q)
fq, tq = S.constellation(Sq)
score, naive, off, offsets = S.match(index, q, len(songs))
wrong = int(np.argsort(score)[-2])
kHz = S.SR / S.NFFT / 1000

# 1. Spectrogram (darker = louder) and constellation
fig, ax = plt.subplots(1, 2, figsize=(10, 3.4))
ext = [0, Sq.shape[1] * SEC, 0, S.SR / 2 / 1000]
ax[0].imshow(Sq, origin="lower", aspect="auto", extent=ext, cmap=HEAT, vmin=Sq.max() - 70, vmax=Sq.max())
ax[0].set(title="Spectrogram (darker = louder)", xlabel="time (s)", ylabel="frequency (kHz)")
for h, t1 in S.fingerprints(fq, tq)[::7]:
    ax[1].plot([t1 * SEC, (t1 + h[2]) * SEC], [h[0] * kHz, h[1] * kHz], c=C, lw=0.5, alpha=0.6)
ax[1].scatter(tq * SEC, fq * kHz, s=13, c=B, edgecolors="#7a4510", linewidths=0.4, zorder=3)
ax[1].set(title=f"Constellation: {len(tq)} peaks, pairs linked", xlabel="time (s)", xlim=ext[:2], ylim=ext[2:])
fig.tight_layout(); fig.savefig("figures_report/constellation.png", dpi=220); plt.close(fig)

# 2. Offset histograms
fig, ax = plt.subplots(1, 2, figsize=(10, 3.2), sharey=True)
for a, k, c, name in [(ax[0], sid, Dp, "Vibe Ace"), (ax[1], wrong, E, "Sugar Plum Fairy")]:
    cnt = np.bincount(np.array(offsets[k]) - min(offsets[k]))
    a.vlines((np.arange(len(cnt)) + min(offsets[k])) * SEC, 0, cnt, color=c, lw=1.2)
    a.set(title=f"{name}: {len(offsets[k])} shared fingerprints\ntallest bar: {score[k]}",
          xlabel="offset t_track − t_snippet (s)")
ax[0].set_ylabel("number of fingerprints")
ax[0].annotate("20.29 s\n(true start: 20.30 s)", (off[sid] * SEC, score[sid]), xytext=(15, -25),
               textcoords="offset points", fontsize=9)
fig.tight_layout(); fig.savefig("figures_report/offsets.png", dpi=220); plt.close(fig)
print("figures_report/ written")
