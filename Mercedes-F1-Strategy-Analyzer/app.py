"""Streamlit interface for the Mercedes F1 Strategy Analyzer."""

from pathlib import Path
import base64
import importlib
import time

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import analysis as race_analysis
importlib.reload(race_analysis)
from analysis import (
    DRIVERS, RaceDataError, analyze_driver, compare_drivers, field_strategy_summary,
    generate_strategy_analysis, load_race_session, safety_car_periods, weather_summary,
)


COMPLETED_RACES = [
    "Australian Grand Prix", "Chinese Grand Prix", "Japanese Grand Prix", "Miami Grand Prix",
    "Canadian Grand Prix", "Monaco Grand Prix", "Barcelona Grand Prix", "Austrian Grand Prix",
    "British Grand Prix",
]

CIRCUIT_NAMES = {
    "Australian Grand Prix": "Albert Park Grand Prix Circuit",
    "Chinese Grand Prix": "Shanghai International Circuit",
    "Japanese Grand Prix": "Suzuka Circuit",
    "Miami Grand Prix": "Miami International Autodrome",
    "Canadian Grand Prix": "Circuit Gilles-Villeneuve",
    "Monaco Grand Prix": "Circuit de Monaco",
    "Barcelona Grand Prix": "Circuit de Barcelona-Catalunya",
    "Austrian Grand Prix": "Red Bull Ring",
    "British Grand Prix": "Silverstone Circuit",
}

# Every available race/driver combination has its own locally cached, real
# editorial photograph and the official Formula 1 page it came from.
RACE_PHOTO_SOURCES = {
    ("Australian Grand Prix", "George Russell"): "https://www.formula1.com/en/latest/article/russell-wins-action-packed-australian-gp-from-antonelli-as-mercedes-secure-1.4WRxPAtF4dFtrKCsWIiQX2.4WRxPAtF4dFtrKCsWIiQX2",
    ("Australian Grand Prix", "Kimi Antonelli"): "https://www.formula1.com/en/latest/article/antonelli-elated-with-the-best-start-we-could-have-wished-for-in-australia.5NvmC6zHepVC7IYU1O4oX",
    ("Chinese Grand Prix", "George Russell"): "https://www.formula1.com/en/latest/article/russell-wins-thrilling-china-sprint-from-ferraris-leclerc-and-hamilton.3HLw6daSkBmV0rPREohMwQ",
    ("Chinese Grand Prix", "Kimi Antonelli"): "https://www.formula1.com/en/latest/article/they-helped-me-to-achieve-this-dream-emotional-antonelli-hails-mercedes-as.6uMgvW0qCCkUdPKQJzkuyh.6uMgvW0qCCkUdPKQJzkuyh",
    ("Japanese Grand Prix", "George Russell"): "https://www.formula1.com/en/latest/article/it-probably-would-have-been-a-race-win-russell-rues-frustrating-japanese-gp.7ldBkrp0oG0wEwgdiOW2gB.7ldBkrp0oG0wEwgdiOW2gB",
    ("Japanese Grand Prix", "Kimi Antonelli"): "https://www.formula1.com/en/latest/article/antonelli-takes-championship-lead-after-surging-to-victory-in-japan-from.4EC4uZc29IUEO2iE5nKpUp.4EC4uZc29IUEO2iE5nKpUp",
    ("Miami Grand Prix", "George Russell"): "https://www.formula1.com/en/latest/article/clearly-an-outlier-for-me-russell-reflects-on-tough-miami-gp-weekend.4XzHe8czpS0KrSLnZoRbbA.4XzHe8czpS0KrSLnZoRbbA",
    ("Miami Grand Prix", "Kimi Antonelli"): "https://www.formula1.com/en/latest/article/antonelli-wins-thrilling-miami-grand-prix-from-norris-and-piastri.2bxaKuYKJjxlXx8KOJf7lc",
    ("Canadian Grand Prix", "George Russell"): "https://www.formula1.com/en/latest/article/mercedes-reveal-exact-cause-of-russells-costly-canadian-gp-retirement.5DrbOZglOJ8qHAcAPAutQv",
    ("Canadian Grand Prix", "Kimi Antonelli"): "https://www.formula1.com/en/latest/article/not-really-the-way-i-wanted-to-win-antonelli-gives-verdict-on-tough-russell-battle-after-canada-victory.6DGPBEHsKnyvjHW82nVoNq",
    ("Monaco Grand Prix", "George Russell"): "https://www.formula1.com/en/latest/article/mercedes-withdraw-right-of-review-request-over-monaco-grand-prix-result.77MpFJBFx5fmHFmSzq3n6R.77MpFJBFx5fmHFmSzq3n6R",
    ("Monaco Grand Prix", "Kimi Antonelli"): "https://www.formula1.com/en/latest/article/the-jobs-not-finished-antonelli-sets-out-target-after-extending-championship-lead-with-incredible-monaco-win.7BQ5rTegDhlkkcuCmyf75w",
    ("Barcelona Grand Prix", "George Russell"): "https://www.formula1.com/en/latest/article/mercedes-reveal-unusual-issue-that-compromised-end-to-russells-race-in-barcelona.1IKcvk8kyT1LipanieABh6",
    ("Barcelona Grand Prix", "Kimi Antonelli"): "https://www.formula1.com/en/latest/article/i-feel-a-bit-empty-antonelli-reflects-on-late-barcelona-catalunya-gp-retirement.6wpFZCfvdQgU4FKe3q1dic.6wpFZCfvdQgU4FKe3q1dic",
    ("Austrian Grand Prix", "George Russell"): "https://www.formula1.com/en/latest/article/ive-reminded-myself-i-can-do-it-russell-hails-incredible-austrian-gp-win-as-he-recovers-lost-ground-in-title-race.4Hb6KKpu2gBEcRhzSlXdRA",
    ("Austrian Grand Prix", "Kimi Antonelli"): "https://www.formula1.com/en/latest/article/its-a-shame-i-joined-the-party-too-late-antonelli-rues-early-mistakes-in-drive-to-p3-in-austrian-gp.5fmWV5RFZD8jCsMHKdUVTw",
    ("British Grand Prix", "George Russell"): "https://www.formula1.com/en/latest/article/not-coming-away-from-this-weekend-satisfied-russell-brutally-honest-on-his-british-gp-performance.7Izg7gcAchesaXY3hxJrjL.7Izg7gcAchesaXY3hxJrjL",
    ("British Grand Prix", "Kimi Antonelli"): "https://www.formula1.com/en/latest/article/leclerc-wins-dramatic-british-grand-prix-from-russell-and-hamilton-as-antonelli-suffers-issue.3bGl6laB38GIr1PfxJTNmY",
}

# Measured from the locally cached FastF1 weather samples. This fallback keeps
# Australia's weather panel populated if Streamlit is holding an older cached
# session object that was loaded before weather data was requested.
WEATHER_FALLBACKS = {
    "Australian Grand Prix": {
        "available": True,
        "rain_recorded": False,
        "rain_samples": 0,
        "samples": 148,
        "air_temp": 24.23445945945946,
        "track_temp": 36.134459459459464,
        "humidity": 53.972972972972975,
        "wind_speed": 2.5614864864864866,
    },
}

# Only incidents confirmed by official Formula 1 reporting are included here.
# Timing data can show that a car stopped, but it cannot identify a failed part.
RETIREMENT_REPORTS = {
    "Canadian Grand Prix": {
        "driver": "George Russell",
        "lap": 30,
        "category": "Technical · power unit",
        "cause": "Official Formula 1 reporting says Russell lost power and stopped on track while fighting at the front.",
        "sequence": "The loss of power occurred during the Grand Prix lead fight. Russell brought the car to a stop on the circuit, and its recovery caused a Virtual Safety Car period.",
        "impact": "The retirement ended his race before the strategy could be completed, so it is classified as a reliability outcome—not an unsuccessful tyre strategy.",
        "source": "https://www.formula1.com/en/latest/article/antonelli-wins-dramatic-canadian-grand-prix-as-russell-retires-amid-thrilling-mercedes-battle.MzvclJaqCidlYMUXonuDq",
    },
    "Barcelona Grand Prix": {
        "driver": "Kimi Antonelli",
        "lap": 62,
        "category": "Technical · power unit",
        "cause": "Mercedes and official Formula 1 reporting identified a power-unit issue after Antonelli stopped late in the race.",
        "sequence": "The problem appeared near the end of the 66-lap race. Antonelli stopped on the circuit after completing 62 timing laps, only a few laps before the scheduled finish.",
        "impact": "He retired only a few laps from the finish while running near the front. The result reflects a mechanical failure rather than proof that the tyre strategy was poor.",
        "source": "https://www.formula1.com/en/latest/article/what-the-teams-said-race-day-in-barcelona-catalunya-2026.4fWikDvJzMjVCrHCUNG4Hr",
    },
}

OFFICIAL_EVENT_MEDIA = {
    "Australian Grand Prix": {"slug": "australia", "detail": "The official event page includes Radio Rewind, top onboard moments, the Mercedes double-stack pit stop, and the top-three cool-down-room conversation."},
    "Chinese Grand Prix": {"slug": "china", "detail": "The official event hub is the safest source for available race highlights and selected broadcast radio from Antonelli’s first Grand Prix victory and Russell’s second place."},
    "Japanese Grand Prix": {"slug": "japan", "detail": "The official page includes Radio Rewind, top onboard moments, and a separate video containing every driver’s broadcast as they crossed the finish line."},
    "Miami Grand Prix": {"slug": "miami", "detail": "Formula 1 published a 12-minute Unheard Radio feature about the Mercedes strategy calls behind Antonelli’s successful undercut of Lando Norris."},
    "Canadian Grand Prix": {"slug": "canada", "detail": "The official page includes Radio Rewind and a dedicated Mercedes Battle of Montreal feature. Broadcast reporting also covered the drivers’ tense Sprint messages and their later discussion with Toto Wolff."},
    "Monaco Grand Prix": {"slug": "monaco", "detail": "The official event page includes Radio Rewind and top onboard moments. No separate Mercedes-only radio feature was verified during this review."},
    "Barcelona Grand Prix": {"slug": "barcelona-catalunya", "detail": "The official event page includes Radio Rewind. It is the verified place to check for selected Antonelli and Russell broadcasts around the strategy and Antonelli’s late retirement."},
    "Austrian Grand Prix": {"slug": "austria", "detail": "The official event hub contains the licensed race videos available for Russell’s win and Antonelli’s third place. No separate Mercedes-only radio feature was verified during this review."},
    "British Grand Prix": {"slug": "great-britain", "detail": "The official event hub contains the licensed race videos available for Russell’s podium and Antonelli’s difficult finish. No separate Mercedes-only radio feature was verified during this review."},
}

MIAMI_UNHEARD_RADIO = "https://www.formula1.com/en/video/unheard-radio-the-strategy-behind-kimi-antonellis-miami-win.1865806734969814144"
JAPAN_FINISH_RADIO = "https://www.formula1.com/en/video/2026-japanese-grand-prix-every-driver-over-the-line.1860994564514557477"
CANADA_SPRINT_COMMUNICATION = "https://www.formula1.com/en/latest/article/antonelli-explains-chat-with-russell-and-wolff-after-canada-sprint-clash-as-he-sets-out-aim-for-sundays-race.5yHnM0Go6DhPwenOoUiQIF"

# Race-specific communication subjects are limited to topics supported by the
# official event coverage and reports linked in the section. A direct line is
# included only when Formula 1 published it in text.
TEAM_RADIO_CONTEXT = {
    "Australian Grand Prix": {
        "Kimi Antonelli": "The garage discussion centred on Mercedes calling both cars in during the Virtual Safety Car, completing the double-stack safely, and managing Antonelli’s one-stop route through the final phase. The timing of the call moved both Mercedes cars onto the strategy that produced the team’s one-two finish.",
        "George Russell": "The discussion centred on responding after losing the lead at the start, then taking the Virtual Safety Car opportunity to pit as part of Mercedes’ double-stack. From there, the garage managed Russell’s tyre life and gap information through the one-stop route to victory.",
    },
    "Chinese Grand Prix": {
        "Kimi Antonelli": "The garage discussion concerned recovering the lead before the end of Lap 2, protecting track position through the Safety Car pit-stop cycle, and managing the Medium-to-Hard strategy. Late in the race, the team also had to monitor Antonelli’s Turn 14 lock-up while he controlled the gap to Russell.",
        "George Russell": "The communication centred on the matching Medium-to-Hard strategy, tyre wear, and the gap to Antonelli. Official reporting identifies increasing tyre-wear difficulty late in the race, so the garage’s task was to preserve second place rather than claim that Russell had enough tyre life for a successful attack.",
    },
    "Japanese Grand Prix": {
        "Kimi Antonelli": "The decisive discussion was the Safety Car pit opportunity after Oliver Bearman’s crash. Mercedes brought Antonelli in from the provisional lead and he rejoined first. The garage then prepared him for the restart and tyre management; he held the lead and built the winning gap.",
        "George Russell": "Russell had stopped just before the Safety Car and was frustrated by the timing. Toto Wolff encouraged him to “see what you can do from here”. Before the restart Russell asked whether Antonelli would “go in the place we trained”, and his engineer replied that they were “not sure”.",
    },
    "Miami Grand Prix": {
        "Kimi Antonelli": "Formula 1’s Unheard Radio feature follows the pit-wall discussion and timing of the undercut on Lando Norris that moved Antonelli into the lead.",
        "George Russell": "The available race coverage places his communication in the context of tyre management, traffic, and completing his measured strategy to fourth place.",
    },
    "Canadian Grand Prix": {
        "Kimi Antonelli": "During the lead fight, Mercedes instructed Antonelli to return a position after he ran wide. He responded, “Why mate, he pushed me off and I was already ahead?” but followed the instruction and gave the place back. After Russell stopped, the garage used the Virtual Safety Car to fit medium tyres and informed Antonelli as he emerged with the lead intact.",
        "George Russell": "The garage discussion centred on the repeated position changes and close fight with Antonelli. The exchange then changed abruptly from race management to a technical emergency when Russell lost power on Lap 30 and stopped on track; the radio context therefore ends with a confirmed reliability failure rather than a completed strategy call.",
    },
    "Monaco Grand Prix": {
        "Kimi Antonelli": "The garage guided Antonelli through Safety Car and red-flag interruptions while he controlled the lead. During the compulsory pit-lane passage, Mercedes had a delayed left-rear tyre change that reduced his advantage, so the later discussion focused on rebuilding the gap, preparing for the standing restart, and completing the fastest lap and victory.",
        "George Russell": "The discussion covered an initial five-second penalty for pit-lane speeding and the later drive-through because that penalty was not served correctly. Russell said he had activated and released the limiter correctly and reported that the team had identified a software issue. He summarized the consequence as going from a likely P3 to no points after the additional drive-through.",
    },
    "Barcelona Grand Prix": {
        "Kimi Antonelli": "The garage managed Antonelli’s pace as he closed on and passed Russell late in the race, before the conversation changed to the confirmed power-unit problem that stopped his car. Because he retired only a few laps from the finish, the final exchange belongs to reliability management rather than tyre strategy.",
        "George Russell": "The garage discussion covered Mercedes’ two-stop plan and a difficult final stint. Mercedes later explained that an incorrect balance adjustment at the last stop left the car heavily oversteery, adding car-balance management to the tyre and gap information as Russell completed the race in second.",
    },
    "Austrian Grand Prix": {
        "Kimi Antonelli": "Official Radio Rewind provides the selected broadcast messages around tyre management and completing the Mercedes double-podium result in third place.",
        "George Russell": "Official Radio Rewind provides the selected broadcast messages around controlling the lead and completing his second victory of the season.",
    },
    "British Grand Prix": {
        "Kimi Antonelli": "The communication context is managing a difficult final phase affected by car problems; no exact driver line is published in the project’s verified text sources.",
        "George Russell": "The communication context is the close fight at the front and managing the race to second place; no exact driver line is published in the project’s verified text sources.",
    },
}

# Driver-specific context is included only where official reporting verifies it.
DRIVER_EVENT_NOTES = {
    "Australian Grand Prix": {
        "George Russell": "Russell recovered from losing the lead at the start, used Mercedes’ Virtual Safety Car double-stack, and completed a one-stop route to victory.",
        "Kimi Antonelli": "Antonelli dropped places at the start, recovered through the field, and completed the Mercedes one-two finish.",
    },
    "Chinese Grand Prix": {
        "Kimi Antonelli": "Antonelli converted pole position into his first Formula 1 Grand Prix victory while managing the car and tyres to the finish.",
        "George Russell": "Russell completed the same recorded Medium-to-Hard strategy route and finished second behind his team-mate.",
    },
    "Japanese Grand Prix": {
        "Kimi Antonelli": "Antonelli stopped during the Safety Car triggered by Oliver Bearman’s heavy crash and emerged with a strategic advantage before winning. The crash did not involve his Mercedes, but its neutralisation affected his pit timing.",
        "George Russell": "Russell had stopped immediately before the Safety Car triggered by Oliver Bearman’s crash. The timing of that collision-related neutralisation worked against his race position; his Mercedes was not involved in the crash.",
    },
    "Miami Grand Prix": {
        "Kimi Antonelli": "Mercedes used an undercut attempt against Lando Norris. The fresh-tyre timing moved Antonelli into the lead, which he retained to the finish.",
        "George Russell": "Russell’s cards below focus on his measured fourth-place race, tyre sequence, stops, pace, and consistency; no verified collision involving his car is recorded here.",
    },
    "Canadian Grand Prix": {
        "Kimi Antonelli": "Antonelli took part in the close Mercedes lead fight and continued to the victory after Russell retired. The Grand Prix battle between the Mercedes drivers was reported as close but clean.",
        "George Russell": "Russell fought Antonelli for the lead until a confirmed loss of power ended his race on Lap 30. His retirement was technical, not collision damage.",
    },
    "Monaco Grand Prix": {
        "Kimi Antonelli": "Antonelli converted his race into victory on Monaco’s narrow street circuit. No verified collision involving his Mercedes is included in this review.",
        "George Russell": "Russell’s cards describe his measured race distance, result, tyre sequence, stops, pace, and consistency. No collision impact is claimed without a verified source.",
    },
    "Barcelona Grand Prix": {
        "Kimi Antonelli": "Antonelli stopped late with a confirmed power-unit issue. The retirement was technical rather than the result of a collision.",
        "George Russell": "Russell reached the finish in second place. No verified collision involving his Mercedes is included in this review.",
    },
    "Austrian Grand Prix": {
        "George Russell": "Russell converted his race into victory. No verified collision involving his Mercedes is included in this review.",
        "Kimi Antonelli": "Antonelli completed the Mercedes double-podium result in third place. No verified collision involving his car is included in this review.",
    },
    "British Grand Prix": {
        "George Russell": "Russell finished second after a close fight at the front. No verified collision involving his Mercedes is included in this review.",
        "Kimi Antonelli": "Antonelli reached the finish after late car problems affected his result; this is treated as a technical-performance issue, not collision damage.",
    },
}

# Only penalties and record achievements already verified for this project are
# listed here. Ordinary timing data cannot reliably identify their cause.
PENALTY_REPORTS = {
    "Monaco Grand Prix": {
        "George Russell": "Russell received a drive-through penalty during the race.",
    },
}

RECORD_REPORTS = {
    "Chinese Grand Prix": {
        "Kimi Antonelli": (
            "Antonelli became the youngest Grand Prix polesitter in Formula 1 history, taking the record at "
            "19 years, 6 months and 17 days."
        ),
    },
    "Japanese Grand Prix": {
        "Kimi Antonelli": (
            "Victory moved Antonelli to the top of the Drivers’ Championship, making him the youngest championship "
            "leader in Formula 1 history."
        ),
    },
    "Miami Grand Prix": {
        "Kimi Antonelli": (
            "Antonelli became the first Formula 1 driver to convert each of his first three Grand Prix pole positions "
            "into three consecutive victories."
        ),
    },
    "Monaco Grand Prix": {
        "Kimi Antonelli": (
            "At 19 years, 9 months and 13 days, Antonelli became the youngest winner of the Monaco Grand Prix."
        ),
    },
}

st.set_page_config(page_title="Mercedes F1 Strategy Analyzer", page_icon="🏁", layout="wide")

# The selected driver controls the dashboard accent color on every rerun.
active_choice = st.session_state.get("driver_choice", "Kimi Antonelli")
active_event = st.session_state.get("event_choice", "Canadian Grand Prix")
active_circuit = CIRCUIT_NAMES.get(active_event, "Circuit information unavailable")
accent = "#00A19C" if active_choice == "George Russell" else "#006CFF"
accent_soft = "#E8F8F7" if active_choice == "George Russell" else "#EAF2FF"
card_accent = "#75D6D2" if active_choice == "George Russell" else "#6EC6FF"
header_logo_path = Path(__file__).parent / "assets" / "mercedes-amg-petronas-logo-transparent.png"
header_logo_data = base64.b64encode(header_logo_path.read_bytes()).decode("ascii")
partner_logo_path = Path(__file__).parent / "assets" / "mercedes-partner-logos-transparent.png"
partner_logo_data = base64.b64encode(partner_logo_path.read_bytes()).decode("ascii")
secondary_partner_logo_path = Path(__file__).parent / "assets" / "mercedes-partner-logos-secondary.png"
secondary_partner_logo_data = base64.b64encode(secondary_partner_logo_path.read_bytes()).decode("ascii")
analyzed_choice = st.session_state.get("analyzed_driver")
pattern_variant = (
    "george" if analyzed_choice == "George Russell" else
    "kimi" if analyzed_choice == "Kimi Antonelli" else "home"
)
pattern_path = Path(__file__).parent / "assets" / f"mercedes-star-overlay-{pattern_variant}.png"
pattern_data = base64.b64encode(pattern_path.read_bytes()).decode("ascii")

