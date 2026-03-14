import numpy as np
import matplotlib.pyplot as plt
from matplotlib import cm
from matplotlib.colors import Normalize
from matplotlib.animation import FuncAnimation
from mpl_toolkits.mplot3d import Axes3D

# Removable artists
surf_below = None
surf_above = None
wire_above = None
danger_lines = []
danger_plane = None

ASSET_COUNT = 25
LANDSCAPE_SCALE = 2.5
ANIMATION_INTERVAL = 40
DANGER_LEVEL = 0.5


def generate_correlation_energy(t):
    x = np.linspace(-1, 1, ASSET_COUNT)
    y = np.linspace(-1, 1, ASSET_COUNT)
    X, Y = np.meshgrid(x, y)
    Z = (
        np.sin(2 * np.pi * X + t * 0.7) * np.cos(2 * np.pi * Y - t * 0.5) +
        0.5 * np.sin(3 * np.pi * X * Y + t * 0.3) +
        0.3 * np.cos(4 * np.pi * Y - t * 0.9)
    ) * LANDSCAPE_SCALE
    Z += 0.7 * np.sin(t * 0.2 + X * Y)
    return X, Y, Z


def build_below_colors(Z):
    """Magma colors for the wave below the danger level."""
    Z_face = (Z[:-1, :-1] + Z[1:, :-1] + Z[:-1, 1:] + Z[1:, 1:]) / 4.0
    norm = Normalize(vmin=-LANDSCAPE_SCALE * 2, vmax=LANDSCAPE_SCALE * 2)
    colors = cm.magma(norm(Z_face))
    colors[:, :, 3] = 0.6  # slightly transparent so it looks below
    return colors


def build_above_colors(Z):
    """Red/orange danger colors for the wave above the danger level.
    Faces below the danger level are fully transparent."""
    Z_face = (Z[:-1, :-1] + Z[1:, :-1] + Z[:-1, 1:] + Z[1:, 1:]) / 4.0

    breach = Z_face - DANGER_LEVEL
    max_breach = LANDSCAPE_SCALE * 2 - DANGER_LEVEL
    breach_ratio = np.clip(breach / max_breach, 0, 1)

    colors = np.zeros((*Z_face.shape, 4))

    # Danger gradient: orange → red
    mask = Z_face > DANGER_LEVEL
    colors[mask, 0] = 1.0
    colors[mask, 1] = 0.4 * (1 - breach_ratio[mask])
    colors[mask, 2] = 0.05 * (1 - breach_ratio[mask])
    colors[mask, 3] = 0.9

    # Below danger = fully transparent (invisible)
    colors[~mask, 3] = 0.0

    return colors


def draw_danger_boundary(ax):
    """Draw the danger 'paper' — green plane + grid lines."""
    lines = []
    d = DANGER_LEVEL
    line_color = '#00FF88'
    line_alpha = 0.7
    lw = 1.5

    # Border rectangle
    lines += ax.plot([-1, 1], [-1, -1], [d, d],
                     color=line_color, alpha=line_alpha, lw=lw, zorder=50)
    lines += ax.plot([1, 1], [-1, 1], [d, d],
                     color=line_color, alpha=line_alpha, lw=lw, zorder=50)
    lines += ax.plot([1, -1], [1, 1], [d, d],
                     color=line_color, alpha=line_alpha, lw=lw, zorder=50)
    lines += ax.plot([-1, -1], [1, -1], [d, d],
                     color=line_color, alpha=line_alpha, lw=lw, zorder=50)

    # Inner crosshatch lines
    n_lines = 6
    for v in np.linspace(-1, 1, n_lines):
        lines += ax.plot([-1, 1], [v, v], [d, d],
                         color=line_color, alpha=line_alpha * 0.3, lw=0.4, zorder=50)
        lines += ax.plot([v, v], [-1, 1], [d, d],
                         color=line_color, alpha=line_alpha * 0.3, lw=0.4, zorder=50)

    # Filled green plane (the "paper")
    X_grid, Y_grid = np.meshgrid(np.linspace(-1, 1, 2), np.linspace(-1, 1, 2))
    Z_fill = np.full(X_grid.shape, d)
    plane = ax.plot_surface(X_grid, Y_grid, Z_fill,
                            color='#00FF88', alpha=0.25, shade=False, zorder=49)

    return lines, plane


