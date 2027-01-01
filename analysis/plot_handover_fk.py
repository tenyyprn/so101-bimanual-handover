"""Figure for the air-handover kinematics (reads analysis/handover_fk.npz written by handover_fk.py)."""
import sys
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
F = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
fm.fontManager.addfont(F); plt.rcParams['font.family'] = fm.FontProperties(fname=F).get_name(); plt.rcParams['font.size'] = 12
sys.path.insert(0, str(Path(__file__).parent)); from so101_fk import fk; import handover_fk as h
D = Path(__file__).parent; z = np.load(D / 'handover_fk.npz'); p = z['p']
s, e, t = h.load(h.ROLL)
fig = plt.figure(figsize=(13, 8.6))
gs = fig.add_gridspec(2, 2, height_ratios=[0.85, 1.05])
a1 = fig.add_subplot(gs[0, :])
for ep in np.unique(e):
    m = e == ep; ev = h.events(s[m], t[m]); L = fk(s[m][:, :5]); R = fk(s[m][:, 6:11]); tt = t[m] - t[m][ev['handover']]
    a1.plot(tt, L[:, 2] * 100, color='tab:blue', alpha=.6, lw=1.2, label='左の爪' if ep == 0 else None)
    a1.plot(tt, R[:, 2] * 100, color='tab:orange', alpha=.6, lw=1.2, label='右の爪' if ep == 0 else None)
a1.axvline(0, color='k', ls='--', lw=1); a1.text(0.3, 34, '受け渡し\n(左が離す直前)', fontsize=10)
a1.text(-11.5, 2, '台でつかむ', fontsize=9, color='tab:blue'); a1.text(2.2, 2, '箱で離す', fontsize=9, color='tab:orange')
a1.set_xlim(-12, 6); a1.set_ylim(-2, 38); a1.set_xlabel('受け渡しの瞬間からの時間(秒)'); a1.set_ylabel('台からの高さ(cm)')
a1.set_title('(a) 爪の高さ(自律の10回、受け渡しの瞬間でそろえた)', fontsize=13); a1.legend(loc='center left'); a1.grid(alpha=.3)
a2 = fig.add_subplot(gs[1, 0])
Lr, Rr = z['Lr'], z['Rr']
a2.scatter(Lr[:, 1] * 100, Lr[:, 0] * 100, c='tab:blue', s=40, label='左の爪(受け渡しの瞬間)')
a2.scatter(Rr[:, 1] * 100, Rr[:, 0] * 100, c='tab:orange', s=40, marker='^', label='右の爪(受け渡しの瞬間)')
a2.scatter(z['Lgr'][:, 1] * 100, z['Lgr'][:, 0] * 100, c='gray', s=25, marker='s', label='左がつかんだ位置(台の上)')
a2.scatter(z['Rdr'][:, 1] * 100, z['Rdr'][:, 0] * 100, c='green', s=30, marker='x', label='右が離した位置(箱の上)')
a2.scatter([0], [0], c='tab:blue', s=220, marker='P'); a2.annotate('左腕の土台', (0, 0), (2, 3), fontsize=9)
a2.scatter([p[2] * 100], [p[1] * 100], c='tab:orange', s=220, marker='P'); a2.annotate('右腕の土台(実測 21.5cm)', (p[2] * 100, p[1] * 100), (p[2] * 100 + 7, p[1] * 100 + 3), fontsize=9)
a2.set_xlim(8, -26); a2.set_ylim(-3, 25); a2.set_aspect('equal')
a2.set_xlabel('横方向(cm)'); a2.set_ylabel('前方向(cm)')
a2.set_title('(b) 上から見た位置(左腕の土台が原点、自律10回)', fontsize=13); a2.grid(alpha=.3)
a2.legend(fontsize=9.5, loc='upper center', bbox_to_anchor=(0.5, -0.14), ncol=2)
a3 = fig.add_subplot(gs[1, 1])
Ld, Rd = z['Ld'], z['Rd']
bp = a3.boxplot([Ld[:, 2] * 100, Lr[:, 2] * 100, (Ld - Rd)[:, 2] * 100, (Lr - Rr)[:, 2] * 100], widths=.5, patch_artist=True)
for b, c in zip(bp['boxes'], ['#cce3fd', 'tab:blue', '#f7d9ca', 'tab:orange']): b.set_facecolor(c)
a3.set_xticks([1, 2, 3, 4], [f'高さ\nお手本{len(Ld)}回', f'高さ\n自律{len(Lr)}回', '上下の差\nお手本', '上下の差\n自律'])
a3.set_ylabel('cm'); a3.set_title('(c) 受け渡しの高さ(左の爪)と、2本の爪の上下の差', fontsize=13); a3.grid(alpha=.3, axis='y')
plt.tight_layout(); plt.savefig(D / 'handover_fk.png', dpi=110, bbox_inches='tight')
