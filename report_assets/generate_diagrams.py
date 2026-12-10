"""Generate explanatory diagrams used by the experiment report."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch


OUT = Path(__file__).resolve().parent
INK = "#1f2933"
NAVY = "#183a60"
BLUE = "#4f81bd"
PALE_BLUE = "#dce7f2"
PALE_GRAY = "#f3f4f6"

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "Arial Unicode MS",
]
plt.rcParams["axes.unicode_minus"] = False


def rounded_box(ax, x, y, width, height, title, detail, color):
    patch = FancyBboxPatch(
        (x, y),
        width,
        height,
        boxstyle="round,pad=0.02,rounding_size=0.12",
        linewidth=1.4,
        edgecolor=NAVY,
        facecolor=color,
    )
    ax.add_patch(patch)
    ax.text(x + width / 2, y + height * 0.64, title, ha="center", va="center",
            fontsize=13, fontweight="bold", color=INK)
    ax.text(x + width / 2, y + height * 0.31, detail, ha="center", va="center",
            fontsize=9.5, color="#374151", linespacing=1.35)


def arrow(ax, start, end):
    ax.annotate(
        "",
        xy=end,
        xytext=start,
        arrowprops=dict(arrowstyle="->", color=BLUE, linewidth=1.8),
    )


def system_flow():
    fig, ax = plt.subplots(figsize=(12, 4.7))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 4.7)
    ax.axis("off")
    boxes = [
        (0.3, 2.65, 2.4, 1.35, "用户事件", "摘机 拨号 应答 挂机\n逻辑时间毫秒"),
        (3.05, 2.65, 2.4, 1.35, "Project 呼叫控制", "号码状态 定时器\n资源申请与释放"),
        (5.8, 2.65, 2.4, 1.35, "T/S 交换网络", "T 映射调整时隙\nS 映射选择链路"),
        (8.55, 2.65, 3.05, 1.35, "运行证据", "状态 / 双向 PCM / JSONL\n话单 / 统计 / 占用图"),
    ]
    for i, box in enumerate(boxes):
        rounded_box(ax, *box, PALE_BLUE if i in (0, 1, 2) else PALE_GRAY)
    arrow(ax, (2.72, 3.3), (3.03, 3.3))
    arrow(ax, (5.47, 3.3), (5.78, 3.3))
    arrow(ax, (8.22, 3.3), (8.53, 3.3))

    rounded_box(ax, 3.05, 0.55, 2.4, 1.25, "Routing", "完整号码优先\n最长前缀路由", PALE_GRAY)
    rounded_box(ax, 5.8, 0.55, 2.4, 1.25, "ResourcePool", "原子申请\n按 call_id 释放", PALE_GRAY)
    arrow(ax, (4.25, 2.63), (4.25, 1.82))
    arrow(ax, (7.0, 2.63), (7.0, 1.82))
    ax.text(6.0, 0.16, "每次处理都落到真实 Project 状态，并由交换表与话单交叉核验",
            ha="center", fontsize=11, color=NAVY, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT / "system_flow.png", dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def state_machine():
    fig, ax = plt.subplots(figsize=(12, 4.2))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 4.2)
    ax.axis("off")
    states = [
        (0.35, "COLLECTING", "收号"),
        (3.15, "RINGING", "振铃"),
        (5.95, "CONNECTED", "通话"),
        (8.75, "ENDED", "话单"),
    ]
    for x, title, detail in states:
        rounded_box(ax, x, 2.35, 2.1, 0.9, title, detail,
                    PALE_BLUE if title != "ENDED" else PALE_GRAY)

    arrow(ax, (2.52, 2.80), (3.13, 2.80))
    arrow(ax, (5.32, 2.80), (5.93, 2.80))
    arrow(ax, (8.12, 2.80), (8.73, 2.80))
    ax.text(2.82, 3.02, "完整号码", ha="center", fontsize=9, color=INK)
    ax.text(5.62, 3.02, "应答", ha="center", fontsize=9, color=INK)
    ax.text(8.42, 3.02, "挂机", ha="center", fontsize=9, color=INK)

    bus_y = 1.35
    ax.plot([1.40, 9.10], [bus_y, bus_y], color="#9a3412", linewidth=1.6)
    for x, label in [(1.40, "收号超时"), (4.20, "无人应答 / 主叫取消"), (7.00, "网络失败")]:
        ax.annotate("", xy=(x, bus_y), xytext=(x, 2.33),
                    arrowprops=dict(arrowstyle="-|>", color="#9a3412",
                                    linewidth=1.5, linestyle="--"))
        ax.text(x + 0.12, 1.63, label, ha="left", va="center",
                fontsize=8.8, color="#9a3412")
    ax.annotate("", xy=(9.78, 2.33), xytext=(9.10, bus_y),
                arrowprops=dict(arrowstyle="-|>", color="#9a3412", linewidth=1.6))
    ax.text(9.80, 1.82, "进入话单", ha="left", fontsize=8.8, color="#9a3412")
    ax.text(6.0, 3.78, "定时器 token 过滤过期事件", ha="center",
            fontsize=11, color=NAVY, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT / "call_state_machine.png", dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    system_flow()
    state_machine()
    print("generated report diagrams")