# Clean Mercedes-inspired presentation layer.
st.markdown(
    f"""
    <style>
    :root {{ --accent: {accent}; --accent-soft: {accent_soft}; --card-accent: {card_accent}; --ink: #101820; }}
    .stApp {{
        color: var(--ink);
        background:
            linear-gradient(90deg,
                rgba(244,247,248,0) 0%,
                rgba(244,247,248,.18) 8%,
                rgba(244,247,248,.78) 18%,
                rgba(244,247,248,.97) 30%,
                rgba(244,247,248,.99) 50%,
                rgba(244,247,248,.97) 70%,
                rgba(244,247,248,.78) 82%,
                rgba(244,247,248,.18) 92%,
                rgba(244,247,248,0) 100%),
            url("data:image/png;base64,{pattern_data}") center top / 300px auto repeat,
            linear-gradient(90deg,transparent 0 3.2%,rgba(0,161,156,.42) 3.2% calc(3.2% + 2px),transparent calc(3.2% + 2px) 96.8%,rgba(0,108,255,.34) 96.8% calc(96.8% + 2px),transparent calc(96.8% + 2px)),
            radial-gradient(circle at 4% 17%,color-mix(in srgb,var(--accent) 16%,transparent) 0,transparent 18rem),
            radial-gradient(circle at 96% 72%,rgba(0,161,156,.13) 0,transparent 21rem),
            repeating-linear-gradient(135deg,rgba(16,24,32,.026) 0 1px,transparent 1px 22px),
            repeating-linear-gradient(90deg,transparent 0 47px,rgba(16,24,32,.018) 48px),
            #f4f7f8;
        background-attachment:fixed;
    }}
    [data-testid="stHeader"] {{ display:none !important; height:0 !important; }}
    [data-testid="stToolbar"], [data-testid="stDecoration"] {{ display:none !important; }}
    [data-testid="stSidebar"] {{ background: #f6f8fa; border-right: 1px solid #dfe5ea; }}
    .block-container {{ max-width: 1260px; padding:.75rem 2.25rem 6rem; background:#FFFFFF;
                        border-left:1px solid rgba(214,223,228,.78); border-right:1px solid rgba(214,223,228,.78);
                        box-shadow:0 0 48px rgba(16,24,32,.085); min-height:100vh; }}
    @media (max-width:1360px) {{
        .block-container {{ max-width:calc(100% - 4rem); padding-left:1.75rem; padding-right:1.75rem; }}
    }}
    @media (max-width:760px) {{
        .block-container {{ max-width:100%; padding:1.5rem 1rem 5rem; border:0; box-shadow:none; }}
    }}
    .stApp::before {{ content: ""; position: fixed; z-index: 999; inset: 0 0 auto 0; height: 5px;
                      background: linear-gradient(90deg, #101820 0 34%, #00A19C 34% 68%, var(--accent) 68%); }}
    .hero {{ background: linear-gradient(115deg, var(--accent-soft), #fff 64%); border: 1px solid #e2e8ed;
             border-left: 6px solid var(--accent); padding: 1.3rem 1.5rem; margin-bottom: 1.5rem;
             border-radius: 0 16px 16px 0; box-shadow: 0 8px 28px rgba(15,35,50,.06); }}
    .eyebrow {{ color: var(--accent); font-size: .72rem; font-weight: 800; letter-spacing: .14em; text-transform: uppercase; }}
    .hero-title-row {{ display:flex; align-items:center; gap:1rem; margin-top:.2rem; }}
    .project-logo {{ width:13rem; height:7.25rem; flex:0 0 13rem; object-fit:contain; background:transparent;
                     filter:none; }}
    .partner-logo-stack {{ position:absolute; z-index:2; right:1.8rem; top:2.55rem; width:24rem;
                           display:flex; flex-direction:column; align-items:stretch; gap:.45rem; opacity:.92;
                           filter:drop-shadow(0 3px 6px rgba(13,31,41,.09)); }}
    .partner-logo-stack img {{ display:block; width:100%; height:auto; object-fit:contain; background:transparent; }}
    .partner-logo-stack .partner-logos-secondary {{ width:96%; align-self:center; }}
    .hero-content {{ position:relative; z-index:3; padding-right:24rem; }}
    .hero h1 {{ margin: 0; color: #101820; font-size: clamp(1.6rem, 2.8vw, 2.45rem); letter-spacing: -.035em; line-height:1.08; }}
    @media (max-width:1050px) {{
        .partner-logo-stack {{ width:15rem; right:1.2rem; opacity:.72; }}
        .hero-content {{ padding-right:14rem; }}
    }}
    @media (max-width: 640px) {{
        .project-logo {{ width:7.5rem; height:4.35rem; flex-basis:7.5rem; }}
        .hero h1 {{ font-size:clamp(1.25rem,5.5vw,1.65rem); }}
        .partner-logo-stack {{ position:relative; inset:auto; width:100%; margin:.8rem 0 0; opacity:.82; }}
        .hero-content {{ padding-right:0; }}
    }}
    .hero p {{ color: #52616b; font-size: 1.12rem; margin: .3rem 0 0; }}
    .race-meta {{ display:flex; flex-wrap:wrap; gap:.55rem; margin-top:1rem; }}
    .race-meta span {{ padding:.28rem .65rem; border-radius:999px; background:#fff; border:1px solid #dfe5ea;
                       color:#4a5a64; font-size:.74rem; font-weight:700; letter-spacing:.02em; }}
    [data-testid="stMetric"] {{ background: #fff; border: 1px solid #dfe5ea; border-top: 4px solid var(--card-accent);
                                border-radius: 12px; padding: 1rem; min-height:112px; box-shadow: 0 5px 18px rgba(16,24,32,.05); }}
    [data-testid="stMetricLabel"] {{ color: #61717c; }}
    [data-testid="stMetricValue"] {{ color: #101820; font-size:clamp(1.25rem, 2vw, 1.85rem); white-space:normal; overflow-wrap:anywhere; }}
    .stats-grid {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:.8rem; margin:.2rem 0 .5rem; }}
    .stat-card {{ background:#fff; border:1px solid #dfe5ea; border-top:4px solid var(--accent); border-radius:10px;
                  padding:.72rem .82rem; box-shadow:0 4px 12px rgba(16,24,32,.045); min-height:0; }}
    .stat-card-label {{ color:#61717c; font-size:.86rem; font-weight:650; line-height:1.2; margin-bottom:.28rem; }}
    .stat-card-value {{ color:#101820; font-size:clamp(1.08rem,1.55vw,1.42rem); font-weight:650;
                        line-height:1.15; overflow-wrap:anywhere; }}
    @media (max-width:760px) {{ .stats-grid {{ grid-template-columns:repeat(2,minmax(0,1fr)); }} }}
    [data-testid="stSelectbox"] [role="group"] {{ background: #E7ECEF !important; border: 1px solid #C8D0D5 !important;
                                                    border-radius: 9px; box-shadow: 0 5px 14px rgba(16,24,32,.10); }}
    [data-testid="stSelectbox"] input {{ background: #E7ECEF !important; color: #101820 !important; -webkit-text-fill-color:#101820 !important; font-weight: 750; }}
    [data-testid="stSelectbox"] .react-aria-ComboBox button {{ background: #E7ECEF !important; color: #101820 !important; }}
    [data-testid="stSelectbox"] svg {{ color: #101820 !important; fill: #101820 !important; }}
    [data-baseweb="popover"] [role="listbox"],
    [data-baseweb="menu"], [role="listbox"] {{ background:#6EC6FF !important; border:1px solid #48AEE8 !important; }}
    [data-baseweb="popover"] [role="option"], [role="listbox"] [role="option"] {{
        background:#6EC6FF !important; color:#ffffff !important; -webkit-text-fill-color:#ffffff !important;
    }}
    [data-baseweb="popover"] [role="option"] *, [role="listbox"] [role="option"] * {{
        color:#ffffff !important; -webkit-text-fill-color:#ffffff !important;
    }}
    [data-baseweb="popover"] [role="option"]:hover,
    [data-baseweb="popover"] [role="option"][aria-selected="true"],
    [role="listbox"] [role="option"]:hover, [role="listbox"] [role="option"][aria-selected="true"] {{
        background:#48AEE8 !important; color:#ffffff !important;
    }}
    [data-testid="stSelectbox"] [data-testid="stTooltipIcon"] {{ background:#E7ECEF !important; color:#101820 !important;
                                                                   border:1px solid #C8D0D5 !important; border-radius:50% !important; }}
    [data-testid="stSelectbox"] [data-testid="stTooltipIcon"] svg {{ color:#101820 !important; fill:#101820 !important; }}
    [data-baseweb="tooltip"], [role="tooltip"], [data-testid="stTooltipContent"] {{
        background:#6EC6FF !important; background-color:#6EC6FF !important; color:#ffffff !important;
        border:1px solid #48AEE8 !important; border-radius:8px !important;
    }}
    [data-baseweb="tooltip"] > div, [role="tooltip"] > div, [data-testid="stTooltipContent"] > div {{
        background:#6EC6FF !important; background-color:#6EC6FF !important; color:#ffffff !important;
    }}
    [data-baseweb="tooltip"] *, [role="tooltip"] *, [data-testid="stTooltipContent"] * {{ color:#ffffff !important; }}
    [data-baseweb="tooltip"] svg, [role="tooltip"] svg {{ fill:#6EC6FF !important; color:#6EC6FF !important; }}
    button[aria-label^="Help for"] {{ color:#101820 !important; }}
    input, textarea {{ color: #101820 !important; }}
    div.stButton > button {{ background: var(--accent); color: white; border: 0; font-weight: 800; border-radius: 9px; min-height: 2.6rem; }}
    div.stButton > button p {{ color: white !important; }}
    div.stButton > button:hover {{ filter: brightness(.9); color: white; }}
    div.st-key-analyze_race button {{ min-height: 3.25rem !important; font-size: 1.05rem !important; }}
    .st-key-analyze_race button:hover {{
        background:#4CBB17 !important; color:#ffffff !important; filter:none !important;
        box-shadow:0 7px 18px rgba(76,187,23,.28) !important; transform:translateY(-1px);
    }}
    .st-key-analyze_race button:hover p {{ color:#ffffff !important; }}
    h1, h2, h3, p, label, [data-testid="stMarkdownContainer"] {{ color: #101820; }}
    h2 {{ margin-top: 2rem !important; letter-spacing: -.02em; }}
    .analysis-box {{ background: var(--accent-soft); border: 1px solid #dce5eb; border-left: 4px solid var(--accent);
                     border-radius: 10px; padding: 1.1rem 1.25rem; line-height: 1.65; color: #17242d; }}
    .reliability-box {{ border-radius:10px; padding:1.1rem 1.25rem; line-height:1.65; color:#17242d; }}
    .reliability-box.finish {{ background:#e8f7ec; border:1px solid #a9dcb5; border-left:4px solid #2e9d50; }}
    .reliability-box.retirement {{ background:#fdebec; border:1px solid #efb7bb; border-left:4px solid #d64550; }}
    .weather-box {{ background:#f4f5f6; border:1px solid #d7dde1; border-left:4px solid #aeb8bf;
                    border-radius:10px; padding:1.1rem 1.25rem; line-height:1.65; color:#17242d; }}
    .weather-box.kimi-weather {{ background:#f2f4f5; border-color:#d7dde1; border-left-color:#006CFF; }}
    .weather-box.george-weather {{ background:#f2f4f5; border-color:#d7dde1; border-left-color:#00A19C; }}
    .st-key-weather_neutralisations_kimi [data-testid="stMetric"],
    .st-key-weather_neutralisations_kimi [data-testid="stAlert"],
    .st-key-weather_neutralisations_kimi [data-testid="stAlert"] > div {{ background:#f2f4f5 !important; }}
    .st-key-weather_neutralisations_george [data-testid="stMetric"],
    .st-key-weather_neutralisations_george [data-testid="stAlert"],
    .st-key-weather_neutralisations_george [data-testid="stAlert"] > div {{ background:#f2f4f5 !important; }}
    .st-key-weather_neutralisations_kimi [data-testid="stMetric"],
    .st-key-weather_neutralisations_george [data-testid="stMetric"] {{ background:#f2f4f5 !important; border:1px solid #d7dde1;
                                                                          border-radius:10px; padding:.85rem 1rem; }}
    .st-key-weather_neutralisations_kimi [data-testid="stAlert"] {{ border-color:#8eb8ff !important; color:#17242d !important; }}
    .st-key-weather_neutralisations_george [data-testid="stAlert"] {{ border-color:#9eddd9 !important; color:#17242d !important; }}
    .event-card {{ background:#fff; border:1px solid #dfe5ea; border-top:4px solid #00A19C; border-radius:12px;
                   padding:1rem 1.1rem; min-height:150px; box-shadow:0 6px 20px rgba(16,24,32,.055); margin-bottom:.8rem; }}
    .single-field-comparison {{ display:block; width:100%; }}
    .single-field-comparison > h2 {{ margin-top:2rem !important; margin-bottom:1rem !important; color:#101820; }}
    .field-comparison-caption {{ margin:.65rem 0 0 !important; color:#66757e !important; font-size:.88rem !important;
                                 line-height:1.45 !important; }}
    .event-card.kimi-card {{ border-top-color:#6EC6FF; }}
    .event-card.george-card {{ border-top-color:#75D6D2; }}
    .event-lap {{ color:#006CFF; font-size:.7rem; font-weight:900; letter-spacing:.12em; text-transform:uppercase; }}
    .event-card.george-card .event-lap {{ color:#00A19C; }}
    .event-card h4 {{ color:#101820; margin:.28rem 0 .4rem; font-size:1.05rem; }}
    .event-card p {{ color:#42515a; margin:0; font-size:.91rem; line-height:1.55; }}
    [data-testid="stAlert"] {{ border-radius: 10px; }}
    [data-testid="stDataFrame"] {{ border: 1px solid #dfe5ea; border-radius: 10px; overflow: hidden; }}
    .strategy-field-table {{ width:100%; border-collapse:collapse; background:#fff; font-size:.86rem; }}
    .full-field-chart {{ width:100%; overflow:hidden; border:1px solid #cfd7dc; border-radius:12px;
                         background:#fff; box-shadow:0 5px 16px rgba(16,24,32,.05); }}
    .full-field-chart .strategy-field-table {{ margin:0; table-layout:fixed; border:0; }}
    .full-field-chart .strategy-field-table th {{ background:#101820; color:#fff; text-align:center;
                                                   vertical-align:middle; padding:.72rem .42rem; border-right:1px solid #34434b; }}
    .full-field-chart .strategy-field-table td {{ color:#101820; text-align:center; vertical-align:middle;
                                                   background:#fff; border:1px solid #d7dde1;
                                                   padding:.62rem .42rem; overflow-wrap:anywhere; }}
    .full-field-chart.field-kimi .strategy-field-table th {{ background:#006CFF; color:#fff; border-color:#0055c9; }}
    .full-field-chart.field-george .strategy-field-table th {{ background:#00A19C; color:#fff; border-color:#007f7b; }}
    .full-field-chart .strategy-field-table td:first-child {{ background:#f4f5f6; color:#101820; font-weight:700; }}
    .full-field-chart.compact-driver-grid {{ border-radius:0; box-shadow:none; }}
    .full-field-chart.compact-driver-grid.field-kimi .strategy-field-table th {{ background:#6EC6FF; color:#101820; border-color:#55aee5; }}
    .full-field-chart.compact-driver-grid.field-george .strategy-field-table th {{ background:#75D6D2; color:#101820; border-color:#58bbb7; }}
    .full-field-chart.compact-driver-grid .strategy-field-table td,
    .full-field-chart.compact-driver-grid .strategy-field-table td:first-child {{ background:#fff; color:#101820; }}
    .stint-summary-table {{ width:100%; table-layout:fixed; border-collapse:collapse; background:#f4f5f6;
                            border:1px solid #dfe5ea; border-radius:10px; overflow:hidden; }}
    .stint-summary-table th {{ background:#101820; color:#101820; text-align:center; vertical-align:middle;
                              padding:.72rem .45rem; font-size:.88rem; }}
    .stint-summary-table td {{ color:#101820; text-align:center; vertical-align:middle;
                              background:#f4f5f6; border-bottom:1px solid #d7dde1; padding:.68rem .45rem; }}
    .data-review-table {{ width:100%; border-collapse:collapse; background:#f4f5f6;
                          border:1px solid #dfe5ea; border-radius:10px; overflow:hidden; font-size:.84rem; }}
    .data-review-table th {{ background:#101820; color:#101820; text-align:center; vertical-align:middle;
                            padding:.7rem .42rem; white-space:normal; }}
    .data-review-table td {{ color:#101820; text-align:center; vertical-align:middle;
                            background:#f4f5f6; border-bottom:1px solid #d7dde1; padding:.65rem .42rem; }}
    .driver-kimi th {{ background:#6EC6FF; }}
    .driver-george th {{ background:#75D6D2; }}
    .position-divider {{ width:100%; height:1px; background:#101820; margin:.35rem 0 1rem; }}
    .section-divider {{ width:100%; height:1px; background:#101820; margin:1.15rem 0 1.35rem; }}
    .table-title-gap {{ height:.55rem; }}
    .stint-insight-gap {{ height:2rem; }}
    .matched-chart-title {{ color:#101820; font-size:1.75rem; font-weight:600; line-height:1.2;
                            letter-spacing:-.02em; margin:2rem 0 .5rem; }}
    .compact-data-table {{ width:100%; table-layout:fixed; border-collapse:collapse; background:#fff;
                           border:1px solid #d7dde1; font-size:.88rem; }}
    .compact-data-table th {{ background:#f1f3f4; color:#101820; text-align:center !important;
                              vertical-align:middle; padding:.68rem .45rem; border:1px solid #d7dde1; }}
    .compact-data-table.compact-kimi th {{ background:#6EC6FF; }}
    .compact-data-table.compact-george th {{ background:#75D6D2; }}
    .compact-data-table td {{ background:#fff; color:#101820; text-align:center !important;
                              vertical-align:middle; padding:.65rem .45rem; border:1px solid #d7dde1; }}
    .help-intro {{ background: white; border: 1px solid #dfe5ea; border-radius: 10px; padding: .8rem; font-size: .9rem; }}
    div[data-testid="stPopover"] {{ position: fixed; right: 1.5rem; bottom: 1.35rem; z-index: 1000; width: auto; }}
    div[data-testid="stPopover"] > button {{ background: #101820 !important; color: #fff !important; border: 1px solid #263842 !important;
                                             border-radius: 999px !important; min-height: 3.2rem; padding: 0 1.25rem;
                                             box-shadow: 0 12px 30px rgba(16,24,32,.24); font-weight: 800; }}
    div[data-testid="stPopover"] > button:hover {{ transform: translateY(-2px); border-color:#00A19C !important; }}
    div[data-testid="stPopover"] > div > button p {{ color: #fff !important; }}
    div[data-testid="stPopover"] > div > button svg,
    div[data-testid="stPopover"] > div > button span {{ color: #fff !important; fill: #fff !important; }}
    div[data-testid="stPopover"] > div > button [data-testid="stIconMaterial"] {{ display: none !important; }}
    [data-testid="stPopoverBody"], [data-baseweb="popover"], div[role="dialog"] {{
        background: #ffffff !important; color: #101820 !important;
    }}
    [data-testid="stPopoverBody"] p, [data-testid="stPopoverBody"] label,
    [data-testid="stPopoverBody"] h1, [data-testid="stPopoverBody"] h2,
    [data-testid="stPopoverBody"] h3, [data-baseweb="popover"] p,
    [data-baseweb="popover"] label, [data-baseweb="popover"] h3 {{ color: #101820 !important; }}
    [data-testid="stPopoverBody"] input, [data-baseweb="popover"] input,
    div[role="dialog"] input {{ background: #ffffff !important; color: #101820 !important;
                                -webkit-text-fill-color: #101820 !important; border: 1px solid #9eabb3 !important; }}
    [data-testid="stPopoverBody"] input::placeholder, [data-baseweb="popover"] input::placeholder {{
        color: #687780 !important; opacity: 1 !important;
    }}
    [data-testid="stPopoverBody"] [data-testid="stChatMessage"],
    [data-baseweb="popover"] [data-testid="stChatMessage"] {{ background: #f4f7f8 !important;
                                                               border: 1px solid #dfe5e8; border-radius: 10px; }}
    [data-testid="stPopoverBody"] [data-testid="stFormSubmitButton"] button,
    [data-baseweb="popover"] [data-testid="stFormSubmitButton"] button,
    div[role="dialog"] [data-testid="stFormSubmitButton"] button {{
        background: #00A19C !important; border: 1px solid #008C87 !important; color: #ffffff !important;
        font-weight: 800 !important; box-shadow: 0 5px 14px rgba(0,161,156,.22);
    }}
    [data-testid="stPopoverBody"] [data-testid="stFormSubmitButton"] button p,
    [data-baseweb="popover"] [data-testid="stFormSubmitButton"] button p,
    div[role="dialog"] [data-testid="stFormSubmitButton"] button p {{ color: #ffffff !important; }}
    [data-testid="stPopoverBody"] [data-testid="stFormSubmitButton"] button:hover,
    [data-baseweb="popover"] [data-testid="stFormSubmitButton"] button:hover {{ background: #008C87 !important; }}
    .st-key-open_strategy_assistant {{ position:fixed; right:1.5rem; bottom:1.35rem; z-index:1000; width:auto !important; }}
    .st-key-open_strategy_assistant button {{ background:#E7ECEF !important; color:#101820 !important; border:1px solid #C8D0D5 !important;
                                              border-radius:999px !important; min-height:3.2rem; padding:0 1.25rem;
                                              box-shadow:0 10px 24px rgba(16,24,32,.16); font-weight:800; }}
    .st-key-open_strategy_assistant button p,
    .st-key-open_strategy_assistant button span,
    .st-key-open_strategy_assistant button [data-testid="stMarkdownContainer"],
    .st-key-open_strategy_assistant button [data-testid="stIconMaterial"] {{ color:#101820 !important; fill:#101820 !important; }}
    .st-key-open_strategy_assistant button,
    .st-key-open_strategy_assistant button * {{ color:#101820 !important; -webkit-text-fill-color:#101820 !important; }}
    .st-key-open_strategy_assistant button:hover {{ background:#D8E0E4 !important; color:#101820 !important; border-color:#AEB9C0 !important; }}
    [data-testid="stDialog"] > div, [data-testid="stDialog"] section {{ background:#fff !important; color:#101820 !important; }}
    [data-testid="stDialog"] section {{ border-radius:18px !important; box-shadow:0 24px 70px rgba(16,24,32,.22) !important; }}
    [data-testid="stDialog"] [data-testid="stDialogHeader"] {{ border-bottom:1px solid #e5e9ec; padding-bottom:.8rem; }}
    [data-testid="stDialog"] [data-testid="stDialogCloseButton"],
    [data-testid="stDialog"] button[aria-label="Close"] {{ background:#4CBB17 !important; color:#ffffff !important;
                                                            border-radius:50% !important; border:0 !important; }}
    [data-testid="stDialog"] [data-testid="stDialogCloseButton"] svg,
    [data-testid="stDialog"] button[aria-label="Close"] svg {{ color:#ffffff !important; fill:#ffffff !important; }}
    [data-testid="stDialog"] [data-testid="stDialogCloseButton"]:hover,
    [data-testid="stDialog"] button[aria-label="Close"]:hover {{ background:#3FA30F !important; }}
    [data-testid="stDialog"] p, [data-testid="stDialog"] label, [data-testid="stDialog"] h2,
    [data-testid="stDialog"] h3 {{ color:#101820 !important; }}
    [data-testid="stDialog"] input {{ background:#fff !important; color:#101820 !important; -webkit-text-fill-color:#101820 !important;
                                      min-height:3rem; border:1px solid #aeb9c0 !important; border-radius:12px !important;
                                      box-shadow:0 3px 12px rgba(16,24,32,.07) !important; }}
    [data-testid="stDialog"] input:focus {{ border-color:#00A19C !important; box-shadow:0 0 0 3px rgba(0,161,156,.14) !important; }}
    [data-testid="stDialog"] [data-testid="stFormSubmitButton"] button {{ background:#00A19C !important; color:#fff !important; }}
    [data-testid="stDialog"] [data-testid="stFormSubmitButton"] button p {{ color:#fff !important; }}
    [data-testid="stDialog"] .st-key-reset_strategy_chat {{ margin-top:1.15rem !important; margin-bottom:.55rem !important; }}
    /* Reliable phone-style alignment for the custom conversation bubbles. */
    [data-testid="stDialog"] [class*="st-key-chat_bubble_"] [data-testid="stMarkdownContainer"] {{
        width:fit-content !important; max-width:82% !important; padding:.68rem .9rem !important;
        background:#FFFFFF !important; border:1px solid #DDE5E9 !important;
        box-shadow:0 3px 10px rgba(16,24,32,.05) !important; color:#101820 !important;
    }}
    [data-testid="stDialog"] [class*="st-key-chat_bubble_user_"] [data-testid="stMarkdownContainer"] {{
        margin-left:auto !important; margin-right:0 !important; border-radius:17px 17px 5px 17px !important;
    }}
    [data-testid="stDialog"] [class*="st-key-chat_bubble_assistant_"] [data-testid="stMarkdownContainer"] {{
        margin-left:0 !important; margin-right:auto !important; border-radius:17px 17px 17px 5px !important;
    }}
    [data-testid="stDialog"] [class*="st-key-chat_bubble_"] [data-testid="stMarkdownContainer"] p {{
        margin:.12rem 0 !important; line-height:1.48 !important; color:#101820 !important;
    }}
    [data-testid="stDialog"] [data-testid="stChatMessage"] {{ background:#FFFFFF !important;
                                                               border:1px solid #DDE5E9 !important; border-radius:18px !important;
                                                               padding:.65rem .9rem !important; margin:.42rem 0 !important;
                                                               width:fit-content !important; max-width:84% !important;
                                                               box-shadow:0 3px 10px rgba(16,24,32,.045) !important;
                                                               transition:border-color .16s ease, box-shadow .16s ease !important; }}
    [data-testid="stDialog"] [data-testid="stChatMessage"] p {{ color:#101820 !important; line-height:1.48 !important;
                                                                  margin-bottom:.25rem !important; }}
    [data-testid="stDialog"] [data-testid="stChatMessage"] p:last-child {{ margin-bottom:0 !important; }}
    [data-testid="stDialog"] [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {{
        background:#FFFFFF !important; margin-left:auto !important; margin-right:0 !important;
        border-bottom-right-radius:5px !important;
    }}
    [data-testid="stDialog"] [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"]) {{
        background:#FFFFFF !important; margin-left:0 !important; margin-right:auto !important;
        border-bottom-left-radius:5px !important;
    }}
    [data-testid="stDialog"] [data-testid="stChatMessage"][aria-label="user"] {{ background:#FFFFFF !important; margin-left:auto !important; margin-right:0 !important; }}
    [data-testid="stDialog"] [data-testid="stChatMessage"][aria-label="assistant"] {{ background:#FFFFFF !important; margin-left:0 !important; margin-right:auto !important; }}
    [data-testid="stDialog"] [data-testid="stChatMessage"] [data-testid="stChatMessageAvatarUser"] {{ background:#101820 !important; }}
    [data-testid="stDialog"] [data-testid="stChatMessage"] [data-testid="stChatMessageAvatarAssistant"] {{ background:#00A19C !important; }}
    [data-testid="stDialog"] [data-testid="stChatMessage"] [data-testid*="stChatMessageAvatar"] {{
        width:1.85rem !important; height:1.85rem !important; flex:0 0 1.85rem !important;
    }}
    [data-testid="stDialog"] [data-testid="stChatInput"] {{ margin-top:.75rem !important; }}
    .typing-dots {{ display:flex; align-items:center; gap:.28rem; min-width:2.7rem; height:1.2rem; padding:.1rem .2rem; }}
    .typing-dots span {{ width:.43rem; height:.43rem; border-radius:50%; background:#687780;
                         animation:typing-bounce 1s infinite ease-in-out; }}
    .typing-dots span:nth-child(2) {{ animation-delay:.14s; }}
    .typing-dots span:nth-child(3) {{ animation-delay:.28s; }}
    @keyframes typing-bounce {{ 0%,60%,100% {{ transform:translateY(0); opacity:.45; }}
                                30% {{ transform:translateY(-.28rem); opacity:1; }} }}
    [data-testid="stDialog"] .st-key-close_strategy_assistant button {{ background:#eef2f4 !important; color:#35444d !important;
                                                                       border:1px solid #d1d9de !important; box-shadow:none !important; }}
    [data-testid="stDialog"] .st-key-close_strategy_assistant button p {{ color:#35444d !important; }}
    [data-testid="stDialog"] [class*="st-key-dialog_quick_question_"] button {{ background:#fff !important; color:#263842 !important;
                                                                                border:1px solid #d8e0e4 !important; text-align:left !important;
                                                                                justify-content:flex-start !important; box-shadow:none !important; }}
    [data-testid="stDialog"] [class*="st-key-dialog_quick_question_"] button p {{ color:#263842 !important; font-weight:650 !important; }}
    [data-testid="stDialog"] [class*="st-key-dialog_quick_question_"] button:hover {{ background:#E8F8F7 !important; border-color:#00A19C !important; }}
    .assistant-brand {{ display:flex; align-items:center; gap:.75rem; background:linear-gradient(110deg,#F4FBFA,#F3F7FF);
                        border:1px solid #dce5e9; border-radius:14px; padding:.8rem .9rem; margin-bottom:.65rem; }}
    .assistant-orb {{ width:2.25rem; height:2.25rem; border-radius:50%; display:grid; place-items:center; color:#fff;
                      background:linear-gradient(145deg,#00A19C,#006CFF); font-weight:900; box-shadow:0 5px 12px rgba(0,108,255,.18); }}
    .assistant-brand strong {{ display:block; color:#101820; font-size:.94rem; }}
    .assistant-brand span {{ display:block; color:#62717a; font-size:.76rem; margin-top:.08rem; }}

    /* Modern race-engineering visual system */
    html, body, [class*="css"] {{ font-family:Inter, ui-sans-serif, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }}
    .hero {{
        position:relative; overflow:hidden; padding:1.65rem 1.8rem 1.55rem;
        background:linear-gradient(118deg,var(--accent-soft) 0%,#F7FAFB 54%,#FFFFFF 100%);
        border:1px solid #DCE5E9; border-left:6px solid var(--accent);
        border-radius:4px 18px 18px 4px; box-shadow:0 16px 38px rgba(13,31,41,.10);
    }}
    .hero::after {{ content:""; position:absolute; width:24rem; height:24rem; right:-8rem; top:-13rem;
                    border:1px solid color-mix(in srgb,var(--accent) 14%,transparent); border-radius:50%;
                    box-shadow:0 0 0 3rem color-mix(in srgb,var(--accent) 3%,transparent),
                               0 0 0 7rem rgba(0,161,156,.025); pointer-events:none; }}
    .hero h1 {{ color:#101820 !important; font-weight:760; letter-spacing:-.048em; }}
    .hero p {{ color:#52616B !important; }}
    .hero .eyebrow {{ color:var(--accent) !important; }}
    .hero .race-meta span {{ background:rgba(255,255,255,.88); color:#3F505A; border-color:#D9E3E7;
                             backdrop-filter:blur(8px); }}
    .hero .project-logo {{ filter:drop-shadow(0 8px 14px rgba(13,31,41,.20)); }}
    h2 {{ position:relative; font-size:clamp(1.35rem,2vw,1.72rem) !important; font-weight:760 !important;
          letter-spacing:-.025em !important; margin-bottom:.95rem !important; }}
    h2::after {{ content:""; display:block; width:2.8rem; height:3px; margin-top:.42rem;
                 background:linear-gradient(90deg,var(--accent),#70E0D8); border-radius:999px; }}
    h3 {{ font-weight:730 !important; letter-spacing:-.018em !important; }}
    [data-testid="stMetric"] {{ border-radius:14px; border-color:#DCE4E8; box-shadow:0 8px 24px rgba(13,31,41,.065);
                                transition:transform .16s ease,box-shadow .16s ease,border-color .16s ease; }}
    [data-testid="stMetric"]:hover {{ transform:translateY(-2px); border-color:color-mix(in srgb,var(--accent) 42%,#DCE4E8);
                                      box-shadow:0 13px 30px rgba(13,31,41,.10); }}
    [data-testid="stPlotlyChart"] {{ background:#FFFFFF; border:1px solid #DDE5E9; border-radius:16px;
                                     padding:.35rem; box-shadow:0 9px 26px rgba(13,31,41,.06); overflow:hidden; }}
    .analysis-box,.weather-box,.reliability-box,.event-card {{ box-shadow:0 8px 24px rgba(13,31,41,.055); }}
    .event-card {{ border-radius:14px; padding:1.15rem 1.2rem; transition:transform .16s ease,box-shadow .16s ease; }}
    .event-card:hover {{ transform:translateY(-1px); box-shadow:0 12px 28px rgba(13,31,41,.085); }}
    .event-lap {{ letter-spacing:.13em !important; font-size:.7rem !important; }}
    div.stButton > button {{ border-radius:11px; box-shadow:0 7px 18px color-mix(in srgb,var(--accent) 22%,transparent);
                            transition:transform .15s ease,box-shadow .15s ease,background .15s ease; }}
    div.stButton > button:hover {{ transform:translateY(-1px); box-shadow:0 10px 24px rgba(20,43,54,.15); }}
    [data-testid="stSelectbox"] [role="group"] {{ min-height:3rem; border-radius:11px !important; box-shadow:0 6px 18px rgba(13,31,41,.07); }}
    [class*="st-key-section_help_"] button {{ width:1.55rem !important; min-width:1.55rem !important; height:1.55rem !important;
                                               min-height:1.55rem !important; padding:0 !important; border-radius:50% !important;
                                               background:#101820 !important; color:#FFFFFF !important; border:1px solid #101820 !important;
                                               box-shadow:0 2px 7px rgba(16,24,32,.16) !important;
                                               font-size:.78rem !important; }}
    [class*="st-key-section_help_"] button p {{ color:#FFFFFF !important; font-weight:750 !important; width:100% !important;
                                                 height:100% !important; display:grid !important; place-items:center !important;
                                                 line-height:1 !important; margin:0 !important; }}
    [class*="st-key-section_help_"] button:hover {{ background:var(--accent) !important; border-color:var(--accent) !important;
                                                     transform:translateY(-1px); }}
    [class*="st-key-section_help_"] button:hover p {{ color:#FFFFFF !important; }}
    button[aria-label^="Help for"] {{ background:#101820 !important; color:#FFFFFF !important; border-radius:50% !important;
                                       min-width:1.55rem !important; width:1.55rem !important;
                                       min-height:1.55rem !important; height:1.55rem !important; padding:.36rem !important;
                                       border:1px solid #101820 !important;
                                       box-shadow:0 2px 7px rgba(16,24,32,.16) !important; }}
    button[aria-label^="Help for"] svg {{ color:#FFFFFF !important; fill:#FFFFFF !important;
                                          width:.72rem !important; height:.72rem !important; }}
    [data-testid="stTooltipIcon"],
    [data-testid="stSelectbox"] [data-testid="stTooltipIcon"] {{ background:#101820 !important; color:#FFFFFF !important; border:1px solid #101820 !important;
                                     min-width:1.55rem !important; width:1.55rem !important; min-height:1.55rem !important;
                                     height:1.55rem !important; border-radius:50% !important; padding:.36rem !important;
                                     box-shadow:0 2px 7px rgba(16,24,32,.16) !important; }}
    [data-testid="stTooltipIcon"] svg,
    [data-testid="stSelectbox"] [data-testid="stTooltipIcon"] svg {{ color:#FFFFFF !important; fill:#FFFFFF !important;
                                         width:.72rem !important; height:.72rem !important; }}
    /* One exact circular shape for every contextual-help control. */
    [class*="st-key-section_help_"] button,
    button[aria-label^="Help for"],
    [data-testid="stTooltipIcon"],
    [data-testid="stTooltipIcon"] button,
    [data-testid="stSelectbox"] [data-testid="stTooltipIcon"],
    [data-testid="stSelectbox"] [data-testid="stTooltipIcon"] button {{
        box-sizing:border-box !important; inline-size:1.55rem !important; block-size:1.55rem !important;
        min-inline-size:1.55rem !important; min-block-size:1.55rem !important; max-inline-size:1.55rem !important;
        max-block-size:1.55rem !important; aspect-ratio:1 / 1 !important; border-radius:9999px !important;
        padding:0 !important; margin:0 !important; display:inline-grid !important; place-items:center !important;
        flex:0 0 1.55rem !important; overflow:hidden !important; background:#101820 !important;
        color:#FFFFFF !important; border:1px solid #101820 !important; box-shadow:0 2px 7px rgba(16,24,32,.16) !important;
    }}
    [class*="st-key-section_help_"] button p {{ width:auto !important; height:auto !important; margin:0 !important;
                                                 color:#FFFFFF !important; line-height:1 !important; }}
    [data-testid="stTooltipIcon"] svg,
    [data-testid="stTooltipIcon"] button svg,
    button[aria-label^="Help for"] svg {{ width:.68rem !important; height:.68rem !important;
                                          color:#FFFFFF !important; fill:#FFFFFF !important; }}
    /* Streamlit's native help SVG contains a circular path. Filling that path
       turned the intended question mark into a white dot, so draw a clear
       typographic question mark inside our shared black circle instead. */
    [data-testid="stTooltipIcon"] svg {{ display:none !important; }}
    [data-testid="stTooltipIcon"]::after {{
        content:"?" !important; color:#FFFFFF !important; font-size:.78rem !important;
        font-weight:800 !important; font-family:Arial,sans-serif !important;
        line-height:1 !important; display:block !important;
    }}
    button[aria-label^="Help for"]:not([data-testid="stTooltipIcon"]) svg {{ display:none !important; }}
    button[aria-label^="Help for"]:not([data-testid="stTooltipIcon"])::after {{
        content:"?" !important; color:#FFFFFF !important; font-size:.78rem !important;
        font-weight:800 !important; font-family:Arial,sans-serif !important; line-height:1 !important;
    }}
    [class*="st-key-driver_summary"] {{
        margin-top:-1rem; margin-bottom:.4rem; padding:1rem 1.05rem;
        background:#FFFFFF; border:1px solid #DCE5E9; border-top:5px solid var(--card-accent);
        border-radius:0 0 18px 18px; box-shadow:0 12px 32px rgba(13,31,41,.09);
    }}
    [class*="st-key-control_panel"] {{
        position:relative; z-index:1; padding:1rem 1.05rem 1.15rem; background:#FFFFFF;
        border:1px solid #DCE5E9; border-bottom:0; border-radius:18px 18px 0 0;
        box-shadow:0 8px 24px rgba(13,31,41,.055);
    }}
    [class*="st-key-driver_summary"] [data-testid="stImage"] {{
        height:100%; min-height:13.1rem; border-radius:12px; overflow:hidden;
        border:0; box-shadow:none; background:transparent;
    }}
    [class*="st-key-driver_summary"] [data-testid="stImage"] img {{
        width:100% !important; height:100% !important; min-height:13.1rem !important;
        object-fit:cover !important; object-position:center top !important;
    }}
    .driver-profile-layout {{ display:grid; grid-template-columns:minmax(235px,.82fr) 3.18fr; gap:1.35rem; align-items:stretch; }}
    .driver-profile-photo {{ min-height:100%; overflow:hidden; background:#00A19C; }}
    .driver-profile-photo img {{ display:block; width:100%; height:100%; min-height:25rem; object-fit:cover; object-position:center top; }}
    .driver-profile-details {{ min-width:0; display:flex; flex-direction:column; justify-content:center; }}
    .driver-profile-stats {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:.35rem 1rem; }}
    .driver-profile-stat {{ padding:.55rem .35rem; min-width:0; }}
    .driver-profile-stat .label {{ color:#485963; font-size:.83rem; margin-bottom:.15rem; }}
    .driver-profile-stat .value {{ color:#101820; font-size:clamp(1.2rem,2vw,1.75rem); line-height:1.15;
                                  overflow-wrap:anywhere; }}
    .strategy-race-photo {{ margin-top:1rem; border:1px solid #DCE5E9; background:#FFFFFF; overflow:hidden; }}
    .strategy-race-photo img {{ display:block; width:100%; height:16rem; object-fit:cover; object-position:center; }}
    .strategy-race-photo p {{ margin:0; padding:.58rem .75rem; color:#485963; font-size:.78rem; line-height:1.4; }}
    @media (max-width:800px) {{
        .driver-profile-layout {{ grid-template-columns:1fr; }}
        .driver-profile-photo img {{ height:auto; min-height:0; max-height:30rem; }}
        .driver-profile-stats {{ grid-template-columns:repeat(2,minmax(0,1fr)); }}
    }}
    [class*="st-key-driver_summary"] [data-testid="stMetric"] {{
        min-height:auto !important; padding:.48rem .6rem !important; background:transparent !important;
        border:0 !important; border-radius:0 !important; box-shadow:none !important; transform:none !important;
    }}
    [class*="st-key-driver_summary"] [data-testid="stMetric"]:hover {{
        transform:none !important; box-shadow:none !important; border:0 !important;
    }}
    [class*="st-key-driver_summary"] [data-testid="stMetricLabel"],
    [class*="st-key-driver_summary"] [data-testid="stMetricValue"],
    [class*="st-key-driver_summary"] .driver-profile-copy {{ font-family:inherit !important; }}
    .driver-profile-copy {{ margin:.05rem .35rem .55rem; padding-bottom:.65rem; border-bottom:1px solid #E4EAED; }}
    .driver-profile-copy h3 {{ margin:0 0 .2rem; font-size:1.25rem; color:#101820; }}
    .nationality-flag {{ display:inline-block; width:1.32em; height:.78em; margin-left:.22rem;
                         vertical-align:-.06em; border:1px solid rgba(16,24,32,.22); border-radius:0;
                         box-shadow:0 1px 2px rgba(16,24,32,.10); background-size:100% 100%; }}
    .flag-italy {{ background:linear-gradient(90deg,#009246 0 33.333%,#FFFFFF 33.333% 66.666%,#CE2B37 66.666%); }}
    .flag-uk {{ background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 60 36'%3E%3Cpath fill='%23012169' d='M0 0h60v36H0z'/%3E%3Cpath stroke='%23fff' stroke-width='7.2' d='M0 0l60 36M60 0L0 36'/%3E%3Cpath stroke='%23C8102E' stroke-width='4.2' d='M0 0l60 36M60 0L0 36'/%3E%3Cpath stroke='%23fff' stroke-width='12' d='M30 0v36M0 18h60'/%3E%3Cpath stroke='%23C8102E' stroke-width='7.2' d='M30 0v36M0 18h60'/%3E%3C/svg%3E"); }}
    .driver-profile-copy p {{ margin:0; color:#485963; line-height:1.48; font-size:.92rem; }}
    .strategy-field-table {{ border-collapse:separate !important; border-spacing:0 !important; overflow:hidden; }}
    .strategy-field-table thead th {{ font-size:.72rem !important; letter-spacing:.055em; text-transform:uppercase;
                                      padding:.82rem .72rem !important; }}
    .strategy-field-table tbody td {{ padding:.72rem !important; border-bottom:1px solid #E7ECEF !important; }}
    .strategy-field-table tbody tr:last-child td {{ border-bottom:0 !important; }}
    .full-field-chart,.compact-driver-grid {{ border-radius:14px !important; box-shadow:0 9px 26px rgba(13,31,41,.06); overflow:hidden; }}
    /* Driver colors belong in the table header, not as an extra outline. */
    .full-field-chart.field-kimi,
    .full-field-chart.field-george {{ border-top:1px solid #CFD7DC !important; }}
    .compact-data-table.compact-kimi,
    .compact-data-table.compact-george {{ border-top:1px solid #CFD7DC !important; }}
    /* Engineering charts and data grids use precise, square corners. */
    [data-testid="stPlotlyChart"],
    [data-testid="stPlotlyChart"] > div,
    .full-field-chart,
    .compact-driver-grid,
    .compact-data-table,
    .single-field-comparison,
    .strategy-field-table,
    .stint-summary-table,
    .data-review-table,
    [data-testid="stDataFrame"] {{ border-radius:0 !important; }}
    [data-testid="stPlotlyChart"] {{ border-top:1px solid #DDE5E9 !important; }}
    .st-key-weather_neutralisations_kimi [data-testid="stMetric"] {{ border-top:4px solid #6EC6FF !important; }}
    .st-key-weather_neutralisations_george [data-testid="stMetric"] {{ border-top:4px solid #75D6D2 !important; }}
    [data-testid="stMetric"] {{ border-top:5px solid var(--card-accent) !important; }}
    .section-divider {{ border-top-color:#D9E2E7 !important; margin-top:2.1rem !important; }}
    @media (prefers-reduced-motion:reduce) {{ * {{ scroll-behavior:auto !important; transition:none !important; animation:none !important; }} }}
    </style>
    <div class="hero"><div class="hero-content"><div class="eyebrow">Mercedes-AMG Petronas · Unofficial 2026 Season Intelligence</div><div class="hero-title-row"><img class="project-logo" src="data:image/png;base64,{header_logo_data}" alt="Mercedes-AMG Petronas Formula One Team logo"><h1>Mercedes F1 Strategy Analyzer</h1></div><p>{active_event} · {active_circuit} · Race strategy and performance</p><div class="race-meta"><span>2026 SEASON</span><span>FASTF1 TIMING</span><span>TYRE STRATEGY</span><span>RACE PACE</span></div></div><div class="partner-logo-stack"><img src="data:image/png;base64,{partner_logo_data}" alt="Mercedes team partner logos"><img class="partner-logos-secondary" src="data:image/png;base64,{secondary_partner_logo_data}" alt="Additional Mercedes team partner logos"></div></div>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource(show_spinner=False)
def get_session(event_name):
    return load_race_session(Path(__file__).parent / ".fastf1-cache", event_name)


@st.cache_data(show_spinner=False)
def chart_theme():
    return {
        "paper_bgcolor": "rgba(0,0,0,0)", "plot_bgcolor": "#ffffff",
        "font": {"color": "#000000"},
        "legend": {"font": {"color": "#000000"}, "title": {"font": {"color": "#000000"}}},
        "hoverlabel": {"font": {"color": "#000000"}, "bgcolor": "#ffffff", "bordercolor": "#00A19C"},
        "xaxis": {"gridcolor": "#e8edf0", "linecolor": "#00A19C", "zerolinecolor": "#cbd5db", "fixedrange": True,
                  "tickfont": {"color": "#000000"}, "title": {"font": {"color": "#000000"}}},
        "yaxis": {"gridcolor": "#e8edf0", "linecolor": "#00A19C", "zerolinecolor": "#cbd5db", "fixedrange": True,
                  "tickfont": {"color": "#000000"}, "title": {"font": {"color": "#000000"}}},
    }


def help_answer(question, current_data=None, conversation_history=None):
    """Answer dashboard questions while supporting conversational follow-ups."""
    text = " ".join(question.lower().strip().replace("?", "").split())
    if not text:
        return "I didn’t receive a question. Type anything you would like to know about Formula 1, the Canadian Grand Prix, a Mercedes driver, or one of the dashboard graphs."
    is_driver_data = isinstance(current_data, dict) and "driver" in current_data
    is_comparison_data = isinstance(current_data, dict) and all(name in current_data for name in DRIVERS)

    # Resolve natural follow-ups against the preceding user question. This
    # keeps the local guide conversational without sending data to an AI API.
    follow_up_phrases = (
        "go deeper", "tell me more", "expand on", "explain that", "say that differently",
        "reiterate", "give me an example", "why is that", "how so", "what do you mean",
    )
    previous_questions = [
        item["content"] for item in (conversation_history or [])[:-1]
        if item.get("role") == "user" and item.get("content", "").strip()
    ]
    if previous_questions and any(phrase in text for phrase in follow_up_phrases):
        previous = previous_questions[-1]
        base_answer = help_answer(previous, current_data, conversation_history=None)
        simple_request = "differently" in text or "reiterate" in text or "what do you mean" in text
        if simple_request:
            return (
                f"**Put more simply:** your previous question was about *{previous}*.\n\n{base_answer}\n\n"
                "The practical way to read this is to separate what the timing data directly records from the explanation we infer. "
                "Recorded laps, tyres, positions, and stops are evidence; a team’s private intention is not automatically proven by them."
            )
        topic = previous.lower()
        if any(word in topic for word in ("tyre", "tire", "stint", "degradation")):
            deeper = (
                "A deeper tyre analysis compares stint length, representative average pace, lap-time spread, and the direction of the "
                "pace trend. Those measurements still combine tyre condition with fuel burn, traffic, weather, track evolution, and car management."
            )
        elif any(word in topic for word in ("lap", "pace", "graph", "consistency")):
            deeper = (
                "A deeper pace reading looks for sustained patterns rather than one isolated lap: baseline speed, variability, pit and "
                "neutralisation spikes, and whether the trend continues across several representative laps."
            )
        elif any(word in topic for word in ("strategy", "pit", "undercut", "overcut")):
            deeper = (
                "A strategy decision balances tyre life, traffic after the stop, pit-lane loss, rival reactions, weather risk, Safety Cars, "
                "and the probability of reaching the finish. The fastest theoretical route is not always the lowest-risk race plan."
            )
        else:
            deeper = (
                "To go deeper, separate the question into cause, evidence, trade-offs, and uncertainty. Motorsport decisions rarely have "
                "one cause: performance, safety, rules, reliability, and rival behaviour interact."
            )
        return f"**Building on your previous question:**\n\n{base_answer}\n\n**Deeper analysis:** {deeper}"

    if any(term in text for term in ("what if", "hypothetical", "imagine", "suppose", "could racing", "would f1")):
        data_context = ""
        if is_driver_data:
            data_context = (
                f" For the selected example, {current_data['driver']} recorded {current_data['pit_stops']} stop"
                f"{'s' if current_data['pit_stops'] != 1 else ''}, representative pace of {current_data['average_lap']}, "
                f"and a fastest lap of {current_data['fastest_lap']}."
            )
        return (
            "**A useful way to test that hypothetical** is to change one assumption at a time, then examine pace, tyre life, traffic, "
            "pit loss, reliability, safety, and how rivals might respond. A different choice changes the conditions that produced the "
            f"original data, so the result should be expressed as a scenario rather than a guaranteed prediction.{data_context}"
        )
    if any(term in text for term in ("meaning of racing", "why do people race", "fairness", "ethics", "human element", "pressure", "teamwork", "innovation")):
        return (
            "Motorsport is more than a search for the fastest lap. It is a controlled contest between human judgement, engineering, "
            "preparation, risk, and rules. Fairness comes from applying the same regulations and procedures, while innovation comes from "
            "finding better solutions inside those limits. The human element remains central because drivers and teams must make incomplete, "
            "high-pressure decisions whose quality cannot be reduced to one statistic."
        )
    if "difference between" in text or "compare" in text:
        if "drs" in text and "ers" in text:
            return (
                "**DRS and ERS solve different problems.** DRS changes the rear-wing configuration in permitted zones to reduce drag. "
                "ERS is the car’s energy-recovery and deployment system: it stores recovered energy and uses electrical power as part of "
                "the hybrid power unit. DRS is primarily an aerodynamic overtaking aid; ERS affects acceleration, energy management, and lap deployment."
            )
        if "undercut" in text and "overcut" in text:
            return (
                "An **undercut** stops first and tries to use fresher tyres before a rival pits. An **overcut** stays out and tries to gain "
                "time through clear air, tyre performance, or the rival’s slow warm-up. Their success depends on pit loss, traffic, tyre warm-up, "
                "degradation, and the size of the existing gap."
            )
        if "qualifying" in text and "race" in text:
            return (
                "Qualifying rewards the quickest legal lap and determines the grid; a race rewards completing the full distance first. "
                "Qualifying emphasizes tyre preparation, track position, and peak performance, while racing adds tyre life, traffic, pit strategy, "
                "reliability, energy management, and changing conditions."
            )
    if "drs" in text:
        return (
            "**DRS** is the Drag Reduction System. In permitted conditions and designated zones, a flap in the rear wing opens to reduce "
            "drag and improve straight-line speed. Race control and the regulations determine when it can be used; it does not automatically "
            "complete an overtake because braking, positioning, grip, and the rival’s speed still matter."
        )
    if any(term in text for term in ("ers", "energy recovery", "battery deployment", "mgu-k")):
        return (
            "The hybrid energy system recovers energy that would otherwise be lost, stores it, and deploys electrical power strategically. "
            "Drivers and software balance attack, defence, lap time, battery state, and reliability. A car can therefore be quick overall yet "
            "temporarily vulnerable if it has less energy available at a particular point on the circuit."
        )
    if "parc ferme" in text or "parc fermé" in text:
        return (
            "**Parc fermé** rules restrict which setup and component changes teams may make after the relevant competitive session begins. "
            "The purpose is to prevent teams from using completely different configurations for qualifying and the race. Exact permitted work "
            "depends on the current sporting and technical regulations."
        )
    if any(term in text for term in ("graining", "blistering", "tyre temperature", "tire temperature", "warm up tyres", "warm up tires")):
        return (
            "Tyres work best inside an operating-temperature range. Too little temperature can reduce grip; excessive temperature can accelerate "
            "damage or performance loss. **Graining** involves material moving across the tread surface, while **blistering** is associated with "
            "overheating beneath the surface. Timing trends can suggest a problem but cannot diagnose the tyre physically."
        )
    if any(term in text for term in ("brake balance", "brake bias", "lock up", "lock-up")):
        return (
            "Brake balance controls how braking force is distributed between the front and rear. More front bias can increase stability but may "
            "encourage front locking; more rear bias can help rotation but may make the rear less stable. Drivers adjust it as fuel, tyres, corners, "
            "and grip conditions change."
        )
    if "red flag" in text or "restart" in text:
        return (
            "A red flag suspends the session because continuing is unsafe or impractical. Cars follow race-control instructions and may return to "
            "the pit lane. The restart procedure, permitted work, tyre rules, and timing treatment depend on the regulations and circumstances; "
            "strategically, a stoppage can erase gaps and change the value of earlier pit stops."
        )
    if any(term in text for term in ("good driver", "great driver", "driver skill", "best driver")):
        return (
            "A strong racing driver combines raw speed with consistency, tyre and energy management, adaptable technique, overtaking and defence, "
            "clear technical feedback, risk judgement, and performance under pressure. One fastest lap cannot measure all of those qualities, so a "
            "fair evaluation uses qualifying, race pace, errors, results, reliability context, and performance over time."
        )
    if "who is kimi" in text or "who is antonelli" in text or ("who" in text and "kimi" in text):
        return (
            "**Andrea ‘Kimi’ Antonelli** is an Italian Formula 1 driver from Bologna, born in 2006. He joined the Mercedes Junior Programme in 2019 after a successful karting career, then won major Formula 4 and Formula Regional titles before reaching Formula 1 with Mercedes. In this dashboard, he is one of the two Mercedes drivers analyzed across the 2026 season. [Mercedes driver profile](https://www.mercedesamgf1.com/drivers/driver/andrea-kimi-antonelli)"
        )
    if "who is george" in text or "who is russell" in text or ("who" in text and ("george" in text or "russell" in text)):
        return (
            "**George Russell** is a British Formula 1 driver from King’s Lynn, born in 1998. He progressed through karting and junior single-seaters before entering F1 and later joining the Mercedes works team. This dashboard analyzes his 2026 season alongside team-mate Kimi Antonelli. [Mercedes driver profile](https://www.mercedesamgf1.com/drivers/driver/george-russell)"
        )
    if "highlight" in text or "what happened" in text or "race summary" in text or "summarize the race" in text:
        if is_comparison_data:
            ant = current_data["Kimi Antonelli"]
            rus = current_data["George Russell"]
            return (
                f"**Calculated Mercedes race highlights:** Antonelli started in position {ant['start_position']} and finished {ant['finish_position']}, "
                f"recording {int(ant['laps']['LapNumber'].max())} laps, {ant['pit_stops']} pit stop, an average representative pace of {ant['average_lap']}, "
                f"and a fastest lap of {ant['fastest_lap']}. Russell started {rus['start_position']}st and was classified as {rus['status']} after "
                f"{int(rus['laps']['LapNumber'].max())} recorded laps. His fastest recorded lap was {rus['fastest_lap']}. "
                f"{comparison_highlights(current_data)} Official race reporting also records a close, position-swapping Mercedes lead battle; "
                f"Russell stopping on Lap 30 after losing power; and a separate Lap 13 collision in which Oscar Piastri hit Alex Albon and received a penalty. "
                f"The Mercedes drivers came close to contact but did not collide during the Grand Prix."
            )
        if is_driver_data:
            return (
                f"**Calculated highlight for {current_data['driver']}:** started in position {current_data['start_position']}, "
                f"finished {current_data['finish_position']}, completed {int(current_data['laps']['LapNumber'].max())} recorded laps, "
                f"made {current_data['pit_stops']} pit stop{'s' if current_data['pit_stops'] != 1 else ''}, averaged {current_data['average_lap']} on representative laps, "
                f"and set a fastest recorded lap of {current_data['fastest_lap']}."
            )
        return "Select **Analyze race** first. I will then summarize the selected driver’s race using the calculated FastF1 statistics shown on the dashboard. Use the comparison buttons above individual graphs when you want to compare one measurement."
    if "formula 1" in text or text == "f1" or "basic rules" in text:
        return (
            "**Formula 1** is the highest international class of single-seat circuit racing. Drivers compete for the Drivers’ Championship and teams score toward the Constructors’ Championship. "
            "The basic goal is to complete the scheduled race distance first. Drivers must start correctly, remain within track limits, obey flags and safety-car instructions, enter the pit lane safely, and avoid dangerous or unfair driving. Points are awarded from the official classification, while rule violations can lead to time penalties, grid penalties, points penalties, or disqualification. Tyre-use, car design, race procedures, and sporting conduct are governed by detailed FIA regulations that can change during a season, so the [official 2026 FIA regulations](https://www.fia.com/regulation/category/110) are the authority for exact wording."
        )
    if any(term in text for term in ("motorsport", "motor racing", "auto racing", "racing series")):
        return (
            "**Motorsport** includes many forms of competition. Formula 1, IndyCar, and Formula E use open-wheel cars; NASCAR and touring cars use enclosed-body cars; WEC and IMSA focus on multi-class endurance racing; rally and rallycross use timed stages or mixed surfaces; and MotoGP races motorcycles. Although the machinery and formats differ, all involve vehicle setup, tyre and energy management, racecraft, safety rules, and teamwork. Ask me to compare two series or explain one in more detail."
        )
    if "nascar" in text or "stock car" in text:
        return (
            "**NASCAR** is best known for stock-car racing on ovals and road courses. Races commonly feature close drafting, frequent position changes, pit stops for tyres and fuel, stage points, and caution periods that bunch the field. Its cars, points system, race control, and strategy differ substantially from Formula 1, especially because refuelling is part of normal NASCAR pit strategy."
        )
    if "indycar" in text or "indy 500" in text or "indianapolis 500" in text:
        return (
            "**IndyCar** is a North American open-wheel championship racing on street circuits, permanent road courses, short ovals, and superspeedways. Strategy can involve fuel saving, tyre compounds on road and street circuits, caution timing, aerodynamic towing, and refuelling. The Indianapolis 500 is its most famous race and places exceptional emphasis on sustained high speed, traffic, pit execution, and fuel windows."
        )
    if any(term in text for term in ("wec", "imsa", "le mans", "endurance racing", "hypercar", "lmdh", "lmh")):
        return (
            "**Endurance racing** rewards speed, reliability, traffic management, and efficient teamwork over long distances. WEC and IMSA can place several classes on track together, so faster prototypes continually navigate slower GT traffic. Driver changes, fuel, tyres, Safety Cars, slow zones, night running, and mechanical durability all shape strategy. The 24 Hours of Le Mans is the best-known endurance race."
        )
    if "formula e" in text:
        return (
            "**Formula E** is an electric single-seater championship generally held on compact street circuits. Energy management is central: drivers and engineers balance pace, regeneration, battery use, overtaking opportunities, and the championship’s current race procedures. It resembles Formula 1 in being open-wheel circuit racing, but the powertrain, sound, event format, and strategic priorities are different."
        )
    if any(term in text for term in ("motogp", "motorcycle racing", "superbike")):
        return (
            "**MotoGP** is the highest level of prototype motorcycle road racing. Riders control braking, acceleration, lean angle, tyre temperature, and weight transfer directly with their bodies. Race strategy focuses on tyre performance, starts, overtaking, changing grip, and weather; pit procedures and bike changes are especially important when conditions change."
        )
    if any(term in text for term in ("rally", "wrc", "rallycross")):
        return (
            "**Rally** is mainly contested against the clock on separate closed-road stages rather than through continuous wheel-to-wheel racing. A driver works with a co-driver who reads pace notes describing the road ahead. Surface changes, tyre choice, weather, road order, repairs, and avoiding time loss are crucial. Rallycross is different: it uses short mixed-surface circuits and direct racing between several cars."
        )
    if any(term in text for term in ("drag racing", "dragster")):
        return (
            "**Drag racing** is a straight-line acceleration contest over a fixed distance. Reaction time, traction, power delivery, gearing, aerodynamics, and consistency are critical. Unlike a Grand Prix, there is no long-run tyre strategy or circuit racecraft; the contest is decided in a very short head-to-head run."
        )
    if "touring car" in text or "gt racing" in text or "gt3" in text:
        return (
            "**Touring-car and GT racing** use enclosed-body cars that resemble production vehicles to different degrees. GT3 competition is designed for close multi-manufacturer racing and appears in sprint and endurance events. Balance of Performance, driver categories, pit-stop rules, tyre allocation, traffic, and mandatory driver changes can all influence the result."
        )
    if "kart" in text or "go-kart" in text:
        return (
            "**Karting** is a major foundation of driver development. With little suspension and no aerodynamic downforce like an F1 car, it teaches racing lines, braking, overtaking, starts, grip awareness, and close racecraft. Many professional drivers begin in competitive karting before moving into junior single-seaters."
        )
    if any(term in text for term in ("open wheel", "single seater", "single-seater")):
        return (
            "An **open-wheel single-seater** has exposed wheels and one central driving position. Formula 1, Formula 2, Formula 3, Formula E, and IndyCar are examples. The exposed wheels reduce bodywork around the tyres but make wheel-to-wheel contact particularly risky because touching tyres can launch or destabilize a car."
        )
    if "racing line" in text or "apex" in text:
        return (
            "The **racing line** is the path that helps a vehicle complete a corner efficiently. Drivers normally approach from the outside, turn toward an apex near the inside, then use the track width on exit. The ideal line changes with corner shape, grip, traffic, tyre condition, and whether the driver is defending or overtaking."
        )
    if "slipstream" in text or "drafting" in text or "tow" in text:
        return (
            "A **slipstream**, draft, or tow occurs when a following vehicle travels through the lower-resistance air behind another. It can increase straight-line speed and help an overtake. The trade-off is reduced cooling or aerodynamic grip, depending on the vehicle and distance, so drivers may move into clean air when necessary."
        )
    if any(term in text for term in ("setup", "understeer", "oversteer", "suspension", "ride height")):
        return (
            "Vehicle **setup** balances grip, stability, tyre use, straight-line speed, and driver confidence. Understeer means the vehicle turns less than requested and tends toward the outside; oversteer means the rear rotates more than intended. Engineers adjust aerodynamics, suspension, ride height, differential behaviour, tyre pressures, and other permitted settings, but improving one area can compromise another."
        )
    if any(term in text for term in ("race control", "steward", "scrutineering")):
        return (
            "Race control manages session safety and procedures, while stewards investigate possible rule breaches and decide penalties. Scrutineering checks whether vehicles comply with technical regulations. Their exact responsibilities and procedures vary between championships, so series-specific regulations control any disputed case."
        )
    if any(term in text for term in ("latest", "current standings", "who won", "live result", "today's race", "todays race")):
        return (
            "I can explain the motorsport topic, but I cannot verify live or newly changed results from inside this local assistant. For a current winner, standings table, penalty decision, or schedule, check the championship’s official website. For races loaded in this dashboard, select the event and press **Analyze race** so I can use its calculated data."
        )
    if any(phrase in text for phrase in ("tell me something", "anything about f1", "learn about f1", "explain racing", "how does f1 work")):
        return "Formula 1 combines driver skill, advanced engineering, race strategy, and teamwork. A race weekend can include practice, qualifying, a Grand Prix, and at selected events a Sprint. Teams must balance outright speed with tyre life, energy use, reliability, changing track conditions, and the positions of rival cars. Ask me about any one of those areas and I’ll explain it."
    if "qualifying" in text or "pole position" in text or text == "pole":
        return "Qualifying determines the starting order for the race. Drivers try to set their quickest legal lap within the session format, and the fastest qualifying driver normally earns pole position at the front of the grid. Grid penalties or special circumstances can alter the final starting order."
    if "practice" in text or "free practice" in text:
        return "Practice sessions let teams learn the circuit, test setup changes, understand tyre behaviour, and prepare long-run and qualifying performance. Practice times do not award the race victory and may not show each car’s true pace because teams use different fuel loads and programmes."
    if "sprint" in text:
        return "A Formula 1 Sprint is a shorter competitive race held at selected Grands Prix. It has its own starting-order procedure and awards championship points, while the main Grand Prix remains a separate race. Exact formats and points can change, so the current FIA sporting regulations are the authority."
    if "flag" in text:
        return "Flags communicate track conditions. Yellow warns of danger and restricts overtaking; green means the hazard area has cleared; red stops the session; blue warns a driver about faster traffic; black can require a driver to report to the pits; and the chequered flag ends the session. Drivers must obey electronic panels and race-control instructions as well as physical flags."
    if "track limit" in text or "penalty" in text or "penalties" in text:
        return "Drivers must follow the circuit boundaries and sporting rules. Repeated track-limit violations, causing a collision, speeding in the pit lane, unsafe releases, or ignoring flags can lead to warnings, time penalties, grid penalties, licence penalty points, or disqualification depending on the offence."
    if "championship" in text or "points" in text or "constructors" in text:
        return "Formula 1 has a Drivers’ Championship and a Constructors’ Championship. Drivers earn points from eligible race and Sprint results, and each constructor combines the points scored by its cars. The highest season total wins the relevant championship, subject to the official classification and regulations."
    if "car" in text and any(word in text for word in ("work", "fast", "engine", "power", "hybrid")):
        return "An F1 car combines a hybrid power unit, highly developed aerodynamics, lightweight structures, advanced suspension, racing tyres, and energy-management systems. Performance comes from how well the whole package produces grip and efficiency while staying reliable and within the technical regulations."
    if "downforce" in text or "aerodynamic" in text or "dirty air" in text:
        return "Aerodynamic downforce pushes the car toward the track, increasing cornering grip without adding the same kind of mass as physical weight. Following another car can disturb airflow—often called dirty air—which may reduce grip and make tyres run hotter."
    if "overtak" in text or "pass another" in text:
        return "Overtaking depends on speed difference, braking confidence, tyre grip, energy deployment, circuit layout, and race position. A driver must leave appropriate space and complete the move within the sporting rules; contact or forcing another car off track can be investigated."
    if "pit lane" in text or "pit crew" in text:
        return "The pit lane is the controlled area where teams service cars. Drivers must obey its speed limit, and crews can change tyres, adjust permitted parts, or repair damage. Refuelling during a modern Grand Prix is not part of normal race pit stops."
    if any(term in text for term in ("bono", "bonnington", "toto wolff", "team principal")):
        return ("Peter ‘Bono’ Bonnington is Kimi Antonelli’s race engineer and Head of Race Engineering at Mercedes. The race "
                "engineer is normally the driver’s principal voice for strategy, traffic, car management, and safety information. "
                "Toto Wolff is the Mercedes Team Principal, not a race engineer; he oversees the team and may join important "
                "discussions, but he is not responsible for every routine radio call.")
    if "team" in text or "constructor" in text or "mercedes" in text:
        return "An F1 team designs and operates its cars with drivers, race engineers, strategists, mechanics, aerodynamicists, power-unit specialists, and many other staff. Mercedes-AMG Petronas is the constructor studied by this dashboard."
    if "radio" in text:
        return ("Drivers and race engineers use team radio for strategy, traffic, car settings, safety, and reliability updates. "
                "The dashboard’s Driver–Garage Discussion summarizes the verified communication context for the selected race and "
                "uses a direct quotation only when it was published in an official text report.")
    if "telemetry" in text or "race engineer" in text:
        return "Telemetry sends car measurements to the team, helping engineers monitor performance, reliability, energy, tyres, and driver inputs. Race engineers use available data and radio communication to help the driver manage the car and execute the race plan."
    if any(word in text for word in ("hello", "hi ", "hey", "who are you")) or text in {"hi", "hello", "hey"}:
        return "Hello! I’m the Motorsport Strategy Assistant. I can explain this dashboard, Formula 1, race strategy, engineering, flags, tyres, and major series such as IndyCar, NASCAR, WEC, Formula E, rally, and MotoGP. Ask a broad question or name a topic you want to explore."
    if "lap time" in text or "lap-time" in text or "graph" in text or "spike" in text:
        return "The lap-time graph plots lap number horizontally and time in seconds vertically. Lower points are faster. Large upward spikes mean a slower lap and can be associated with traffic, pit activity, safety-car running, or another interruption; the graph alone cannot prove which cause applies."
    if any(word in text for word in ("how", "start", "use", "analy", "click")):
        return "Choose a driver at the top, select **Analyze race**, then read from the result cards down through the lap trace, tyre timeline, stint table, and strategy summary. Hover over either graph for exact values. The view is locked so the complete race remains clearly presented."
    if "starting position" in text or "grid" in text:
        return "Starting position is the driver's place on the starting grid. Comparing it with the finishing position shows how many positions were gained or lost, although it does not by itself explain why."
    if "finishing position" in text or "finish position" in text or "classified" in text:
        return "Finishing position is the driver's official classified result. A driver who retires may still have an official classification, but this dashboard displays **DNF** prominently when the official status indicates a retirement."
    if "consisten" in text or "standard deviation" in text or "sigma" in text or "σ" in text:
        answer = "Consistency is the standard deviation of representative lap times. A smaller number means the driver's pace varied less from lap to lap."
        if is_driver_data and pd.notna(current_data["consistency_seconds"]):
            answer += f" The selected driver's calculated value is **{current_data['consistency_seconds']:.2f} seconds**."
        return answer
    if "stint" in text:
        return "A stint is a continuous run between pit stops, normally on one set of tyres. The table shows its compound, first and last lap, length, and representative average lap time. The fastest stint is the one with the lowest average."
    if "tyre" in text or "tire" in text or "soft" in text or "medium" in text or "hard" in text:
        return "F1 dry tyres range from soft to hard. Softer tyres generally offer more grip but usually wear faster; harder tyres generally last longer but may be slower. The timeline shows what was actually used, while this dashboard avoids claiming *why* a compound was chosen unless timing data demonstrates it."
    if "pit" in text or "stop" in text:
        answer = "A pit stop separates two stints. Pit-in and pit-out laps are excluded from representative pace averages because their lap times include driving through the pit lane."
        if is_driver_data:
            answer += f" The selected driver made **{current_data['pit_stops']}** recorded pit stop{'s' if current_data['pit_stops'] != 1 else ''}."
        return answer
    if "average" in text or "pace" in text:
        answer = "Average pace is calculated from representative green-flag laps, excluding pit-in/out laps and unusually slow laps above the defined 107% threshold. Lower time means faster pace."
        if is_driver_data:
            answer += f" The selected driver's total representative pace is **{current_data['average_lap']}**."
        return answer
    if "107" in text or "representative" in text or "exclude" in text or "filter" in text:
        return "Representative pace is designed to compare normal racing laps. The calculation removes pit-in and pit-out laps, uses clear-track-status laps when available, and excludes times slower than 107% of the driver's fastest retained lap. The full lap trace still shows timed laps for context."
    if "hover" in text or "tooltip" in text:
        return "Move your pointer over a graph point or stint bar to see its exact lap, time, compound, and stint information. Zooming and panning are locked so the complete race view remains easy to recover and present."
    if "colour" in text or "color" in text or "silver" in text or "teal" in text or "blue" in text:
        return "The charts use a Mercedes-inspired palette: Petronas teal, electric blue, light blue, and black. Kimi’s driver trace is electric blue and George’s is teal. The legend identifies each tyre compound on the current graph."
    if "data" in text or "fastf1" in text or "source" in text or "official" in text:
        return "The dashboard loads session timing through FastF1 and stores successful downloads in a local cache. If the data cannot be loaded, the app reports the problem instead of creating substitute race facts."
    if "compare" in text or "stronger" in text or "better driver" in text or "best driver" in text:
        return "The team comparison prioritizes the official finishing result: the higher-finishing Mercedes is described as having the stronger classified race. It also compares representative-lap consistency and identifies the compound covering the most recorded laps across both cars."
    if "degradation" in text or "wear" in text:
        return "Tyre degradation means lap-time performance declining as a tyre ages. A general upward lap-time trend within a stint can be consistent with degradation, but fuel load, traffic, weather, track evolution, and race interruptions can also affect lap time, so this dashboard does not claim a cause from timing alone."
    if "undercut" in text or "overcut" in text:
        return "An **undercut** means pitting before a rival to use fresh-tyre pace to gain track position. An **overcut** means staying out longer and trying to gain time before stopping. Confirming either tactic requires rival and gap analysis beyond this Mercedes-only dashboard."
    if "safety car" in text or "yellow flag" in text or "track status" in text:
        return "Safety cars and yellow flags can make lap times unrepresentative. When FastF1 track-status information is available, the pace calculation focuses on clear-track laps; the lap-time trace keeps timed laps visible so interruptions can still be inspected."
    if "fuel" in text:
        return "F1 cars normally become lighter as fuel is consumed, which can improve pace later in a race. Because this project does not calculate fuel correction, stint averages should be interpreted together with stint timing rather than as a perfect tyre-only comparison."
    if "weather" in text or "temperature" in text or "rain" in text:
        return "Weather and track temperature can strongly affect grip and tyre performance. The dashboard now loads FastF1 weather samples and reports rain only when the feed records it; timing data alone still cannot prove that weather caused a particular finishing result."
    if "why" in text or "strategy" in text:
        return "The dashboard can describe the tyre sequence, stint lengths, pit-stop count, and measured pace. Timing data alone cannot reliably prove the team's reason for a decision, so the analysis deliberately avoids inventing motives. Compare stint averages and the lap when each stop occurred to evaluate the measured outcome."
    if "dnf" in text or "retire" in text or "status" in text:
        return "DNF means ‘Did Not Finish.’ A retirement does not automatically mean the tyre strategy was unsuccessful, so the report describes the official status without making that judgment."
    if "fastest" in text:
        return "Fastest lap is the driver's single quickest recorded lap. Fastest stint uses the lowest average representative lap time across an entire stint, so the two measurements answer different questions."
    return (
        "I’m sorry, but I can’t answer that confidently from my built-in motorsport guide or the race data currently loaded. "
        "I don’t want to invent an answer. Try including the series or concept—for example: ‘How does IndyCar differ from F1?’, "
        "‘What is understeer?’, ‘How does endurance strategy work?’, or ‘Explain this lap-time graph.’"
    )


def section_header(title, help_question, key):
    """Place a contextual assistant shortcut beside a data-section heading."""
    title_column, help_column = st.columns([20, 1], vertical_alignment="center")
    with title_column:
        st.subheader(title)
    with help_column:
        if st.button("?", key=f"section_help_{key}", help="Ask the Strategy Assistant about this section"):
            if "help_messages" not in st.session_state:
                st.session_state.help_messages = []
            st.session_state.help_messages.append({"role": "user", "content": help_question})
            st.session_state.pending_help_question = help_question
            st.session_state.chat_open = True
            st.rerun()


def lap_chart(data):
    laps = data["laps"].dropna(subset=["LapTimeSeconds"])
    driver_color = "#006CFF" if data["driver"] == "Kimi Antonelli" else "#00A19C"
    custom = laps[["Compound", "Stint"]].to_numpy()
    fig = go.Figure(go.Scatter(
        x=laps["LapNumber"], y=laps["LapTimeSeconds"], mode="lines+markers", name=data["driver"],
        line={"color": driver_color, "width": 2.2}, marker={"color": driver_color, "size": 5}, customdata=custom,
        hovertemplate="Lap %{x:.0f}<br>Lap time %{y:.3f}s<br>Tyre %{customdata[0]}<br>Stint %{customdata[1]:.0f}<extra></extra>",
    ))
    fig.update_layout(**chart_theme(), hovermode="x unified", height=430, margin=dict(l=20, r=20, t=25, b=20))
    fig.update_xaxes(
        title="Lap Number", title_font={"color": driver_color},
        linecolor=driver_color, tickcolor=driver_color, tickfont={"color": "#000000"}, showline=True,
    )
    fig.update_yaxes(
        title="Lap Time (seconds)", title_font={"color": driver_color},
        linecolor=driver_color, tickcolor=driver_color, tickfont={"color": "#000000"}, showline=True,
    )
    return fig


def stint_chart(data, comparison_mode=False):
    driver_color = "#006CFF" if data["driver"] == "Kimi Antonelli" else "#00A19C"
    axis_color = "#000000" if comparison_mode else driver_color
    fig = go.Figure()
    for _, stint in data["stints"].iterrows():
        fig.add_trace(go.Bar(
            x=[stint["Number of Laps"]], y=[f"Stint {stint['Stint']}"], base=[stint["Starting Lap"] - 1],
            orientation="h", name=stint["Compound"], marker_color=driver_color,
            text=f"{stint['Compound']} · Laps {stint['Starting Lap']}–{stint['Ending Lap']}", textposition="inside",
            textfont={"color": "#FFFFFF"},
            hovertemplate=f"{stint['Compound']}<br>Laps {stint['Starting Lap']}–{stint['Ending Lap']}<br>Average {stint['Average Lap']}<extra></extra>",
            showlegend=False,
        ))
    fig.update_layout(**chart_theme(), barmode="overlay", height=max(250, 78 * len(data["stints"])), xaxis_title="Lap Number", yaxis_title="", margin=dict(l=20, r=20, t=20, b=20))
    fig.update_xaxes(title_font={"color": axis_color}, linecolor=axis_color, tickcolor=axis_color, tickfont={"color": "#000000"}, showline=True)
    fig.update_yaxes(linecolor=axis_color, tickcolor=axis_color, tickfont={"color": "#000000"}, showline=True)
    return fig


def compared_stint_chart(driver_data):
    """Place both drivers' tyre stints in one graph for direct comparison."""
    fig = go.Figure()
    colors = {"Kimi Antonelli": "#006CFF", "George Russell": "#00A19C"}
    for name, data in driver_data.items():
        for _, stint in data["stints"].iterrows():
            fig.add_trace(go.Bar(
                x=[stint["Number of Laps"]], y=[f"{name} · Stint {int(stint['Stint'])}"],
                base=[stint["Starting Lap"] - 1], orientation="h", marker_color=colors[name],
                text=f"{stint['Compound']} · L{int(stint['Starting Lap'])}–{int(stint['Ending Lap'])}",
                textposition="inside", textfont={"color": "#FFFFFF"}, showlegend=False,
                hovertemplate=(f"{name}<br>{stint['Compound']}<br>Laps {int(stint['Starting Lap'])}–"
                               f"{int(stint['Ending Lap'])}<br>Average {stint['Average Lap']}<extra></extra>"),
            ))
    height = max(300, 62 * sum(len(item["stints"]) for item in driver_data.values()))
    fig.update_layout(**chart_theme(), barmode="overlay", height=height, xaxis_title="Lap Number", yaxis_title="", margin=dict(l=20, r=20, t=20, b=20))
    fig.update_xaxes(title_font={"color": "#000000"}, linecolor="#000000", tickfont={"color": "#000000"}, showline=True)
    fig.update_yaxes(linecolor="#000000", tickfont={"color": "#000000"}, showline=True)
    return fig


def graph_compare_button(label, state_key):
    """Render a compact button that independently toggles one graph overlay."""
    active = st.session_state.get(state_key, False)
    button_label = "Show selected driver only" if active else label
    if st.button(button_label, key=f"{state_key}_button"):
        active = not active
        st.session_state[state_key] = active
    return active


def driver_comparison_chart(driver_data):
    """Overlay both Mercedes lap traces using team-inspired driver colors."""
    frames = []
    for name, data in driver_data.items():
        laps = data["laps"].dropna(subset=["LapTimeSeconds"])[["LapNumber", "LapTimeSeconds"]].copy()
        laps["Driver"] = name
        frames.append(laps)
    combined = pd.concat(frames, ignore_index=True)
    fig = px.line(
        combined, x="LapNumber", y="LapTimeSeconds", color="Driver", markers=True,
        color_discrete_map={"Kimi Antonelli": "#006CFF", "George Russell": "#00A19C"},
        labels={"LapNumber": "Lap Number", "LapTimeSeconds": "Lap Time (seconds)"},
    )
    fig.update_traces(marker_size=4, line_width=2)
    fig.update_layout(**chart_theme(), hovermode="x unified", height=460, margin=dict(l=20, r=20, t=25, b=20))
    return fig


def comparison_highlights(driver_data):
    """Describe only measured differences between the two Mercedes drivers."""
    ant = driver_data["Kimi Antonelli"]
    rus = driver_data["George Russell"]
    if ant["is_dnf"] != rus["is_dnf"]:
        finisher = ant if not ant["is_dnf"] else rus
        result_sentence = f"{finisher['driver']} recorded the stronger completed result because the other Mercedes retired."
    elif not ant["is_dnf"]:
        stronger = min((ant, rus), key=lambda item: item["classified_position"])
        result_sentence = f"{stronger['driver']} finished higher in the official classification."
    else:
        result_sentence = "Both Mercedes drivers retired, so neither is labelled as having the stronger completed race."

    faster = min((ant, rus), key=lambda item: item["average_lap_seconds"])
    pace_gap = abs(ant["average_lap_seconds"] - rus["average_lap_seconds"])
    consistent = min((ant, rus), key=lambda item: item["consistency_seconds"] if pd.notna(item["consistency_seconds"]) else float("inf"))
    completed_gap = abs(int(ant["laps"]["LapNumber"].max()) - int(rus["laps"]["LapNumber"].max()))
    return (
        f"{result_sentence} {faster['driver']} had the lower representative average lap time by {pace_gap:.2f} seconds. "
        f"{consistent['driver']} was more consistent by the standard-deviation measure. "
        f"The difference in recorded race distance was {completed_gap} lap{'s' if completed_gap != 1 else ''}. "
        f"Antonelli made {ant['pit_stops']} pit stop{'s' if ant['pit_stops'] != 1 else ''}; "
        f"Russell made {rus['pit_stops']}."
    )


def render_race_highlights(driver_data, event_name, selected_driver=None):
    """Show verified race events for the selected driver only."""
    # Never render a combined-driver highlight panel. This prevents one
    # Mercedes driver's achievements or penalties appearing on the other's
    # individual page, even if this function is called without a selection.
    if selected_driver not in driver_data:
        return
    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)
    st.subheader(f"Race highlights: {selected_driver}")
    item = driver_data[selected_driver]
    card_class = "kimi-card" if selected_driver == "Kimi Antonelli" else "george-card"
    stints = item["stints"]
    tyre_route = " → ".join(stints["Compound"].astype(str)) if not stints.empty else "Unknown"
    position_change = None
    if not item["is_dnf"] and item["start_position"] and item["classified_position"]:
        position_change = item["start_position"] - item["classified_position"]
    change_text = "retired before the finish" if item["is_dnf"] else (
        f'gained {position_change} position{"s" if position_change != 1 else ""}' if position_change > 0 else
        f'lost {abs(position_change)} position{"s" if position_change != -1 else ""}' if position_change < 0 else "finished where the car started"
    )
    note = DRIVER_EVENT_NOTES.get(event_name, {}).get(selected_driver, "No additional driver-specific incident is claimed.")
    achievement_items = []
    penalty = PENALTY_REPORTS.get(event_name, {}).get(selected_driver)
    record = RECORD_REPORTS.get(event_name, {}).get(selected_driver)
    if penalty:
        achievement_items.append(penalty)
    if record:
        achievement_items.append(record)
    if item.get("grand_slam"):
        achievement_items.append("The timing data confirms a grand slam: pole position, victory, the race’s fastest lap, and the lead at every recorded lap timing line.")
    elif item.get("hat_trick"):
        achievement_items.append("The timing data confirms a hat trick: pole position, victory, and the race’s fastest lap.")

    fastest_stint = item.get("fastest_stint")
    fastest_stint_text = (
        f'The quickest representative stint was stint {int(fastest_stint["Stint"])} on '
        f'{str(fastest_stint["Compound"]).lower()} tyres at {fastest_stint["Average Lap"]}.'
        if fastest_stint else f'The whole-race representative average was {item["average_lap"]}.'
    )
    consistency_text = (
        f'Lap-time consistency was {item["consistency_seconds"]:.2f} seconds by standard deviation; a smaller value means less variation.'
        if pd.notna(item.get("consistency_seconds")) else
        f'The dashboard retains the recorded fastest lap of {item["fastest_lap"]}; a stable consistency value was not produced.'
    )

    cards = [
        f'<div class="event-card {card_class}"><div class="event-lap">Race outcome</div><h4>Start to finish</h4><p>'
        f'Started P{item["start_position"]}, finished {item["finish_position"]}, and {change_text}. '
        f'The timing feed contains {int(item["laps"]["LapNumber"].max())} recorded laps. '
        f'The official classification status was {item["official_status"]}.</p></div>',
        f'<div class="event-card {card_class}"><div class="event-lap">Strategy execution</div><h4>Tyres and pit stops</h4><p>'
        f'Used {tyre_route} across {len(stints)} stint{"s" if len(stints) != 1 else ""} and made {item["pit_stops"]} '
        f'pit stop{"s" if item["pit_stops"] != 1 else ""}. Representative average pace was {item["average_lap"]}; '
        f'the fastest recorded lap was {item["fastest_lap"]}. {fastest_stint_text} {consistency_text}</p></div>',
        f'<div class="event-card {card_class}"><div class="event-lap">Driver-specific event</div><h4>Key race context</h4><p>{note}</p></div>',
    ]
    if achievement_items:
        cards.append(
            f'<div class="event-card {card_class}"><div class="event-lap">Achievements and penalties</div>'
            f'<h4>Race distinctions</h4><p>{" ".join(achievement_items)}</p></div>'
        )
    # One HTML update replaces the complete panel, preventing a card from the
    # previously selected driver remaining in Streamlit's rendered element tree.
    st.markdown("".join(cards), unsafe_allow_html=True)


