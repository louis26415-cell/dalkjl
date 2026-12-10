"""实验五的图表与运行输出：python3 simpy_figs.py <输出目录>"""
import sys, os, json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from simpy_model import Model, replicate, SIM_TIME

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
_wqy = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"
if os.path.exists(_wqy):                      # Linux
    font_manager.fontManager.addfont(_wqy)
    plt.rcParams["font.family"] = "WenQuanYi Zen Hei"
else:                                         # Windows / macOS 自带中文字体
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Arial Unicode MS"]
plt.rcParams["axes.unicode_minus"] = False

# ---- 基准方案：10 次重复运行 ----
runs, summary = replicate(10)
lines = [f"仿真时长 {SIM_TIME} 秒（8 小时），独立重复运行 10 次（随机数种子 1～10）",
         f"{'统计项目':<12}{'均值':>12}{'95%置信区间半宽':>14}"]
for k, (m, h) in summary.items():
    lines.append(f"{k:<12}{m:>12.3f}{h:>14.3f}")
open(os.path.join(OUT, "run_output.txt"), "w", encoding="utf-8").write("\n".join(lines))

# ---- 图 A：第 1 次运行中暂存区货物数随时间的变化 ----
m = Model(seed=1)
r1 = m.run()
xs, ys = zip(*m.q_trace)
fig, ax = plt.subplots(figsize=(9, 3.6), dpi=200)
ax.step([x / 3600 for x in xs], ys, where="post", lw=0.8, color="#1f77b4")
ax.axhline(25, color="#d62728", ls="--", lw=1)
ax.text(0.05, 25.5, "暂存区最大容量 25 件", color="#d62728", fontsize=9)
ax.set_xlim(0, 8); ax.set_ylim(0, 28)
ax.set_xlabel("仿真时间（小时）"); ax.set_ylabel("暂存区货物数（件）")
ax.set_title("暂存区货物数随时间的变化（第 1 次运行）")
ax.grid(alpha=0.3)
fig.tight_layout(); fig.savefig(os.path.join(OUT, "sim_queue.png")); plt.close(fig)

# ---- 图 B：三个检验台利用率（均值与 95% 置信区间） ----
fig, ax = plt.subplots(figsize=(6, 3.6), dpi=200)
keys = ["检验台1利用率", "检验台2利用率", "检验台3利用率"]
means = [summary[k][0] * 100 for k in keys]
errs = [summary[k][1] * 100 for k in keys]
bars = ax.bar(["检验台1", "检验台2", "检验台3"], means, yerr=errs, capsize=6, color="#4e79a7", width=0.5)
ax.axhline(50, color="#e15759", ls="--", lw=1); ax.text(2.28, 51, "理论值 50%", color="#e15759", fontsize=9)
for b, v in zip(bars, means):
    ax.text(b.get_x() + b.get_width() / 2, v / 2, f"{v:.1f}%", ha="center", color="white", fontsize=10)
ax.set_ylim(0, 70); ax.set_ylabel("利用率（%）"); ax.set_title("检验台利用率（10 次运行均值及 95% 置信区间）")
ax.grid(axis="y", alpha=0.3)
fig.tight_layout(); fig.savefig(os.path.join(OUT, "sim_util.png")); plt.close(fig)

# ---- 方案分析：检验时间变化 ----
scen = []
for s in (30, 40, 50, 55):
    _, sm = replicate(10, svc_mean=s)
    scen.append({"检验时间均值": s, **{k: sm[k][0] for k in sm}})
json.dump({"summary": {k: v for k, v in summary.items()}, "scen": scen, "rep1": r1},
          open(os.path.join(OUT, "sim_results.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

fig, ax1 = plt.subplots(figsize=(8, 3.8), dpi=200)
xs = [d["检验时间均值"] for d in scen]
ax1.plot(xs, [d["暂存区平均等待时间"] for d in scen], "o-", color="#4e79a7", label="暂存区平均等待时间（秒）")
ax1.set_xlabel("检验时间均值（秒）"); ax1.set_ylabel("平均等待时间（秒）")
ax2 = ax1.twinx()
ax2.plot(xs, [d["暂存区最大容量"] for d in scen], "s--", color="#e15759", label="暂存区最大容量（件）")
ax2.axhline(25, color="#e15759", lw=0.8, alpha=0.5)
ax2.set_ylabel("暂存区最大容量（件）"); ax2.set_ylim(0, 28)
h1, l1 = ax1.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
ax1.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=9)
ax1.set_xticks(xs); ax1.grid(alpha=0.3)
ax1.set_title("检验时间对暂存区等待和容量的影响（各 10 次运行均值）")
fig.tight_layout(); fig.savefig(os.path.join(OUT, "sim_scen.png")); plt.close(fig)
print("\n".join(lines))
print(json.dumps(scen, ensure_ascii=False, indent=0))
