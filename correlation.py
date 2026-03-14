import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import cm
from matplotlib.colors import Normalize, LinearSegmentedColormap
from matplotlib.animation import FuncAnimation
from mpl_toolkits.mplot3d import Axes3D
from scipy.ndimage import gaussian_filter
from scipy.interpolate import RectBivariateSpline
import yfinance as yf

# --- Configuration ---
TICKERS = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "META",
    "TSLA", "NVDA", "JPM", "V", "JNJ",
    "WMT", "PG", "MA", "HD", "DIS",
    "NFLX", "ADBE", "CRM", "PYPL", "INTC"
]
DATA_START = "2023-01-01"
DATA_END = "2024-12-31"
ROLLING_WINDOW = 30       # days for rolling correlation
ANIMATION_INTERVAL = 150  # ms between frames (higher = smoother rotation)
FRAME_STEP = 3            # skip frames for performance (1 = every frame)
DANGER_LEVEL = 0.4        # correlation threshold
SMOOTH_GRID = 50          # interpolate to this resolution for smooth surface
SMOOTH_SIGMA = 1.2        # Gaussian blur strength

# --- Global artists ---
surf_below = None
surf_above = None
wire_above = None
danger_lines = []
danger_plane = None


def download_data():
    """Download stock data and compute rolling correlation matrices."""
    print(f" Downloading data for {len(TICKERS)} tickers...")
    data = yf.download(TICKERS, start=DATA_START, end=DATA_END,
                       auto_adjust=True)["Close"]
    data = data.dropna(axis=1, how='all')  # drop tickers with no data
    print(f" Got {len(data)} trading days for {len(data.columns)} stocks")

    # Daily returns
    returns = data.pct_change().dropna()

    # Compute rolling correlation matrices
    print(f" Computing rolling {ROLLING_WINDOW}-day correlations...")
    corr_matrices = []
    dates = []
    for i in range(ROLLING_WINDOW, len(returns)):
        window = returns.iloc[i - ROLLING_WINDOW:i]
        corr = window.corr().values
        corr_matrices.append(corr)
        dates.append(returns.index[i])

    n_assets = corr_matrices[0].shape[0]
    asset_names = list(data.columns)
    print(f" Generated {len(corr_matrices)} correlation snapshots "
          f"for {n_assets} assets")
    return corr_matrices, dates, asset_names


def smooth_matrix(Z, n_orig):
    """Interpolate and smooth a correlation matrix to a finer grid."""
    x_orig = np.linspace(0, 1, n_orig)
    y_orig = np.linspace(0, 1, n_orig)
    spline = RectBivariateSpline(x_orig, y_orig, Z)
    x_fine = np.linspace(0, 1, SMOOTH_GRID)
    y_fine = np.linspace(0, 1, SMOOTH_GRID)
    Z_fine = spline(x_fine, y_fine)
    Z_fine = gaussian_filter(Z_fine, sigma=SMOOTH_SIGMA)
    return np.clip(Z_fine, -1, 1)  # keep in valid correlation range


def build_grid():
    """Build X, Y meshgrid for the smoothed grid."""
    x = np.linspace(-1, 1, SMOOTH_GRID)
    y = np.linspace(-1, 1, SMOOTH_GRID)
    return np.meshgrid(x, y)


# Custom blue/purple colormap matching the original aesthetic
_BELOW_CMAP = LinearSegmentedColormap.from_list('blue_purple', [
    (0.0, '#0D0221'),   # deep dark purple
    (0.25, '#1A0533'),  # dark purple
    (0.5, '#3B0F70'),   # rich purple
    (0.7, '#6A2C91'),   # medium purple
    (0.85, '#8B5FCF'),  # light purple
    (1.0, '#C4A7E7'),   # soft lavender
])


def build_below_colors(Z):
    """Blue/purple colors for the wave below the danger level."""
    Z_face = (Z[:-1, :-1] + Z[1:, :-1] + Z[:-1, 1:] + Z[1:, 1:]) / 4.0
    norm = Normalize(vmin=-1, vmax=DANGER_LEVEL)
    colors = _BELOW_CMAP(norm(Z_face))
    colors[:, :, 3] = 0.7
    return colors