def render_retirement_analysis(driver_data, event_name, selected_driver=None):
    """Explain a verified Mercedes DNF without guessing from timing data."""
    report = RETIREMENT_REPORTS.get(event_name)
    reviewed = [driver_data[selected_driver]] if selected_driver else list(driver_data.values())
    retired = [item for item in reviewed if item["is_dnf"]]
    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)
    st.subheader("Retirement and reliability review")

    if not retired:
        finish_message = (
            f'{selected_driver} was classified as a finisher. No retirement or reliability failure requires analysis for this driver.'
            if selected_driver else
            "Both Mercedes drivers were classified as finishers. No Mercedes DNF requires a failure analysis for this race."
        )
        st.markdown(f'<div class="reliability-box finish">{finish_message}</div>', unsafe_allow_html=True)
        return

    for item in retired:
        recorded_laps = int(item["laps"]["LapNumber"].max())
        if report and report["driver"] == item["driver"]:
            last_stint = item["stints"].iloc[-1] if not item["stints"].empty else None
            final_tyre = str(last_stint["Compound"]).title() if last_stint is not None else "Unknown"
            final_stint_start = int(last_stint["Starting Lap"]) if last_stint is not None else None

            overview, evidence, interpretation = st.columns(3)
            overview.metric("Retired Driver", item["driver"])
            overview.metric("Failure Category", report["category"])
            evidence.metric("Last Recorded Lap", recorded_laps)
            evidence.metric("Official Status", item["status"])
            interpretation.metric("Pit Stops Before DNF", item["pit_stops"])
            interpretation.metric("Final Tyre", final_tyre)

            st.markdown(
                f'<div class="reliability-box retirement"><strong>What happened</strong><br>{report["cause"]}<br><br>'
                f'<strong>Sequence of events</strong><br>{report["sequence"]}<br><br>'
                f'<strong>Timing-data evidence</strong><br>FastF1 records {recorded_laps} completed timing laps, '
                f'{item["pit_stops"]} pit stop{"s" if item["pit_stops"] != 1 else ""}, a fastest recorded lap of '
                f'{item["fastest_lap"]}, and an official result status of <strong>{item["status"]}</strong>. '
                + (f'The final recorded stint used {final_tyre} tyres from lap {final_stint_start}.<br><br>' if final_stint_start else '<br><br>')
                + f'<strong>Strategy assessment</strong><br>{report["impact"]} The lap and stint statistics describe '
                f'performance only up to the failure; they cannot show what the driver would have achieved at the finish.<br><br>'
                f'<strong>Confidence and limitation</strong><br>The failure category comes from the linked official report. '
                f'FastF1 timing confirms when the recorded race ended, but it does not contain enough engineering telemetry '
                f'to diagnose the exact internal component that failed.</div>',
                unsafe_allow_html=True,
            )
            st.markdown(f'[Read the official source]({report["source"]})')
            if "technical" in report["category"].lower() or "power unit" in report["category"].lower():
                st.info("Collision assessment: this DNF was officially reported as a technical failure. It is not classified as a collision-related retirement.")
        else:
            st.markdown(
                f'<div class="reliability-box retirement">{item["driver"]} is marked {item["status"]} after '
                f'{recorded_laps} recorded laps, but no verified cause is stored for this event. The dashboard will not '
                f'guess whether it was a crash or technical failure.</div>',
                unsafe_allow_html=True,
            )


