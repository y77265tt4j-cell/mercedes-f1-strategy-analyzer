# Mercedes F1 Strategy Analyzer

An interactive Streamlit application that studies Kimi Antonelli's and George Russell's strategies across the completed races of the 2026 Formula 1 season using official timing data exposed by FastF1.

Choose a completed Grand Prix and the dashboard shows race-result cards, a locked presentation-ready lap-time trace, a tyre-stint timeline, stint averages, pace consistency, and a rule-based engineer-style explanation. A **Compare both** view highlights the differences between the two Mercedes drivers, while a floating strategy guide answers common questions about the graphs, calculations, and F1 terminology. Verified DNF reports explain known crash or technical causes and clearly separate reliability from strategy. Every race-specific claim comes from a calculated statistic or a clearly linked official race report; the app does not use an AI API or create substitute results when official data is unavailable.

The tyre-performance review compares stint length, representative average pace, consistency, and the measured lap-time trend within each stint. The application labels this as a pace trend rather than pure tyre degradation because fuel use, traffic, weather, driver management, and track evolution can also affect lap times.

Additional engineering panels request FastF1 car telemetry and official weather samples, summarize every Mercedes pit stop, identify Safety Car and Virtual Safety Car lap ranges, and compare fastest laps, stops, results, and tyre sequences across the full field. A transparent alternative-strategy panel provides pace-only scenarios but does not claim an exact counterfactual finishing position, because traffic, rival reactions, pit loss, neutralisations, and changing conditions cannot be replayed from timing data alone. Telemetry and weather panels remain available safely when an upstream feed is missing and are cached after a successful download.

FastF1 does not supply driver–engineer team-radio audio or complete transcripts. The dashboard explains how broadcast radio selection works and links each race to its official Formula 1 event media, including verified Radio Rewind, onboard, or Mercedes-specific features where available. It identifies Peter Bonnington's race-engineering role and distinguishes it from Toto Wolff's Team Principal role. It does not fabricate radio exchanges or reproduce copyrighted race footage.

## Installation

Python 3.12 is recommended. Open a terminal in this folder and create a virtual environment:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

On Windows, activate with `.venv\Scripts\activate` instead.

## Running

```bash
streamlit run app.py
```

Streamlit prints a local address, normally `http://localhost:8501`. Open it in a browser, select a driver, and click **Analyze race**.

The first successful analysis downloads the race timing. FastF1 stores it in `.fastf1-cache`, so later runs can reuse the local copy. An internet connection is normally required on the first run. If the official 2026 Canadian Grand Prix dataset is not published, the app displays a clear message and does not invent results.

## Project overview

- `app.py` builds the interface and Plotly charts.
- `analysis.py` loads FastF1 data, cleans representative laps, calculates statistics, and creates rule-based text.
- `requirements.txt` lists the required Python packages.
- `.fastf1-cache/` is created automatically after the first run.

Pace averages exclude pit-in and pit-out laps. When track-status data is available, they use green-flag laps and exclude extreme times above 107% of the driver's fastest representative lap. The raw lap-time chart still shows all timed laps so the viewer can inspect the race itself.

## Libraries used

- **Streamlit** — local web application and interface
- **FastF1** — official-style Formula 1 timing data access and caching
- **Pandas** — lap and stint data processing
- **Plotly** — interactive charts with hover and zoom
- **NumPy** — numerical calculations
- **Matplotlib** — included for compatible scientific plotting workflows; Plotly handles the current dashboard charts