def build_above_colors(Z):
    """Red/orange danger colors for correlations above the danger level."""
    Z_face = (Z[:-1, :-1] + Z[1:, :-1] + Z[:-1, 1:] + Z[1:, 1:]) / 4.0

    breach = Z_face - DANGER_LEVEL
    max_breach = 1.0 - DANGER_LEVEL
    breach_ratio = np.clip(breach / max_breach, 0, 1)

    colors = np.zeros((*Z_face.shape, 4))

    mask = Z_face > DANGER_LEVEL
    colors[mask, 0] = 1.0
    colors[mask, 1] = 0.4 * (1 - breach_ratio[mask])
    colors[mask, 2] = 0.05 * (1 - breach_ratio[mask])
    colors[mask, 3] = 0.9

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
    for v in np.linspace(-1, 1, 6):
        lines += ax.plot([-1, 1], [v, v], [d, d],
                         color=line_color, alpha=line_alpha * 0.3, lw=0.4, zorder=50)
        lines += ax.plot([v, v], [-1, 1], [d, d],
                         color=line_color, alpha=line_alpha * 0.3, lw=0.4, zorder=50)

    # Filled green plane
    X_grid, Y_grid = np.meshgrid(np.linspace(-1, 1, 2), np.linspace(-1, 1, 2))
    Z_fill = np.full(X_grid.shape, d)
    plane = ax.plot_surface(X_grid, Y_grid, Z_fill,
                            color='#00FF88', alpha=0.25, shade=False, zorder=49)

    return lines, plane


def init_plot(asset_names, dates):
    """Set up the 3D figure."""
    fig = plt.figure(figsize=(12, 9), facecolor='black')
    ax = fig.add_subplot(111, projection='3d', facecolor='black')
    fig.patch.set_facecolor('black')
    ax.set_facecolor('black')

    ax.grid(True, color='white', linewidth=0.5, alpha=0.3)
    ax.xaxis._axinfo['grid']['color'] = (1, 1, 1, 0.3)
    ax.yaxis._axinfo['grid']['color'] = (1, 1, 1, 0.3)
    ax.zaxis._axinfo['grid']['color'] = (1, 1, 1, 0.3)

    ax.set_xlabel('Asset', color='white', fontsize=11)
    ax.set_ylabel('Asset', color='white', fontsize=11)
    ax.set_zlabel('Correlation', color='white', fontsize=11)
    ax.tick_params(colors='white', which='both', labelsize=7)

    ax.set_xlim(-1, 1)
    ax.set_ylim(-1, 1)
    ax.set_zlim(-1, 1)

    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.xaxis.pane.set_edgecolor('white')
    ax.yaxis.pane.set_edgecolor('white')
    ax.zaxis.pane.set_edgecolor('white')
    ax.xaxis.pane.set_alpha(0.0)
    ax.yaxis.pane.set_alpha(0.0)
    ax.zaxis.pane.set_alpha(0.0)

    # Title (updated per frame)
    title = ax.set_title('Correlation Energy Landscape',
                         color='#C800FF', fontsize=14, pad=20)

    return fig, ax, title


def make_update(corr_matrices, dates, X, Y, ax, title):
    """Create the update closure with access to the data."""

    def update(frame):
        global surf_below, surf_above, wire_above, danger_lines, danger_plane

        idx = frame % len(corr_matrices)
        Z = corr_matrices[idx]
        date_str = dates[idx].strftime('%Y-%m-%d')

        # --- Remove previous frame ---
        for artist in [surf_below, surf_above, wire_above, danger_plane]:
            if artist is not None:
                artist.remove()
        for line in danger_lines:
            line.remove()
        danger_lines.clear()

        # Update title with current date
        title.set_text(f'Stock Correlation Landscape — {date_str}')

        # --- Layer 1: Below danger level ---
        Z_below = np.clip(Z, -1, DANGER_LEVEL)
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

        # --- Layer 2: Green danger plane ---
        dl, dp = draw_danger_boundary(ax)
        danger_lines.extend(dl)
        danger_plane = dp

        # --- Layer 3: Peaks poking above ---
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

        wire_above = None  # removed for performance (enables rotation)

        return surf_below, surf_above

    return update


if __name__ == "__main__":
    # Download and prepare data
    corr_matrices, dates, asset_names = download_data()

    # Subsample frames for performance
    corr_matrices = corr_matrices[::FRAME_STEP]
    dates = dates[::FRAME_STEP]

    # Smooth all matrices (interpolate 20x20 → 50x50 + Gaussian blur)
    n_orig = corr_matrices[0].shape[0]
    print(
        f" Smoothing {len(corr_matrices)} matrices ({n_orig}x{n_orig} → {SMOOTH_GRID}x{SMOOTH_GRID})...")
    corr_matrices = [smooth_matrix(m, n_orig) for m in corr_matrices]
    print(" Smoothing complete")

    # Build grid
    X, Y = build_grid()

    # Setup plot
    fig, ax, title = init_plot(asset_names, dates)

    # Create animation
    update_fn = make_update(corr_matrices, dates, X, Y, ax, title)
    ani = FuncAnimation(
        fig, update_fn,
        frames=len(corr_matrices),
        interval=ANIMATION_INTERVAL,
        blit=False
    )

    print(f"🚀 Launching visualization ({len(corr_matrices)} frames)...")
    plt.show()