def render_team_radio(event_name, selected_driver=None):
    """Summarize the verified driver–garage conversation for the race."""
    st.subheader("Team radio dialogue summary")
    st.markdown(f"**What was discussed during the {event_name}**")
    radio_names = [selected_driver] if selected_driver else list(DRIVERS)
    radio_columns = st.columns(len(radio_names))
    for column, name in zip(radio_columns, radio_names):
        card_class = "kimi-card" if name == "Kimi Antonelli" else "george-card"
        with column:
            st.markdown(
                f'<div class="event-card {card_class}"><div class="event-lap">{name}</div>'
                f'<h4>Driver–garage discussion</h4><p>{TEAM_RADIO_CONTEXT[event_name][name]}</p></div>',
                unsafe_allow_html=True,
            )
    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)


def render_stint_insights(data):
    """Explain the calculated longest, fastest, and most consistent stints."""
    stints = data["stints"].copy()
    if stints.empty:
        return

    longest = stints.loc[stints["Number of Laps"].idxmax()]
    fastest = stints.dropna(subset=["Average Lap Seconds"]).sort_values("Average Lap Seconds").iloc[0]
    valid_consistency = stints.dropna(subset=["Consistency Seconds"])
    facts = [
        f'The longest stint was stint {int(longest["Stint"])} on {longest["Compound"].lower()} tyres, covering {int(longest["Number of Laps"])} laps.',
        f'Stint {int(fastest["Stint"])} on {fastest["Compound"].lower()} tyres had the quickest representative average at {fastest["Average Lap"]}.',
    ]
    if not valid_consistency.empty:
        most_consistent = valid_consistency.loc[valid_consistency["Consistency Seconds"].idxmin()]
        facts.append(
            f'Stint {int(most_consistent["Stint"])} was the most consistent measured stint, with a lap-time standard deviation of {most_consistent["Consistency Seconds"]:.2f} seconds.'
        )
    st.markdown(f'<div class="analysis-box">{" ".join(facts)}</div>', unsafe_allow_html=True)
    st.caption(
        "The stint figures are calculated from representative green-flag laps after removing missing lap times, pit-in and pit-out "
        "laps, major interruptions, and unusually large outliers where identifiable. Average Lap is the arithmetic mean of the retained "
        "lap times; Number of Laps is the full recorded stint length; consistency is the standard deviation of the retained times, where "
        "a smaller value means less variation. Pace trend measures the direction of lap-time movement across the stint. It is not pure "
        "tyre degradation because fuel burn, traffic, weather, car management, and track evolution can produce the same pattern."
    )


