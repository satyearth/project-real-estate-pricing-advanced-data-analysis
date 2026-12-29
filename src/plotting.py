"""Shared Matplotlib and Plotly theme helpers for clean, consistent visuals."""

from pathlib import Path
import matplotlib as mpl
import matplotlib.pyplot as plt
import plotly.io as pio

from src.config import PALETTE, VISUALS_DIR


def configure_matplotlib() -> None:
    """Apply a clean publication-ready Matplotlib style."""
    mpl.rcParams.update({
        "figure.facecolor": PALETTE["bg"],
        "axes.facecolor": PALETTE["bg"],
        "axes.edgecolor": "#CBD5E1",
        "axes.linewidth": 0.8,
        "axes.grid": True,
        "grid.color": PALETTE["grid"],
        "grid.linestyle": "-",
        "grid.linewidth": 0.6,
        "axes.axisbelow": True,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.titlesize": 12.5,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.titlepad": 10,
        "axes.labelsize": 10,
        "axes.labelcolor": "#1F2937",
        "xtick.color": "#374151",
        "ytick.color": "#374151",
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "legend.frameon": False,
        "legend.fontsize": 9,
        "font.family": "DejaVu Sans",
        "figure.dpi": 120,
        "savefig.dpi": 180,
        "savefig.bbox": "tight",
        "savefig.facecolor": PALETTE["bg"],
    })


def configure_plotly() -> None:
    """Register a clean Plotly default template matching the Matplotlib style."""
    pio.templates["krakow_clean"] = dict(
        layout=dict(
            font=dict(family="DejaVu Sans, Arial, sans-serif", size=12, color="#1F2937"),
            title=dict(font=dict(size=16, color="#111827"), x=0.02, xanchor="left"),
            paper_bgcolor="#FFFFFF",
            plot_bgcolor="#FFFFFF",
            colorway=[
                PALETTE["navy"], PALETTE["teal"], PALETTE["amber"],
                PALETTE["coral"], PALETTE["sage"], PALETTE["slate"],
            ],
            xaxis=dict(gridcolor=PALETTE["grid"], linecolor="#CBD5E1", zeroline=False),
            yaxis=dict(gridcolor=PALETTE["grid"], linecolor="#CBD5E1", zeroline=False),
            margin=dict(l=65, r=30, t=65, b=55),
        )
    )
    pio.templates.default = "krakow_clean"


def save_mpl(fig: plt.Figure, filename: str, close: bool = False) -> Path:
    """Save a Matplotlib figure into visuals/ directory."""
    VISUALS_DIR.mkdir(parents=True, exist_ok=True)
    out = VISUALS_DIR / filename
    fig.savefig(out, dpi=180, bbox_inches="tight", facecolor=PALETTE["bg"])
    if close:
        plt.close(fig)
    return out


def format_pln_axis(ax: plt.Axes, axis: str = "x", scale: float = 1e3, suffix: str = "k PLN") -> None:
    """Format an axis in thousands or millions of PLN."""
    formatter = mpl.ticker.FuncFormatter(lambda v, _: f"{v / scale:,.0f}" if scale > 1 else f"{v:,.0f}")
    if axis == "x":
        ax.xaxis.set_major_formatter(formatter)
        if suffix and not ax.get_xlabel():
            ax.set_xlabel(suffix)
    else:
        ax.yaxis.set_major_formatter(formatter)
        if suffix and not ax.get_ylabel():
            ax.set_ylabel(suffix)