def init_plot():
    fig = plt.figure(figsize=(10, 8), facecolor='black')
    ax = fig.add_subplot(111, projection='3d', facecolor='black')
    fig.patch.set_facecolor('black')
    ax.set_facecolor('black')

    ax.grid(True, color='white', linewidth=0.5, alpha=0.3)
    ax.xaxis._axinfo['grid']['color'] = (1, 1, 1, 0.3)
    ax.yaxis._axinfo['grid']['color'] = (1, 1, 1, 0.3)
    ax.zaxis._axinfo['grid']['color'] = (1, 1, 1, 0.3)

    ax.set_xlabel('Asset X', color='white', fontsize=12)
    ax.set_ylabel('Asset Y', color='white', fontsize=12)
    ax.set_zlabel('Correlation Energy', color='white', fontsize=12)
    ax.tick_params(colors='white', which='both')

    ax.set_xlim(-1, 1)
    ax.set_ylim(-1, 1)
    ax.set_zlim(-LANDSCAPE_SCALE * 2, LANDSCAPE_SCALE * 2)

    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.xaxis.pane.set_edgecolor('white')
    ax.yaxis.pane.set_edgecolor('white')
    ax.zaxis.pane.set_edgecolor('white')
    ax.xaxis.pane.set_alpha(0.0)
    ax.yaxis.pane.set_alpha(0.0)
    ax.zaxis.pane.set_alpha(0.0)

    ax.set_title('Correlation Energy Landscape',
                 color='#C800FF', fontsize=16, pad=20)

    return fig, ax


def update(frame):
    global surf_below, surf_above, wire_above, danger_lines, danger_plane, ax
    t = frame * 0.07
    X, Y, Z = generate_correlation_energy(t)

    # --- Remove previous frame's artists ---
    for artist in [surf_below, surf_above, wire_above, danger_plane]:
        if artist is not None:
            artist.remove()
    for line in danger_lines:
        line.remove()
    danger_lines = []

    # --- Layer 1: Full wave below (low zorder, behind the "paper") ---
    Z_below = np.clip(Z, -LANDSCAPE_SCALE * 2, DANGER_LEVEL)
    below_colors = build_below_colors(Z_below)
    surf_below = ax.plot_surface(
        X, Y, Z_below,
        rstride=2, cstride=2,
        facecolors=below_colors,
        edgecolor='none',
        antialiased=False,
        shade=False,
        zorder=1
    )

    # --- Layer 2: Green danger plane (the "paper", medium zorder) ---
    danger_lines, danger_plane = draw_danger_boundary(ax)

    # --- Layer 3: Only the peaks poking ABOVE the danger level (high zorder) ---
    Z_above = np.maximum(Z, DANGER_LEVEL)
    above_colors = build_above_colors(Z)
    surf_above = ax.plot_surface(
        X, Y, Z_above,
        rstride=1, cstride=1,
        facecolors=above_colors,
        edgecolor='none',
        antialiased=True,
        shade=False,
        zorder=100
    )

    # Wireframe only on the poking-through parts
    wire_above = ax.plot_wireframe(
        X, Y, np.where(Z > DANGER_LEVEL, Z, np.nan),
        color='#FF4444', linewidth=0.3, alpha=0.4, zorder=101
    )

    return surf_below, surf_above


if __name__ == "__main__":
    fig, ax = init_plot()
    ani = FuncAnimation(
        fig, update, frames=1000, interval=ANIMATION_INTERVAL, blit=False
    )
    plt.show()