def render_tyre_analysis(data, show_stint_insights=True):
    """Present measured stint pace and tyre-use trends for one driver."""
    stints = data["stints"].copy()
    section_header(
        f"Tyre performance review · {data['driver']}",
        "Explain what the tyre performance review measures, how representative stint pace, consistency, and pace trend are calculated, and what can influence the results.",
        f"tyre_review_{data['abbreviation']}",
    )
    if stints.empty:
        laps = data["laps"].copy()
        compounds = laps.get("Compound", pd.Series(dtype=str)).dropna().astype(str)
        compounds = [value.title() for value in compounds.unique() if value.upper() != "UNKNOWN"]
        compound_text = " → ".join(compounds) if compounds else "Not identified"
        summary = pd.DataFrame([{
            "Recorded Compounds": compound_text,
            "Completed Laps": int(laps["LapNumber"].max()),
            "Representative Pace": data["average_lap"],
            "Fastest Lap": data["fastest_lap"],
        }])
        compact_driver_class = "compact-kimi" if data["driver"] == "Kimi Antonelli" else "compact-george"
        st.markdown(summary.to_html(index=False, classes=f"compact-data-table {compact_driver_class}", border=0), unsafe_allow_html=True)
        st.caption("This event’s timing record is summarized at race level because it does not contain a complete stint split. The values shown are recorded or calculated from the driver’s available laps; no tyre phase is estimated.")
        return

    rows = []
    for _, stint in stints.iterrows():
        trend = stint["Pace Trend Seconds Per Lap"]
        if pd.isna(trend):
            trend_label = "Pace trend not calculated · average shown"
        elif trend > 0.08:
            trend_label = f"Lap times increased · +{trend:.3f} s/lap"
        elif trend < -0.08:
            trend_label = f"Lap times improved · {trend:.3f} s/lap"
        else:
            trend_label = f"Broadly stable · {trend:+.3f} s/lap"
        consistency = stint["Consistency Seconds"]
        rows.append({
            "Stint": int(stint["Stint"]),
            "Compound": stint["Compound"],
            "Lap Range": f'{int(stint["Starting Lap"])}–{int(stint["Ending Lap"])}',
            "Laps": int(stint["Number of Laps"]),
            "Average Pace": stint["Average Lap"],
            "Consistency (σ)": f"{consistency:.2f} s" if pd.notna(consistency) else "—",
            "Measured Pace Trend": trend_label,
        })
    tyre_table = pd.DataFrame(rows)
    field_table_class = "field-kimi" if data["driver"] == "Kimi Antonelli" else "field-george"
    tyre_table_html = tyre_table.to_html(index=False, classes="strategy-field-table", border=0)
    st.markdown('<div class="table-title-gap"></div>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="full-field-chart compact-driver-grid {field_table_class}">{tyre_table_html}</div>',
        unsafe_allow_html=True,
    )
    st.caption(
        "Each row measures one uninterrupted run on a recorded tyre compound. Stint Laps counts the complete lap range, while Samples "
        "shows how many laps remained after the representative-lap filters were applied. Average Pace is the mean of those samples. "
        "Consistency is their standard deviation in seconds, so a lower number indicates a tighter grouping of lap times. Pace Trend "
        "is the fitted change across the sample: a positive value means laps tended to become slower and a negative value means they "
        "tended to become faster. These values compare observed timing performance; they do not isolate tyre wear from fuel, traffic, "
        "weather, track evolution, or deliberate energy and tyre management."
    )

    if show_stint_insights:
        render_stint_insights(data)


