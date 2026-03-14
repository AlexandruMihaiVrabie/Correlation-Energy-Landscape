# 🌊 Correlation Energy Landscape

A 3D animated visualization of **stock correlation matrices** rendered as a dynamic energy landscape with a "danger zone" poke-through effect.

![Preview](preview.png)

## ✨ Features

- **Real stock data** via Yahoo Finance — downloads closing prices for 20 major stocks
- **Rolling correlations** — computes 30-day rolling correlation matrices and animates through time
- **Danger threshold plane** — a green "paper" boundary at a configurable correlation level
- **Poke-through effect** — wave peaks that exceed the danger level punch through the green plane in red/orange
- **Smooth surfaces** — bicubic interpolation + Gaussian blur transforms the discrete 20×20 correlation matrix into a smooth 50×50 landscape
- **Dark theme** — black background with purple/blue tones below and red/orange danger peaks above
- **Synthetic mode** — a standalone version with animated sine waves for demo purposes

## 🚀 Quick Start

```bash
# Clone the repo
git clone https://github.com/YOUR_USERNAME/correlation-energy-landscape.git
cd correlation-energy-landscape

# Create a virtual environment and install dependencies
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Run with real stock data
python correlation.py

# Run the synthetic demo (no internet required)
python correlation_synthetic.py
```

## 📦 Dependencies

```
numpy
pandas
matplotlib
scipy
yfinance
```

Install all at once:
```bash
pip install numpy pandas matplotlib scipy yfinance
```

## ⚙️ Configuration

All parameters are at the top of `correlation.py`:

| Parameter | Default | Description |
|---|---|---|
| `TICKERS` | 20 stocks | List of Yahoo Finance ticker symbols |
| `DATA_START` / `DATA_END` | 2023–2024 | Date range for historical data |
| `ROLLING_WINDOW` | `30` | Days for rolling correlation window |
| `DANGER_LEVEL` | `0.4` | Correlation threshold (green plane height) |
| `SMOOTH_GRID` | `50` | Interpolation resolution (higher = smoother) |
| `SMOOTH_SIGMA` | `1.2` | Gaussian blur strength |
| `ANIMATION_INTERVAL` | `150` | Milliseconds between frames |
| `FRAME_STEP` | `3` | Frame skip factor (higher = faster playback) |

## 🎨 How It Works

The visualization uses a **3-layer rendering approach**:

1. **Layer 1 (behind)** — The wave surface clipped at the danger level, rendered in a deep **purple/blue** gradient
2. **Layer 2 (middle)** — A semi-transparent **green plane** with crosshatch grid lines — the "paper"
3. **Layer 3 (front)** — Only the peaks that breach above the danger level, glowing **orange → red** based on breach intensity

```
         🔴 Red/Orange peaks (Layer 3)
─────────🟢 Green danger plane (Layer 2) ──────────
         🟣 Purple/Blue base (Layer 1)
```

## 📁 Files

| File | Description |
|---|---|
| `correlation.py` | Main visualization with real stock data via yfinance |
| `correlation_synthetic.py` | Standalone demo with animated sine waves (no dependencies beyond matplotlib) |
| `requirements.txt` | Python dependencies |
| `LICENSE` | MIT License |

## 🖱️ Controls

- **Drag** to rotate the 3D view
- **Scroll** to zoom in/out
- **Close window** to stop

## 📈 What the Data Means

- **X/Y axes** — Asset pairs (each point on the surface = correlation between two stocks)
- **Z axis** — Correlation coefficient (-1 to 1)
- **Danger zone** — Correlations above the threshold mean assets are moving too similarly, which is risky for portfolio diversification
- **Title bar** — Shows the current date as the animation plays through time

## ⚠️ Disclaimers

### Financial Disclaimer

> **This software is for educational and visualization purposes only.** It does not constitute financial advice, investment recommendations, or trading signals. The correlation data shown is historical and does not predict future performance. Always consult a qualified financial advisor before making investment decisions.

### Data Disclaimer

> Stock market data is provided by [Yahoo Finance](https://finance.yahoo.com/) through the [`yfinance`](https://github.com/ranaroussi/yfinance) library. **Yahoo Finance data is intended for personal use only.** By using this software, you agree to Yahoo Finance's [Terms of Service](https://legal.yahoo.com/us/en/yahoo/terms/otos/index.html). The authors of this project are not affiliated with Yahoo Inc. and make no guarantees about the accuracy, completeness, or availability of the data.

### No Warranty

> This software is provided "as is", without warranty of any kind. See the [LICENSE](LICENSE) file for full details.

## 🙏 Third-Party Acknowledgments

This project relies on the following open-source libraries:

| Library | License | Usage |
|---|---|---|
| [NumPy](https://numpy.org/) | BSD-3-Clause | Array operations |
| [Pandas](https://pandas.pydata.org/) | BSD-3-Clause | Data manipulation |
| [Matplotlib](https://matplotlib.org/) | PSF-based | 3D plotting and animation |
| [SciPy](https://scipy.org/) | BSD-3-Clause | Interpolation and smoothing |
| [yfinance](https://github.com/ranaroussi/yfinance) | Apache-2.0 | Yahoo Finance data download |

## 📝 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

Copyright © 2026 **Tuba Khan**