def render_pit_stop_review(data):
    """Show the recorded stop laps and the tyre fitted after each stop."""
    section_header(
        f"Pit-stop review · {data['driver']}",
        "Explain what the pit-stop review measures, how pit-lane duration is calculated, and why it is different from stationary wheel-change time.",
        f"pit_review_{data['abbreviation']}",
    )
    laps = data["laps"].sort_values("LapNumber").reset_index(drop=True)
    stops = laps[laps["PitInTime"].notna()]
    if stops.empty:
        no_stop_table = pd.DataFrame([{
            "Stop": "None recorded", "Pit-in Lap": "—", "Pit-out Lap": "—",
            "Tyre Fitted": "Continuous recorded run", "Pit-lane Duration": "0 recorded entries",
        }])
        compact_driver_class = "compact-kimi" if data["driver"] == "Kimi Antonelli" else "compact-george"
        st.markdown(no_stop_table.to_html(index=False, classes=f"compact-data-table {compact_driver_class}", border=0), unsafe_allow_html=True)
        st.caption(f'The timing feed contains no pit-entry timestamp for {data["driver"]}. This means the dashboard counts zero recorded stops; it does not estimate an unrecorded stationary service.')
        st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)
        return
    rows = []
    for number, (index, lap) in enumerate(stops.iterrows(), start=1):
        later = laps[laps["LapNumber"] > lap["LapNumber"]]
        exit_rows = later[later["PitOutTime"].notna()]
        pit_out = exit_rows.iloc[0] if not exit_rows.empty else None
        fitted = str(pit_out["Compound"]).title() if pit_out is not None else "Unknown"
        duration = (pit_out["PitOutTime"] - lap["PitInTime"]).total_seconds() if pit_out is not None else None
        rows.append({
            "Stop": number, "Pit-in Lap": int(lap["LapNumber"]),
            "Pit-out Lap": int(pit_out["LapNumber"]) if pit_out is not None else "—",
            "Tyre Fitted": fitted,
            "Pit-lane Duration": f"{duration:.3f} s" if duration is not None and duration >= 0 else "Unavailable",
    })
    pit_table = pd.DataFrame(rows)
    compact_driver_class = "compact-kimi" if data["driver"] == "Kimi Antonelli" else "compact-george"
    st.markdown('<div class="table-title-gap"></div>', unsafe_allow_html=True)
    st.markdown(
        pit_table.to_html(index=False, classes=f"compact-data-table {compact_driver_class}", border=0),
        unsafe_allow_html=True,
    )
    st.caption(
        "Pit-in Lap identifies the lap containing the recorded pit entry, while Pit-out Lap is the following lap carrying a pit-exit "
        "timestamp. Tyre Fitted is taken from the compound recorded after that exit. Duration is calculated from FastF1’s pit-entry timestamp to the following pit-exit "
        "timestamp and is displayed in seconds. It therefore includes deceleration, driving through the pit lane, the stationary service, "
        "and acceleration back toward the circuit; it is not the team’s stationary wheel-change time. Missing timing fields are shown "
        "as unavailable rather than estimated."
    )
    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)


def render_position_changes(data, comparison_mode=False, other_data=None, compare_key=None):
    """Show the driver's recorded running-position changes by lap."""
    section_header(
        f"Positions gained and lost · {data['driver']}",
        "Explain what the positions gained and lost graph measures, how the timing-line positions are recorded, and why a position change does not prove its cause.",
        f"positions_{data['abbreviation']}",
    )
    show_comparison = False
    if other_data is not None and compare_key:
        show_comparison = graph_compare_button("Compare running positions", compare_key)
    laps = data["laps"].dropna(subset=["LapNumber", "Position"]).copy()
    if laps.empty:
        start = data.get("start_position") or "—"
        finish = data.get("finish_position") or data.get("status", "—")
        movement = (
            data["start_position"] - data["classified_position"]
            if data.get("start_position") is not None and data.get("classified_position") is not None else None
        )
        movement_text = f'{movement:+d}' if movement is not None else "Not classified numerically"
        summary = pd.DataFrame([{"Starting Position": start, "Finishing Position": finish, "Net Position Change": movement_text}])
        compact_driver_class = "compact-kimi" if data["driver"] == "Kimi Antonelli" else "compact-george"
        st.markdown(summary.to_html(index=False, classes=f"compact-data-table {compact_driver_class}", border=0), unsafe_allow_html=True)
        st.caption("The official start and classification still show the driver’s net race outcome. A lap-by-lap line is omitted because the timing feed did not provide intermediate running positions, so the dashboard does not invent when each change occurred.")
        return
    laps["Position"] = pd.to_numeric(laps["Position"], errors="coerce")
    laps = laps.dropna(subset=["Position"]).sort_values("LapNumber")
    fig = go.Figure(go.Scatter(
        x=laps["LapNumber"], y=laps["Position"], mode="lines+markers",
        line={"color": "#006CFF" if data["driver"] == "Kimi Antonelli" else "#00A19C", "width": 2.5},
        marker={"size": 4}, name=data["driver"],
        hovertemplate="Lap %{x:.0f}<br>Position P%{y:.0f}<extra></extra>",
    ))
    if show_comparison:
        other_laps = other_data["laps"].dropna(subset=["LapNumber", "Position"]).copy()
        other_laps["Position"] = pd.to_numeric(other_laps["Position"], errors="coerce")
        other_laps = other_laps.dropna(subset=["Position"]).sort_values("LapNumber")
        other_color = "#006CFF" if other_data["driver"] == "Kimi Antonelli" else "#00A19C"
        fig.add_trace(go.Scatter(
            x=other_laps["LapNumber"], y=other_laps["Position"], mode="lines+markers",
            line={"color": other_color, "width": 2.5}, marker={"size": 4}, name=other_data["driver"],
            hovertemplate=f"{other_data['driver']}<br>Lap %{{x:.0f}}<br>Position P%{{y:.0f}}<extra></extra>",
        ))
    driver_color = "#006CFF" if data["driver"] == "Kimi Antonelli" else "#00A19C"
    axis_color = "#000000" if comparison_mode else driver_color
    fig.update_layout(**chart_theme(), height=360, xaxis_title="Lap Number", yaxis_title="Running Position", margin=dict(l=20, r=20, t=15, b=20))
    fig.update_xaxes(title_font={"color": axis_color}, linecolor=axis_color, tickcolor=axis_color, tickfont={"color": "#000000"}, showline=True)
    fig.update_yaxes(title_font={"color": axis_color}, linecolor=axis_color, tickcolor=axis_color, tickfont={"color": "#000000"}, showline=True, autorange="reversed", dtick=1)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False, "scrollZoom": False, "doubleClick": False})
    st.markdown('<div class="position-divider"></div>', unsafe_allow_html=True)

    changes = []
    previous = None
    for _, lap in laps.iterrows():
        current = int(lap["Position"])
        if previous is not None and current != previous:
            difference = previous - current
            changes.append({"Lap": int(lap["LapNumber"]), "Change": f'Gained {difference}' if difference > 0 else f'Lost {abs(difference)}', "From": f"P{previous}", "To": f"P{current}"})
        previous = current
    if changes:
        compact_driver_class = "compact-kimi" if data["driver"] == "Kimi Antonelli" else "compact-george"
        st.markdown(
            pd.DataFrame(changes).to_html(
                index=False, classes=f"compact-data-table {compact_driver_class}", border=0
            ),
            unsafe_allow_html=True,
        )
    else:
        steady_position = int(laps.iloc[-1]["Position"])
        steady_summary = pd.DataFrame([{
            "Recorded Changes": 0,
            "First Timed Position": f'P{int(laps.iloc[0]["Position"])}',
            "Final Timed Position": f"P{steady_position}",
            "Interpretation": "Position remained unchanged at recorded timing lines",
        }])
        compact_driver_class = "compact-kimi" if data["driver"] == "Kimi Antonelli" else "compact-george"
        st.markdown(
            steady_summary.to_html(index=False, classes=f"compact-data-table {compact_driver_class}", border=0),
            unsafe_allow_html=True,
        )
    st.markdown('<div class="position-divider"></div>', unsafe_allow_html=True)
    st.caption(
        "This graph measures the driver’s recorded running position at the timing line on each completed lap. The horizontal "
        "axis is lap number and the vertical axis is race position, with P1 placed at the top; a step upward therefore represents "
        "a position gained and a step downward represents a position lost. Values come from FastF1’s lap-timing feed rather than "
        "GPS overtake detection. A change may result from an on-track pass, pit-stop cycle, retirement, penalty, or another car’s "
        "delay, so the timing data identifies when the classification changed but does not prove why it changed."
    )


def _render_weather_and_safety_content(session, event_name, driver_name=None):
    """Display measured weather plus SC/VSC lap ranges."""
    section_header(
        "Weather and race neutralisations",
        "Explain what the weather and race neutralisations section measures, where the samples and track-status periods come from, and how weather, Safety Cars, and Virtual Safety Cars can affect strategy.",
        f"weather_{driver_name or 'field'}",
    )
    weather = weather_summary(session)
    if not weather.get("available") and event_name in WEATHER_FALLBACKS:
        weather = WEATHER_FALLBACKS[event_name].copy()
    periods = safety_car_periods(session)
    if weather["available"]:
        cols = st.columns(4)
        cols[0].metric("Average Air", f'{weather["air_temp"]:.1f} °C' if weather["air_temp"] is not None else "—")
        cols[1].metric("Average Track", f'{weather["track_temp"]:.1f} °C' if weather["track_temp"] is not None else "—")
        cols[2].metric("Average Humidity", f'{weather["humidity"]:.0f}%' if weather["humidity"] is not None else "—")
        cols[3].metric("Rain Recorded", "Yes" if weather["rain_recorded"] else "No")
        reported_parts = []
        if weather["air_temp"] is not None:
            reported_parts.append(f'an average air temperature of {weather["air_temp"]:.1f} °C')
        if weather["track_temp"] is not None:
            reported_parts.append(f'an average track temperature of {weather["track_temp"]:.1f} °C')
        if weather["humidity"] is not None:
            reported_parts.append(f'average humidity of {weather["humidity"]:.0f}%')
        if weather["wind_speed"] is not None:
            reported_parts.append(f'an average wind speed of {weather["wind_speed"]:.1f} m/s')
        reported_weather = ", ".join(reported_parts)
        weather_driver_class = (
            "kimi-weather" if driver_name == "Kimi Antonelli" else
            "george-weather" if driver_name == "George Russell" else ""
        )
        st.markdown(
            f'<div class="weather-box {weather_driver_class}"><strong>Reported race weather</strong><br>'
            f'The FastF1 weather feed recorded {reported_weather}. '
            f'Rainfall was {"recorded during the session" if weather["rain_recorded"] else "not recorded during the session"}.'
            f' The summary uses {weather.get("samples", 0)} timestamped weather samples. Air and track temperatures are averages '
            f'across the available race feed, so conditions may still have changed during individual stints.'
            f'</div>',
            unsafe_allow_html=True,
        )
        if weather["rain_recorded"]:
            wet_compounds = set(session.laps.get("Compound", pd.Series(dtype=str)).dropna().astype(str).str.upper()) & {"INTERMEDIATE", "WET"}
            if wet_compounds:
                tyres = " and ".join(sorted(compound.title() for compound in wet_compounds))
                st.warning(
                    f"Rain was recorded and the timing data shows {tyres} tyres were used. This confirms that wet conditions affected "
                    "tyre selection and race strategy. The measured data does not prove that rain alone caused a particular finishing result."
                )
            else:
                st.warning(
                    "Rain was recorded, but no intermediate or full-wet tyre use appears in the available lap data. The rain may still "
                    "have affected grip, braking, visibility, or pit timing, but the timing feed cannot prove a specific result was caused by it."
                )
    else:
        race_laps = session.laps.copy()
        timed_lap = int(pd.to_numeric(race_laps.get("LapNumber"), errors="coerce").max())
        driver_count = int(race_laps["Driver"].nunique()) if "Driver" in race_laps else 0
        compounds = sorted({
            str(value).title() for value in race_laps.get("Compound", pd.Series(dtype=str)).dropna()
            if str(value).upper() != "UNKNOWN"
        })
        wet_used = any(value.upper() in {"INTERMEDIATE", "WET"} for value in compounds)
        condition_cols = st.columns(4)
        condition_cols[0].metric("Race Timing Coverage", f"Laps 1–{timed_lap}")
        condition_cols[1].metric("Drivers Recorded", driver_count)
        condition_cols[2].metric("Tyres Recorded", ", ".join(compounds) if compounds else "No compound labels")
        condition_cols[3].metric("SC / VSC Periods", len(periods))
        weather_driver_class = (
            "kimi-weather" if driver_name == "Kimi Antonelli" else
            "george-weather" if driver_name == "George Russell" else ""
        )
        tyre_evidence = (
            "Intermediate or wet tyres appear in the lap record, providing timing evidence that wet-weather equipment was used."
            if wet_used else
            "The recorded tyre list contains no intermediate or full-wet compound, so the lap record does not show a wet-tyre phase."
        )
        st.markdown(
            f'<div class="weather-box {weather_driver_class}"><strong>Recorded race-condition evidence</strong><br>'
            f'The official timing covers laps 1–{timed_lap} for {driver_count} drivers and records '
            f'{", ".join(compounds) if compounds else "no labelled tyre compounds"}. {tyre_evidence} '
            f'The track-status data identifies {len(periods)} Safety Car or Virtual Safety Car period'
            f'{"s" if len(periods) != 1 else ""}. Atmospheric temperature, humidity, wind, and rainfall samples were not returned '
            f'for this event, so those values are left uncalculated rather than estimated.</div>',
            unsafe_allow_html=True,
        )

    if periods:
        st.markdown(
            '<div class="matched-chart-title">Recorded Safety Car and Virtual Safety Car periods</div>',
            unsafe_allow_html=True,
        )
        st.markdown('<div class="table-title-gap"></div>', unsafe_allow_html=True)
        neutralisation_table = pd.DataFrame(periods)
        if driver_name == "Kimi Antonelli":
            safety_field_class = "field-kimi"
        elif driver_name == "George Russell":
            safety_field_class = "field-george"
        else:
            safety_field_class = ""
        neutralisation_html = neutralisation_table.to_html(
            index=False, classes="strategy-field-table", border=0
        )
        st.markdown(
            f'<div class="full-field-chart compact-driver-grid {safety_field_class}">{neutralisation_html}</div>',
            unsafe_allow_html=True,
        )
        st.caption(
            "The table groups consecutive laps carrying Safety Car or Virtual Safety Car track-status codes in FastF1’s timing feed. "
            "Starting Lap and Ending Lap mark the first and last timed laps in each grouped period, so the boundaries are lap-level "
            "approximations rather than the exact flag deployment timestamps. Neutralisations slow the field, can reduce the relative "
            "time lost by pitting, and may compress race gaps, but this table does not calculate an individual driver’s benefit or assume "
            "that every competitor encountered the same track position, traffic, or pit-window opportunity."
        )
    else:
        final_lap = int(pd.to_numeric(session.laps.get("LapNumber"), errors="coerce").max())
        no_periods = pd.DataFrame([{
            "Recorded Periods": 0,
            "Timing Coverage": f"Laps 1–{final_lap}",
            "Track-status Finding": "No SC or VSC code identified",
            "Strategy Context": "No recorded neutralisation window reduced pit-lane time loss",
        }])
        safety_field_class = (
            "field-kimi" if driver_name == "Kimi Antonelli" else
            "field-george" if driver_name == "George Russell" else ""
        )
        st.markdown('<div class="matched-chart-title">Recorded Safety Car and Virtual Safety Car periods</div>', unsafe_allow_html=True)
        st.markdown('<div class="table-title-gap"></div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="full-field-chart compact-driver-grid {safety_field_class}">'
            f'{no_periods.to_html(index=False, classes="strategy-field-table", border=0)}</div>',
            unsafe_allow_html=True,
        )
        st.caption(
            "Track-status codes were checked across the complete recorded lap range. Zero grouped periods means the timing feed did "
            "not identify a Safety Car or Virtual Safety Car phase; this provides a race-strategy finding rather than leaving the section empty."
        )


def render_weather_and_safety(session, event_name, driver_name=None):
    """Place every weather and neutralisation element inside one styled section."""
    if driver_name == "Kimi Antonelli":
        container_key = "weather_neutralisations_kimi"
    elif driver_name == "George Russell":
        container_key = "weather_neutralisations_george"
    else:
        container_key = "weather_neutralisations"
    with st.container(key=container_key):
        _render_weather_and_safety_content(session, event_name, driver_name)


def render_telemetry(session, data, comparison_mode=False):
    """Plot speed, throttle, and brake traces for the driver's fastest lap."""
    section_header(
        f"Fastest-lap telemetry · {data['driver']}",
        "Explain what the fastest-lap telemetry graph measures, how speed and distance samples are obtained, and the limits of the available FastF1 telemetry.",
        f"telemetry_{data['abbreviation']}",
    )
    try:
        fastest = session.laps.pick_drivers(data["abbreviation"]).pick_fastest()
        telemetry = fastest.get_telemetry().add_distance()
        if telemetry.empty:
            raise ValueError("empty telemetry")
        fig = go.Figure()
        driver_color = "#006CFF" if data["driver"] == "Kimi Antonelli" else "#00A19C"
        axis_color = "#000000" if comparison_mode else driver_color
        fig.add_trace(go.Scatter(x=telemetry["Distance"], y=telemetry["Speed"], name="Speed (km/h)", line={"color": driver_color, "width": 2.5}))
        fig.update_layout(title="Speed trace", xaxis_title="Distance (m)", yaxis_title="Speed (km/h)", **chart_theme())
        fig.update_xaxes(title_font={"color": axis_color}, linecolor=axis_color, tickcolor=axis_color, tickfont={"color": "#000000"}, showline=True)
        fig.update_yaxes(title_font={"color": axis_color}, linecolor=axis_color, tickcolor=axis_color, tickfont={"color": "#000000"}, showline=True)
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False, "scrollZoom": False})
        st.caption(
            "The speed trace measures the car’s recorded speed samples around the selected driver’s fastest race lap. Distance "
            "in metres is calculated by integrating the timestamped speed data, so the horizontal axis represents progress from "
            "the start/finish line and the vertical axis shows speed in kilometres per hour. Peaks normally correspond to straights "
            "and low points to braking or slower corners. FastF1 publishes sampled timing telemetry, not Mercedes’ complete private "
            "sensor stream, so the curve is suitable for broad performance analysis rather than component-level diagnosis."
        )

        lap_seconds = fastest["LapTime"].total_seconds() if pd.notna(fastest["LapTime"]) else None
        if lap_seconds is not None:
            minutes, seconds = divmod(lap_seconds, 60)
            lap_time_text = f"{int(minutes)}:{seconds:06.3f}"
        else:
            lap_time_text = "—"
        lap_number = int(fastest["LapNumber"]) if pd.notna(fastest["LapNumber"]) else "—"
        compound = str(fastest["Compound"]).title() if pd.notna(fastest["Compound"]) else "—"
        full_throttle = (telemetry["Throttle"] >= 99).mean() * 100
        braking = telemetry["Brake"].astype(bool).mean() * 100

        overview_cols = st.columns(4)
        overview_cols[0].metric("Fastest Lap", lap_time_text)
        overview_cols[1].metric("Lap Number", lap_number)
        overview_cols[2].metric("Tyre Compound", compound)
        overview_cols[3].metric("Lap Distance", f'{telemetry["Distance"].max():.0f} m')

        driving_cols = st.columns(4)
        driving_cols[0].metric("Maximum Speed", f'{telemetry["Speed"].max():.0f} km/h')
        driving_cols[1].metric("Average Speed", f'{telemetry["Speed"].mean():.0f} km/h')
        driving_cols[2].metric("Average Throttle", f'{telemetry["Throttle"].mean():.0f}%')
        driving_cols[3].metric("Full-Throttle Samples", f"{full_throttle:.0f}%")

        systems_cols = st.columns(4)
        systems_cols[0].metric("Brake Samples", f"{braking:.0f}%")
        systems_cols[1].metric("Maximum RPM", f'{telemetry["RPM"].max():.0f}' if "RPM" in telemetry else "—")
        systems_cols[2].metric("Highest Gear", f'{telemetry["nGear"].max():.0f}' if "nGear" in telemetry else "—")
        systems_cols[3].metric(
            "DRS-Enabled Samples",
            f'{(pd.to_numeric(telemetry["DRS"], errors="coerce") >= 10).mean() * 100:.0f}%' if "DRS" in telemetry else "—",
        )
        st.caption(
            "These values come from FastF1’s sampled telemetry for the driver’s fastest recorded race lap. Percentages show the "
            "share of recorded telemetry samples, not a precise share of lap time. DRS is counted when the FastF1 DRS status code "
            "indicates an enabled or active state. This is not Mercedes’ complete private engineering telemetry."
        )
    except Exception:
        # Some published sessions contain lap timing and speed-trap values but
        # no timestamped car-data stream. Keep the section useful with only
        # those recorded fallback fields instead of hiding the whole panel.
        if "fastest" in locals() and fastest is not None:
            lap_seconds = fastest["LapTime"].total_seconds() if pd.notna(fastest.get("LapTime")) else None
            if lap_seconds is not None:
                minutes, seconds = divmod(lap_seconds, 60)
                lap_time_text = f"{int(minutes)}:{seconds:06.3f}"
            else:
                lap_time_text = "—"

            def recorded_speed(field):
                value = fastest.get(field)
                return f"{float(value):.0f} km/h" if value is not None and pd.notna(value) else "—"

            fallback_overview = st.columns(4)
            fallback_overview[0].metric("Fastest Lap", lap_time_text)
            fallback_overview[1].metric(
                "Lap Number", int(fastest["LapNumber"]) if pd.notna(fastest.get("LapNumber")) else "—"
            )
            fallback_overview[2].metric(
                "Tyre Compound", str(fastest["Compound"]).title() if pd.notna(fastest.get("Compound")) else "—"
            )
            fallback_overview[3].metric("Speed Trap", recorded_speed("SpeedST"))

            fallback_speeds = st.columns(3)
            fallback_speeds[0].metric("Sector 1 Speed", recorded_speed("SpeedI1"))
            fallback_speeds[1].metric("Sector 2 Speed", recorded_speed("SpeedI2"))
            fallback_speeds[2].metric("Finish-Line Speed", recorded_speed("SpeedFL"))
        else:
            telemetry_summary = st.columns(4)
            telemetry_summary[0].metric("Fastest Recorded Lap", data["fastest_lap"])
            telemetry_summary[1].metric("Representative Pace", data["average_lap"])
            telemetry_summary[2].metric("Recorded Laps", int(data["laps"]["LapNumber"].max()))
            telemetry_summary[3].metric("Race Status", data["status"])
            st.caption("The section retains the driver’s complete race-level timing summary when a sampled car-data trace is absent. Speed, throttle, braking, RPM, gear, and DRS values are only displayed when the official stream contains them; none are estimated.")


def render_strategy_scenarios(data):
    """Offer transparent pace-only counterfactuals based on observed stints."""
    st.subheader(f"Alternative strategy scenarios · {data['driver']}")
    stints = data["stints"].dropna(subset=["Average Lap Seconds"])
    if len(stints) >= 2:
        slowest = stints.loc[stints["Average Lap Seconds"].idxmax()]
        fastest = stints.loc[stints["Average Lap Seconds"].idxmin()]
        theoretical = max(0.0, (slowest["Average Lap Seconds"] - fastest["Average Lap Seconds"]) * slowest["Number of Laps"])
        scenario_html = (
        f'<div class="analysis-box"><strong>Pace-only scenario</strong><br>If the {int(slowest["Number of Laps"])} laps of '
        f'stint {int(slowest["Stint"])} had matched the observed average pace of stint {int(fastest["Stint"])}, the mathematical '
        f'difference would be approximately {theoretical:.1f} seconds before adding any extra pit loss.<br><br>'
        f'<strong>Possible choices</strong><br>A team could consider extending a stint, stopping earlier for an undercut, stopping later '
        f'for fresher tyres, or changing the number of stops. Whether those choices were actually available depends on tyre supply, '
        f'traffic, Safety Cars, weather, and compound rules.<br><br><strong>Predicted finish</strong><br>No exact finishing position is '
        f'claimed. Rivals would react to a different stop, and the measured pace came from different fuel and track conditions. The '
        f'{theoretical:.1f}-second value is a controlled pace comparison, not a prediction that the driver would gain that time.</div>'
        )
    else:
        recorded_laps = int(data["laps"]["LapNumber"].max())
        route = " → ".join(data["stints"]["Compound"].astype(str)) if not data["stints"].empty else "the recorded tyre allocation"
        scenario_html = (
            f'<div class="analysis-box"><strong>Observed strategy baseline</strong><br>{data["driver"]} completed {recorded_laps} recorded laps '
            f'with {data["pit_stops"]} recorded pit stop{"s" if data["pit_stops"] != 1 else ""}. The available route was {route}, '
            f'with representative pace of {data["average_lap"]} and a fastest lap of {data["fastest_lap"]}.<br><br>'
            '<strong>Alternative choices</strong><br>An earlier stop, a later stop, or a different number of stops are the strategy choices '
            'that could be evaluated operationally. Because only one measured pace phase is present, this dashboard does not attach an '
            'invented time gain to any of them.<br><br><strong>Predicted finish</strong><br>The official finishing result remains the only '
            'supported outcome. A different finish is not claimed without a second observed stint pace and the rivals’ responses.</div>'
        )
    st.markdown(scenario_html, unsafe_allow_html=True)
    event_slug = event_for_analysis.split()[0].lower()
    driver_slug = "kimi" if data["driver"] == "Kimi Antonelli" else "george"
    race_photo = Path(__file__).parent / "assets" / "race-photos" / f"{event_slug}-{driver_slug}.webp"
    race_photo_source = RACE_PHOTO_SOURCES.get((event_for_analysis, data["driver"]), "https://www.formula1.com/")
    photo_is_event_specific = race_photo.exists()
    if not photo_is_event_specific:
        portrait_name = "kimi-antonelli.png" if data["driver"] == "Kimi Antonelli" else "george-russell.png"
        race_photo = Path(__file__).parent / "assets" / portrait_name
    if race_photo.exists():
        photo_data = base64.b64encode(race_photo.read_bytes()).decode("ascii")
        mime_type = "image/webp" if race_photo.suffix.lower() == ".webp" else "image/png"
        caption = (
            f'{data["driver"]} during the 2026 {event_for_analysis} weekend · <a href="{race_photo_source}">Official Formula 1 source</a>'
            if photo_is_event_specific else f'{data["driver"]} · Mercedes driver portrait'
        )
        st.markdown(
            f'<div class="strategy-race-photo"><img src="data:{mime_type};base64,{photo_data}" '
            f'alt="Photograph of {data["driver"]}"><p>{caption}</p></div>',
            unsafe_allow_html=True,
        )


_field_comparison_rendered = False


def render_field_comparison(session, selected_driver=None):
    """Compare the complete field in one continuous presentation table."""
    # Streamlit reruns this file from top to bottom. This per-rerun guard makes
    # accidental duplicate calls harmless while still rendering on every page.
    global _field_comparison_rendered
    if _field_comparison_rendered:
        return
    _field_comparison_rendered = True
    section_header(
        "Full-field strategy comparison",
        "Explain what the full-field strategy comparison table measures, how pit stops, fastest laps, status, and tyre sequences are assembled, and what conclusions the table cannot prove.",
        f"full_field_{selected_driver or 'field'}",
    )
    table = field_strategy_summary(session)
    display = table[["Driver", "Start", "Finish", "Status", "Pit Stops", "Fastest Lap", "Tyre Sequence"]].fillna("—")
    field_class = (
        "field-kimi" if selected_driver == "Kimi Antonelli" else
        "field-george" if selected_driver == "George Russell" else ""
    )
    def highlight_mercedes_rows(row):
        """Give each Mercedes driver a consistent identity color in the field grid."""
        driver = str(row["Driver"])
        if "Antonelli" in driver:
            styles = ["background-color: #e5f3ff"] * len(row)
            styles[0] += "; color: #006CFF; font-weight: 800"
            return styles
        elif "Russell" in driver:
            styles = ["background-color: #e3f7f5"] * len(row)
            styles[0] += "; color: #007F7B; font-weight: 800"
            return styles
        return [""] * len(row)

    unified_table = (
        display.style
        .apply(highlight_mercedes_rows, axis=1)
        .hide(axis="index")
        .set_table_attributes('class="strategy-field-table"')
        .to_html()
    )
    # Render the title, table, and explanation as one atomic Streamlit element.
    # When the race changes, Streamlit replaces this entire block instead of
    # retaining a table or caption from the previously analyzed event.
    field_caption = (
        "This grid compares every classified driver using the same FastF1 race timing and classification source. Start and Finish "
        "are the official grid and classified positions; Status reports whether the driver finished, was lapped, or retired. Pit Stops "
        "counts recorded changes between tyre stints, Fastest Lap is each driver’s lowest valid recorded race-lap time, and Tyre Sequence "
        "lists compounds in chronological stint order. The grid is designed for field-wide context: it can reveal different tyre routes, "
        "stop counts, pace references, and outcomes, but it cannot by itself prove that one strategy caused a finishing result because "
        "traffic, incidents, penalties, weather, car performance, and neutralisations also affect the comparison."
    )
    st.markdown(
        f'<div class="single-field-comparison"><div class="full-field-chart {field_class}">{unified_table}</div>'
        f'<p class="field-comparison-caption">{field_caption}</p></div>',
        unsafe_allow_html=True,
    )

def render_learning_summary(comparison, session, event_name):
    """Give a detailed, calculated team-level conclusion for the selected race."""
    ant = comparison["Kimi Antonelli"]
    rus = comparison["George Russell"]
    finishers = [item for item in (ant, rus) if not item["is_dnf"]]
    if len(finishers) == 2:
        stronger = min(finishers, key=lambda item: item["classified_position"])
        result = f'{stronger["driver"]} recorded the stronger result by finishing higher in the official classification.'
    elif len(finishers) == 1:
        result = f'{finishers[0]["driver"]} recorded the stronger completed result because the other Mercedes retired.'
    else:
        result = "Neither Mercedes reached the finish, so the dashboard does not label either strategy as successful."

    faster = min((ant, rus), key=lambda item: item["average_lap_seconds"])
    pace_gap = abs(ant["average_lap_seconds"] - rus["average_lap_seconds"])
    consistent = min((ant, rus), key=lambda item: item["consistency_seconds"] if pd.notna(item["consistency_seconds"]) else float("inf"))
    combined_laps = pd.concat([ant["laps"], rus["laps"]], ignore_index=True)
    tyre_counts = combined_laps[combined_laps["Compound"] != "UNKNOWN"].groupby("Compound")["LapNumber"].count()
    longest_tyre = tyre_counts.idxmax().title() if not tyre_counts.empty else "Unknown"
    periods = safety_car_periods(session)
    neutralisation = (
        f'The track-status feed identifies {len(periods)} Safety Car or Virtual Safety Car period{"s" if len(periods) != 1 else ""}; '
        "these periods may have changed pit-loss and compressed gaps."
        if periods else "No Safety Car or Virtual Safety Car period was identified in the lap-status feed."
    )
    weather = weather_summary(session)
    weather_text = (
        "Rain was recorded, so grip and tyre timing may have influenced the race; the data does not assign direct causation."
        if weather.get("rain_recorded") else
        "No rainfall was recorded in the available official weather samples."
        if weather.get("available") else
        "Atmospheric samples were not returned; tyre compounds and track-status periods provide the recorded race-condition context."
    )
    collision_text = (
        "Oliver Bearman’s crash did not involve either Mercedes, but the resulting Safety Car favoured Antonelli’s stop timing and worked against Russell, who had already stopped."
        if event_name == "Japanese Grand Prix" else
        "No verified collision impact on either Mercedes is included for this Grand Prix."
    )
    st.subheader("What did we learn?")
    st.markdown(
        f'<div class="analysis-box"><strong>Overall result</strong><br>{result}<br><br>'
        f'<strong>Relative pace</strong><br>{faster["driver"]} had the lower representative average lap time by {pace_gap:.2f} seconds. '
        f'{consistent["driver"]} produced the smaller representative-lap standard deviation and was therefore the more consistent '
        f'driver by this dashboard’s measure.<br><br><strong>Strategy comparison</strong><br>Antonelli made {ant["pit_stops"]} stop'
        f'{"s" if ant["pit_stops"] != 1 else ""}; Russell made {rus["pit_stops"]}. Across both Mercedes cars, {longest_tyre} '
        f'tyres completed the most recorded laps. Antonelli’s fastest lap was {ant["fastest_lap"]}, compared with Russell’s '
        f'{rus["fastest_lap"]}.<br><br><strong>Race conditions</strong><br>{neutralisation} {weather_text}<br><br>'
        f'<strong>Collision check</strong><br>{collision_text}</div>', unsafe_allow_html=True,
    )


def reset_chat_for_selection():
    """Clear conversation immediately when either dashboard selector changes."""
    st.session_state.help_messages = []
    st.session_state.chat_open = False
    # The callback runs after the widget value is updated.
    st.session_state.chat_context = (
        st.session_state.get("event_choice", "Canadian Grand Prix"),
        st.session_state.get("driver_choice", "Kimi Antonelli"),
    )


def clear_old_driver_analysis():
    """Never leave one driver's results visible after a selector change."""
    st.session_state.analyzed_driver = None
    st.session_state.analyzed_event = None
    st.session_state.compare_mode = False
    for state_key in list(st.session_state):
        if state_key.startswith(("compare_laps_", "compare_tyres_", "compare_positions_")):
            del st.session_state[state_key]


with st.container(key="control_panel"):
    selected_event = st.selectbox(
        "Grand Prix", COMPLETED_RACES, index=COMPLETED_RACES.index("Canadian Grand Prix"),
        key="event_choice", help="Completed 2026 races with published timing data.", on_change=clear_old_driver_analysis,
    )
    left, middle = st.columns([2.4, 1.6])
    with left:
        selected_driver = st.selectbox(
            "Driver", list(DRIVERS), key="driver_choice", help="Choose a Mercedes driver to inspect.", on_change=clear_old_driver_analysis,
        )
    with middle:
        st.write("")
        analyze_clicked = st.button("Analyze race", type="primary", key="analyze_race", width="stretch")

# Keep the conversation when selectors change. Users can clear it explicitly
# from inside the assistant when they want a fresh discussion.
current_chat_context = (selected_event, selected_driver)
if "chat_context" not in st.session_state:
    st.session_state.chat_context = current_chat_context
elif st.session_state.chat_context != current_chat_context:
    st.session_state.chat_context = current_chat_context

if "analyzed_driver" not in st.session_state:
    st.session_state.analyzed_driver = None
if analyze_clicked:
    # A fresh analysis always starts as a true single-driver page. Comparisons
    # appear only after the user explicitly activates one graph button.
    for state_key in list(st.session_state):
        if state_key.startswith("compare_laps_") or state_key.startswith("compare_tyres_") or state_key.startswith("compare_positions_"):
            del st.session_state[state_key]
    st.session_state.analyzed_driver = selected_driver
    st.session_state.analyzed_event = selected_event
    st.session_state.compare_mode = False
    # Apply the selected driver's background accent before drawing results.
    st.rerun()
# The former page-wide comparison has been replaced by independent controls on
# the relevant graphs.
st.session_state.compare_mode = False

page_data = None
event_for_analysis = st.session_state.get("analyzed_event", selected_event)
if st.session_state.get("compare_mode"):
    try:
        with st.spinner("Building the Mercedes head-to-head comparison…"):
            session = get_session(event_for_analysis)
            comparison_data = {name: analyze_driver(session, name) for name in DRIVERS}

        st.subheader("Mercedes head-to-head")
        rows = []
        for name, item in comparison_data.items():
            rows.append({
                "Driver": name, "Start": str(item["start_position"] or "—"), "Finish": str(item["finish_position"]),
                "Pit Stops": item["pit_stops"], "Average Pace": item["average_lap"],
                "Fastest Lap": item["fastest_lap"],
                "Consistency (σ)": f"{item['consistency_seconds']:.2f} s" if pd.notna(item["consistency_seconds"]) else "—",
                "Laps Recorded": int(item["laps"]["LapNumber"].max()), "Status": item["status"],
            })
        st.table(pd.DataFrame(rows).set_index("Driver"))
        st.caption(
            "The head-to-head table places both Mercedes drivers on the same measured scale. Average pace excludes pit-in/out "
            "laps and major interruptions where identifiable; status and finishing position come from the official classification."
        )

        st.subheader("Lap pace comparison")
        st.plotly_chart(
            driver_comparison_chart(comparison_data), width="stretch",
            config={"scrollZoom": False, "displayModeBar": False, "doubleClick": False, "displaylogo": False},
        )
        st.caption(
            "Both drivers’ representative lap times are plotted by lap number. Lower points indicate quicker laps, but gaps may "
            "also reflect traffic, tyre age, fuel load, weather, or race neutralisations."
        )

        st.subheader("Tyre strategies")
        ant_col, rus_col = st.columns(2)
        with ant_col:
            st.markdown("#### Kimi Antonelli")
            st.plotly_chart(stint_chart(comparison_data["Kimi Antonelli"], comparison_mode=True), width="stretch", config={"displayModeBar": False})
        with rus_col:
            st.markdown("#### George Russell")
            st.plotly_chart(stint_chart(comparison_data["George Russell"], comparison_mode=True), width="stretch", config={"displayModeBar": False})
        st.caption(
            "Each horizontal bar shows the recorded lap range of one tyre stint. Comparing bar lengths and compounds reveals "
            "how the two Mercedes cars divided the race, but does not by itself prove why a pit stop was chosen."
        )

        render_tyre_analysis(comparison_data["Kimi Antonelli"])
        render_tyre_analysis(comparison_data["George Russell"])
        render_pit_stop_review(comparison_data["Kimi Antonelli"])
        render_pit_stop_review(comparison_data["George Russell"])
        render_position_changes(comparison_data["Kimi Antonelli"], comparison_mode=True)
        render_position_changes(comparison_data["George Russell"], comparison_mode=True)
        render_telemetry(session, comparison_data["Kimi Antonelli"], comparison_mode=True)
        render_telemetry(session, comparison_data["George Russell"], comparison_mode=True)
        render_strategy_scenarios(comparison_data["Kimi Antonelli"])
        render_strategy_scenarios(comparison_data["George Russell"])
        render_weather_and_safety(session, event_for_analysis)
        render_learning_summary(comparison_data, session, event_for_analysis)

        st.subheader("Key differences")
        st.markdown(f'<div class="analysis-box">{comparison_highlights(comparison_data)}</div>', unsafe_allow_html=True)
        render_race_highlights(comparison_data, event_for_analysis)
        render_retirement_analysis(comparison_data, event_for_analysis)
        render_team_radio(event_for_analysis)
        page_data = comparison_data
    except RaceDataError as exc:
        st.error(str(exc))
    except Exception as exc:
        st.error("The comparison could not be processed safely.")
        st.exception(exc)
elif st.session_state.analyzed_driver:
    try:
        with st.spinner("Loading official race timing and calculating strategy…"):
            session = get_session(event_for_analysis)
            data = analyze_driver(session, st.session_state.analyzed_driver)
            page_data = data
            comparison = {}
            for name in DRIVERS:
                try:
                    comparison[name] = analyze_driver(session, name)
                except RaceDataError:
                    pass
            other_name = next((name for name in DRIVERS if name != data["driver"]), None)
            other_data = comparison.get(other_name)

        portrait_file = (
            Path(__file__).parent / "assets" /
            ("kimi-antonelli.png" if data["driver"] == "Kimi Antonelli" else "george-russell.png")
        )
        driver_profile = {
            "Kimi Antonelli": (
                "Italian driver",
                "Andrea Kimi Antonelli is an Italian Formula 1 driver from Bologna who races for Mercedes with car number 12. "
                "Mercedes identified him during his karting career, after which he progressed through Formula 4, Formula Regional, "
                "and Formula 2 before joining the Formula 1 grid. His first F1 season was 2025, and he remained alongside George "
                "Russell for 2026. The race information below combines the selected Grand Prix’s official classification with the "
                "lap-time, tyre-stint, consistency, and pit-stop measurements calculated by this dashboard.",
            ),
            "George Russell": (
                "British driver",
                "George Russell is a British Formula 1 driver from King’s Lynn, England, who races for Mercedes with car number 63. "
                "He won the GP3 and Formula 2 championships before entering Formula 1 with Williams in 2019. After a one-race Mercedes "
                "appearance at the 2020 Sakhir Grand Prix, he joined the works team full-time in 2022 and became a Grand Prix winner. "
                "The race information below combines the selected Grand Prix’s official classification with the lap-time, tyre-stint, "
                "consistency, and pit-stop measurements calculated by this dashboard.",
            ),
        }
        nationality_label, profile_description = driver_profile[data["driver"]]
        nationality_flag_class = "flag-italy" if data["driver"] == "Kimi Antonelli" else "flag-uk"
        portrait_data = base64.b64encode(portrait_file.read_bytes()).decode("ascii")
        profile_statistics = [
            ("Driver", data["driver"]),
            ("Starting Position", data["start_position"] or "—"),
            ("Finishing Position", data["finish_position"]),
            ("Average Lap", data["average_lap"]),
            ("Fastest Lap", data["fastest_lap"]),
            ("Race Status", data["status"]),
            ("Pit Stops", data["pit_stops"]),
        ]
        profile_statistics_html = "".join(
            f'<div class="driver-profile-stat"><div class="label">{label}</div>'
            f'<div class="value">{value}</div></div>'
            for label, value in profile_statistics
        )
        with st.container(key="driver_summary"):
            st.markdown(
                f'<div class="driver-profile-layout">'
                f'<div class="driver-profile-photo"><img src="data:image/png;base64,{portrait_data}" '
                f'alt="{data["driver"]} portrait"></div>'
                f'<div class="driver-profile-details"><div class="driver-profile-copy">'
                f'<h3>{data["driver"]} · {nationality_label} '
                f'<span class="nationality-flag {nationality_flag_class}" role="img" aria-label="{nationality_label} flag"></span></h3>'
                f'<p>{profile_description}</p></div>'
                f'<div class="driver-profile-stats">{profile_statistics_html}</div></div></div>',
                unsafe_allow_html=True,
            )

        st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)
        section_header(
            "Lap time trace",
            "Explain what the lap-time trace measures, how lap times are recorded, what the axes mean, and why slower spikes can appear.",
            f"lap_trace_{data['abbreviation']}",
        )
        compare_laps = graph_compare_button(
            "Compare lap times", f"compare_laps_{event_for_analysis}_{data['driver']}"
        ) if other_data is not None else False
        st.plotly_chart(
            driver_comparison_chart(comparison) if compare_laps else lap_chart(data), width="stretch",
            config={"scrollZoom": False, "displayModeBar": False, "doubleClick": False, "displaylogo": False},
        )
        st.caption(
            "This graph measures how the selected driver’s lap time changed through the race. The horizontal axis is the completed "
            "lap number and the vertical axis is that lap’s elapsed time in seconds, taken from FastF1’s official timing feed. Each "
            "marker represents one recorded lap and the line connects consecutive laps to make pace trends easier to see; lower "
            "points mean faster laps. Hover information also identifies the recorded tyre compound and stint. The trace is not a "
            "pure measure of car or tyre performance because fuel load, tyre age, traffic, pit-in/out laps, incidents, weather, "
            "track evolution, and Safety Car conditions can all change an individual lap time."
        )

        st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)
        section_header(
            "Tyre strategy timeline",
            "Explain what the tyre strategy timeline measures, how stint lap ranges are created, and how to interpret tyre sequence and stint length.",
            f"tyre_timeline_{data['abbreviation']}",
        )
        compare_tyres = graph_compare_button(
            "Compare tyre strategies", f"compare_tyres_{event_for_analysis}_{data['driver']}"
        ) if other_data is not None else False
        st.plotly_chart(
            compared_stint_chart(comparison) if compare_tyres else stint_chart(data), width="stretch",
            config={"scrollZoom": False, "displayModeBar": False, "doubleClick": False, "displaylogo": False},
        )
        st.caption(
            "This timeline measures how the driver divided the race between recorded tyre stints. The horizontal axis is lap number; "
            "each bar begins on the first lap assigned to that stint and ends on its final recorded lap. Bar length therefore shows "
            "the number of laps completed in the stint, while the label identifies the compound reported by FastF1. A new bar is "
            "created when the timing data records a new stint after a tyre change. The timeline shows when and for how long each "
            "compound was used, but it does not reveal tyre condition, the team’s private wear estimates, or the reason a stop was chosen."
        )

        st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)
        section_header(
            "Stint summary",
            "Explain every column in the stint summary, how average lap and stint length are calculated, and which laps are excluded from representative pace.",
            f"stint_summary_{data['abbreviation']}",
        )
        display_stints = data["stints"][["Compound", "Starting Lap", "Ending Lap", "Average Lap", "Number of Laps"]]
        field_table_class = "field-kimi" if data["driver"] == "Kimi Antonelli" else "field-george"
        # Use a fixed-width presentation table so every value is centered
        # directly beneath its descriptive column heading.
        stint_table_html = display_stints.to_html(index=False, classes="strategy-field-table", border=0)
        st.markdown('<div class="table-title-gap"></div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="full-field-chart compact-driver-grid {field_table_class}">{stint_table_html}</div>',
            unsafe_allow_html=True,
        )
        st.markdown('<div class="stint-insight-gap"></div>', unsafe_allow_html=True)
        render_stint_insights(data)

        render_tyre_analysis(data, show_stint_insights=False)
        render_pit_stop_review(data)
        render_position_changes(
            data, other_data=other_data,
            compare_key=f"compare_positions_{event_for_analysis}_{data['driver']}" if other_data is not None else None,
        )
        render_telemetry(session, data)
        # Weather belongs to the selected race, so it should not depend on the
        # other Mercedes driver having a complete timing record.
        render_weather_and_safety(session, event_for_analysis, data["driver"])

        section_header(
            "Calculated statistics",
            "Explain the calculated statistics cards, including total race pace, fastest stint, lap consistency, and fastest lap, and how each value is measured.",
            f"calculated_stats_{data['abbreviation']}",
        )
        fastest = data["fastest_stint"]
        calculated_cards = [
            ("Total Race Pace", data["average_lap"]),
            ("Fastest Stint", f"Stint {fastest['Stint']} · {fastest['Compound']}" if fastest else "—"),
            ("Lap Consistency (σ)", f"{data['consistency_seconds']:.2f} s" if pd.notna(data["consistency_seconds"]) else "—"),
            ("Fastest Lap", data["fastest_lap"]),
        ]
        calculated_html = "".join(
            f'<div class="stat-card"><div class="stat-card-label">{label}</div>'
            f'<div class="stat-card-value">{value}</div></div>'
            for label, value in calculated_cards
        )
        st.markdown(f'<div class="stats-grid">{calculated_html}</div>', unsafe_allow_html=True)

        # Keep the calculated race-engineer assessment and the transparent
        # counterfactual scenario together so they can be compared directly.
        strategy_col, scenario_col = st.columns(2, gap="large")
        with strategy_col:
            st.subheader("Strategy analysis")
            st.markdown(
                f'<div class="analysis-box strategy-paired-panel">{generate_strategy_analysis(data)}</div>',
                unsafe_allow_html=True,
            )
        with scenario_col:
            render_strategy_scenarios(data)

        if len(comparison) == 2:
            render_race_highlights(comparison, event_for_analysis, selected_driver=data["driver"])
            render_retirement_analysis(comparison, event_for_analysis, data["driver"])
            render_team_radio(event_for_analysis, data["driver"])
        render_field_comparison(session, data["driver"])

    except RaceDataError as exc:
        st.error(str(exc))
        st.caption("No result has been fabricated. Try again after FastF1 publishes the official session data.")
    except Exception as exc:
        st.error("The race data was found, but it could not be processed safely.")
        st.exception(exc)
else:
    st.info("Choose a driver, then select **Analyze race** to load the official FastF1 data.")

# Floating rule-based dashboard guide. It only quotes calculated statistics and
# does not use an external AI API.
if "help_messages" not in st.session_state:
    st.session_state.help_messages = []
if "chat_reset_generation" not in st.session_state:
    st.session_state.chat_reset_generation = 0

def close_chat_dialog():
    """Keep session state synchronized with the dialog's built-in close button."""
    st.session_state.chat_open = False


@st.dialog("Strategy Assistant", width="large", on_dismiss=close_chat_dialog)
def show_strategy_assistant(current_data):
    """Keep the assistant visible while its controls rerun."""
    st.markdown(
        '<div class="assistant-brand"><div class="assistant-orb">S</div><div><strong>Mercedes Strategy Desk</strong>'
        '<span>Rule-based dashboard guide · Answers from calculated data and built-in F1 explanations</span></div></div>',
        unsafe_allow_html=True,
    )
    if st.button("Reset chat", key="reset_strategy_chat"):
        # Delete the complete conversation and invalidate the old input widget.
        st.session_state.help_messages = []
        st.session_state.pending_help_question = None
        st.session_state.chat_reset_generation += 1
        st.rerun()
    st.caption("Suggested questions")
    quick_questions = [
        "What were the race highlights?",
        "How do I read the lap-time graph?",
        "What do the tyres and pit stops tell us?",
    ]
    for index, quick_question in enumerate(quick_questions):
        if st.button(quick_question, key=f"dialog_quick_question_{index}", width="stretch"):
            st.session_state.help_messages.append({"role": "user", "content": quick_question})
            st.session_state.pending_help_question = quick_question
            st.rerun()
    st.caption("Conversation")
    with st.container(height=300, border=False):
        for message_index, message in enumerate(st.session_state.help_messages):
            role = "user" if message["role"] == "user" else "assistant"
            with st.container(key=f"chat_bubble_{role}_{message_index}"):
                st.markdown(message["content"])
        if st.session_state.get("pending_help_question") is not None:
            with st.container(key="chat_bubble_assistant_typing"):
                st.markdown(
                    '<div class="typing-dots" aria-label="Assistant is typing"><span></span><span></span><span></span></div>',
                    unsafe_allow_html=True,
                )
            pending_question = st.session_state.pending_help_question
            time.sleep(0.8)
            st.session_state.help_messages.append(
                {
                    "role": "assistant",
                    "content": help_answer(
                        pending_question, current_data, st.session_state.help_messages
                    ),
                }
            )
            st.session_state.pending_help_question = None
            st.rerun()
    reset_generation = st.session_state.chat_reset_generation
    with st.form(f"dialog_strategy_help_form_{reset_generation}", clear_on_submit=True):
        question = st.text_input(
            "Your question",
            placeholder="Ask a question or continue the conversation…",
            label_visibility="collapsed",
            key=f"strategy_help_input_{reset_generation}",
        )
        asked = st.form_submit_button("Ask", width="stretch")
    if asked:
        shown_question = question.strip() or "(No question entered)"
        st.session_state.help_messages.append({"role": "user", "content": shown_question})
        st.session_state.pending_help_question = question
        st.rerun()


if "chat_open" not in st.session_state:
    st.session_state.chat_open = False
if st.button("◉  Ask Strategy Assistant", key="open_strategy_assistant"):
    st.session_state.chat_open = True
if st.session_state.chat_open:
    show_strategy_assistant(page_data)
