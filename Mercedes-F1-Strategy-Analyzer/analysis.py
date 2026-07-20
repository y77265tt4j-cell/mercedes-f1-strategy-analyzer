"""Data loading and strategy calculations for the Mercedes strategy app."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import fastf1
import numpy as np
import pandas as pd


YEAR = 2026
EVENT = "Canadian Grand Prix"
SESSION_TYPE = "R"

DRIVERS = {
    "Kimi Antonelli": "ANT",
    "George Russell": "RUS",
}


class RaceDataError(RuntimeError):
    """Raised when FastF1 cannot provide usable race data."""


def load_race_session(cache_directory: str | Path = ".fastf1-cache", event_name: str = EVENT) -> Any:
    """Load the race once and keep downloaded files in a local FastF1 cache."""
    cache_path = Path(cache_directory)
    cache_path.mkdir(parents=True, exist_ok=True)
    fastf1.Cache.enable_cache(str(cache_path))

    try:
        session = fastf1.get_session(YEAR, event_name, SESSION_TYPE)
        # Telemetry and weather are requested for the engineering panels. FastF1
        # caches both feeds; individual panels still fail gracefully if a feed is
        # missing for a newly published event.
        session.load(laps=True, telemetry=True, weather=True, messages=False)
    except Exception as exc:
        raise RaceDataError(
            f"FastF1 could not load the 2026 {event_name} race. "
            "The event data may not have been published yet, or your internet "
            "connection may be unavailable. Previously downloaded data will be "
            "used automatically when it exists."
        ) from exc
    return session


def _seconds_to_lap_time(seconds: float | int | None) -> str:
    """Format seconds as M:SS.mmm, or return an em dash for missing data."""
    if seconds is None or pd.isna(seconds):
        return "—"
    minutes, remaining = divmod(float(seconds), 60)
    return f"{int(minutes)}:{remaining:06.3f}"


def _result_row(session: Any, abbreviation: str) -> pd.Series:
    results = session.results
    matching = results[results["Abbreviation"] == abbreviation]
    if matching.empty:
        raise RaceDataError(
            f"No result was found for {abbreviation}. The official dataset may be incomplete."
        )
    return matching.iloc[0]


def _clean_driver_laps(session: Any, abbreviation: str) -> pd.DataFrame:
    """Return timed laps and preserve compound/stint information."""
    laps = session.laps.pick_drivers(abbreviation).copy()
    if laps.empty:
        raise RaceDataError(f"No lap data was found for {abbreviation}.")

    laps["LapTimeSeconds"] = laps["LapTime"].dt.total_seconds()
    laps["LapNumber"] = pd.to_numeric(laps["LapNumber"], errors="coerce")
    laps["Stint"] = pd.to_numeric(laps["Stint"], errors="coerce")
    laps["Compound"] = laps["Compound"].fillna("UNKNOWN").astype(str).str.upper()
    return laps.dropna(subset=["LapNumber"]).sort_values("LapNumber")


def _timed_green_laps(laps: pd.DataFrame) -> pd.DataFrame:
    """Select representative racing laps for pace statistics.

    Pit-in/out laps are excluded. FastF1's track-status value ``1`` means the
    track was clear; if that field is unavailable, all otherwise valid laps are
    retained. Extreme times above 107% of the driver's fastest lap are removed
    from pace averages so safety-car and heavily delayed laps do not distort them.
    """
    clean = laps.dropna(subset=["LapTimeSeconds"]).copy()
    clean = clean[clean["PitInTime"].isna() & clean["PitOutTime"].isna()]
    if "TrackStatus" in clean and (clean["TrackStatus"].astype(str) == "1").any():
        clean = clean[clean["TrackStatus"].astype(str) == "1"]
    if not clean.empty:
        limit = clean["LapTimeSeconds"].min() * 1.07
        clean = clean[clean["LapTimeSeconds"] <= limit]
    return clean


def _build_stints(laps: pd.DataFrame, pace_laps: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    stint_laps = laps.dropna(subset=["Stint"])
    for stint_number, group in stint_laps.groupby("Stint", sort=True):
        pace_group = pace_laps[pace_laps["Stint"] == stint_number]
        average = pace_group["LapTimeSeconds"].mean()
        consistency = pace_group["LapTimeSeconds"].std(ddof=0) if len(pace_group) > 1 else np.nan
        trend = np.nan
        if len(pace_group) >= 3:
            # Seconds gained/lost per lap. This is a pace trend, not a pure tyre-
            # degradation measurement because fuel and track evolution also matter.
            trend = float(np.polyfit(pace_group["LapNumber"], pace_group["LapTimeSeconds"], 1)[0])
        compound = group["Compound"].mode().iloc[0] if not group.empty else "UNKNOWN"
        start_lap = int(group["LapNumber"].min())
        end_lap = int(group["LapNumber"].max())
        rows.append(
            {
                "Stint": int(stint_number),
                "Compound": compound.title(),
                "Starting Lap": start_lap,
                "Ending Lap": end_lap,
                "Average Lap Seconds": average,
                "Average Lap": _seconds_to_lap_time(average),
                "Number of Laps": end_lap - start_lap + 1,
                "Consistency Seconds": consistency,
                "Pace Trend Seconds Per Lap": trend,
            }
        )
    return pd.DataFrame(rows)


def analyze_driver(session: Any, driver_name: str) -> dict[str, Any]:
    """Calculate all UI metrics for one selected driver."""
    abbreviation = DRIVERS[driver_name]
    result = _result_row(session, abbreviation)
    laps = _clean_driver_laps(session, abbreviation)
    timed_laps = laps.dropna(subset=["LapTimeSeconds"])
    pace_laps = _timed_green_laps(laps)
    stints = _build_stints(laps, pace_laps)

    if timed_laps.empty:
        raise RaceDataError(f"FastF1 has no timed laps for {driver_name}.")

    position = pd.to_numeric(result.get("Position"), errors="coerce")
    classified = str(result.get("Status", "Unknown"))
    is_dnf = classified.lower() not in {"finished", "+1 lap", "+2 laps", "+3 laps"}
    fastest_seconds = float(timed_laps["LapTimeSeconds"].min())
    average_seconds = float(pace_laps["LapTimeSeconds"].mean()) if not pace_laps.empty else float(timed_laps["LapTimeSeconds"].mean())
    consistency = float(pace_laps["LapTimeSeconds"].std(ddof=0)) if len(pace_laps) > 1 else np.nan
    pit_stops = int(laps["PitInTime"].notna().sum())

    # A hat trick is pole, victory, and the race's fastest lap. A grand slam
    # additionally requires leading at every recorded timing line.
    # Use loaded lap timing instead of the optional results FastestLapTime
    # column. That column can be absent when FastF1 is working offline from its
    # cache, even though complete lap timing is available.
    field_lap_times = pd.to_timedelta(session.laps.get("LapTime"), errors="coerce")
    field_fastest_seconds = (
        field_lap_times.dt.total_seconds().min()
        if isinstance(field_lap_times, pd.Series) else np.nan
    )
    set_race_fastest_lap = bool(
        pd.notna(field_fastest_seconds)
        and abs(fastest_seconds - float(field_fastest_seconds)) < 0.001
    )
    won_race = bool(pd.notna(position) and int(position) == 1 and not is_dnf)
    started_on_pole = bool(pd.notna(result.get("GridPosition")) and int(result["GridPosition"]) == 1)
    recorded_positions = pd.to_numeric(laps.get("Position"), errors="coerce").dropna()
    led_every_recorded_lap = bool(not recorded_positions.empty and (recorded_positions == 1).all())

    fastest_stint = None
    if not stints.empty and stints["Average Lap Seconds"].notna().any():
        fastest_stint = stints.loc[stints["Average Lap Seconds"].idxmin()].to_dict()

    return {
        "driver": driver_name,
        "abbreviation": abbreviation,
        "start_position": int(result["GridPosition"]) if pd.notna(result.get("GridPosition")) else None,
        "finish_position": "DNF" if is_dnf else (int(position) if pd.notna(position) else "—"),
        "classified_position": int(position) if pd.notna(position) else None,
        "pit_stops": pit_stops,
        "average_lap_seconds": average_seconds,
        "average_lap": _seconds_to_lap_time(average_seconds),
        "fastest_lap_seconds": fastest_seconds,
        "fastest_lap": _seconds_to_lap_time(fastest_seconds),
        "status": "DNF" if is_dnf else classified,
        "official_status": classified,
        "is_dnf": is_dnf,
        "started_on_pole": started_on_pole,
        "won_race": won_race,
        "set_race_fastest_lap": set_race_fastest_lap,
        "hat_trick": started_on_pole and won_race and set_race_fastest_lap,
        "grand_slam": started_on_pole and won_race and set_race_fastest_lap and led_every_recorded_lap,
        "consistency_seconds": consistency,
        "laps": laps,
        "pace_laps": pace_laps,
        "stints": stints,
        "fastest_stint": fastest_stint,
    }


def generate_strategy_analysis(data: dict[str, Any]) -> str:
    """Create a detailed factual, rule-based race-engineer summary."""
    stints = data["stints"]
    recorded_laps = int(data["laps"]["LapNumber"].max())
    position_change = None
    if data["start_position"] is not None and data["classified_position"] is not None:
        position_change = data["start_position"] - data["classified_position"]

    outcome = (
        f"{data['driver']} started {ordinal(data['start_position'])} and completed {recorded_laps} recorded laps with "
        f"{data['pit_stops']} pit stop{'s' if data['pit_stops'] != 1 else ''}. "
    )
    if data["is_dnf"]:
        outcome += (
            f"The official status was “{data['official_status']}”. Because the car did not finish, the recorded strategy can only "
            "be assessed up to the final timed lap and is not labelled successful or unsuccessful."
        )
    else:
        movement = (
            f"a net gain of {position_change} position{'s' if position_change != 1 else ''}"
            if position_change and position_change > 0 else
            f"a net loss of {abs(position_change)} position{'s' if position_change != -1 else ''}"
            if position_change and position_change < 0 else "no net position change"
        )
        outcome += f"The car finished {ordinal(data['classified_position'])}, producing {movement} from the starting grid."

    if stints.empty:
        recorded_compounds = data["laps"].get("Compound", pd.Series(dtype=str)).dropna().astype(str)
        recorded_compounds = [compound.title() for compound in recorded_compounds.unique() if compound.upper() != "UNKNOWN"]
        compound_text = " → ".join(recorded_compounds) if recorded_compounds else "not identified in the timing feed"
        strategy = (
            f"The timing feed records {data['pit_stops']} pit stop{'s' if data['pit_stops'] != 1 else ''} and the available "
            f"compound record is {compound_text}. The race outcome and total pace can still be assessed even though the feed did "
            "not divide these laps into a complete stint sequence."
        )
        stint_detail = (
            f"Across {recorded_laps} recorded laps, the representative race average was {data['average_lap']} and the fastest "
            f"recorded lap was {data['fastest_lap']}. These whole-race measurements are used in place of a stint-to-stint comparison."
        )
    else:
        tyre_sequence = " → ".join(stints["Compound"].astype(str))
        longest = stints.loc[stints["Number of Laps"].idxmax()]
        strategy = (
            f"The recorded tyre sequence was {tyre_sequence} across {len(stints)} stint{'s' if len(stints) != 1 else ''}. "
            f"The longest phase was stint {int(longest['Stint'])} on {longest['Compound'].lower()} tyres, lasting "
            f"{int(longest['Number of Laps'])} laps."
        )
        stint_sentences = []
        for _, stint in stints.iterrows():
            trend = stint["Pace Trend Seconds Per Lap"]
            if pd.isna(trend):
                trend_text = "had too few representative laps for a reliable pace trend"
            elif trend > 0.08:
                trend_text = f"showed increasing lap times at {trend:+.3f} seconds per lap"
            elif trend < -0.08:
                trend_text = f"showed improving lap times at {trend:+.3f} seconds per lap"
            else:
                trend_text = f"remained broadly stable at {trend:+.3f} seconds per lap"
            stint_sentences.append(
                f"Stint {int(stint['Stint'])} ({stint['Compound']}, laps {int(stint['Starting Lap'])}–{int(stint['Ending Lap'])}) "
                f"averaged {stint['Average Lap']} and {trend_text}."
            )
        stint_detail = " ".join(stint_sentences)

    pace = f"Total representative race pace averaged {data['average_lap']}. "
    if data["fastest_stint"]:
        fastest = data["fastest_stint"]
        pace += (
            f"Stint {int(fastest['Stint'])} on {fastest['Compound'].lower()} tyres produced the quickest stint average at "
            f"{fastest['Average Lap']}. "
        )
    consistency = data["consistency_seconds"]
    if pd.notna(consistency):
        label = "very consistent" if consistency < 0.6 else "consistent" if consistency < 1.2 else "variable"
        pace += (
            f"Representative laps were {label}, with a standard deviation of {consistency:.2f} seconds. "
        )
    pace += (
        f"The fastest recorded lap was {data['fastest_lap']}, which was "
        f"{data['average_lap_seconds'] - data['fastest_lap_seconds']:.2f} seconds quicker than the representative race average."
    )

    interpretation = (
        "The pace-trend figures describe measured lap-time movement, not pure tyre degradation. Fuel burn, traffic, weather, "
        "track evolution, car management, and neutralisations can also change lap time; the timing data therefore does not claim "
        "that an untested alternative pit lap would have produced a better result."
    )
    return (
        f"<strong>Race outcome</strong><br>{outcome}<br><br>"
        f"<strong>Tyre and pit-stop execution</strong><br>{strategy}<br><br>"
        f"<strong>Stint-by-stint evidence</strong><br>{stint_detail}<br><br>"
        f"<strong>Pace and consistency</strong><br>{pace}<br><br>"
        f"<strong>Engineering interpretation</strong><br>{interpretation}"
    )


def ordinal(value: int | None) -> str:
    if value is None:
        return "an unknown position"
    suffix = "th" if 10 <= value % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(value % 10, "th")
    return f"{value}{suffix}"


def compare_drivers(all_data: dict[str, dict[str, Any]]) -> str:
    """Build the bottom-of-page learning summary from calculated values only."""
    if len(all_data) < 2:
        return "Analyze both Mercedes drivers to produce a complete team comparison."

    ant = all_data["Kimi Antonelli"]
    rus = all_data["George Russell"]
    finishers = [d for d in (ant, rus) if not d["is_dnf"]]
    if len(finishers) == 2:
        stronger = min(finishers, key=lambda d: d["classified_position"])
        strength = f"{stronger['driver']} had the stronger result, finishing in the higher position."
    elif len(finishers) == 1:
        strength = f"{finishers[0]['driver']} had the stronger classified result because the other Mercedes retired."
    else:
        strength = "Neither Mercedes reached the finish, so no driver is labelled as having the stronger completed race."

    combined = pd.concat([ant["laps"], rus["laps"]], ignore_index=True)
    compound_counts = combined.groupby("Compound")["LapNumber"].count()
    longest = compound_counts.idxmax().title() if not compound_counts.empty else "Unknown"
    consistency = (
        f"Antonelli’s representative-lap standard deviation was {ant['consistency_seconds']:.2f}s; "
        f"Russell’s was {rus['consistency_seconds']:.2f}s."
    )
    return f"{strength} Across both cars, {longest} tyres covered the most recorded laps. {consistency}"


def field_strategy_summary(session: Any) -> pd.DataFrame:
    """Return comparable result, pit-stop, fastest-lap, and tyre data for the field."""
    rows = []
    for _, result in session.results.iterrows():
        code = str(result.get("Abbreviation", ""))
        if not code:
            continue
        try:
            laps = _clean_driver_laps(session, code)
        except RaceDataError:
            laps = pd.DataFrame(columns=["LapTimeSeconds", "Compound", "PitInTime"])
        timed = laps.dropna(subset=["LapTimeSeconds"])
        compounds = [value.title() for value in laps["Compound"].drop_duplicates() if value != "UNKNOWN"]
        position = pd.to_numeric(result.get("Position"), errors="coerce")
        rows.append({
            "Driver": str(result.get("FullName", code)),
            "Code": code,
            "Start": int(result["GridPosition"]) if pd.notna(result.get("GridPosition")) else "—",
            "Finish": int(position) if pd.notna(position) else "—",
            "Status": str(result.get("Status", "Unknown")),
            "Pit Stops": int(laps["PitInTime"].notna().sum()),
            "Fastest Lap": _seconds_to_lap_time(timed["LapTimeSeconds"].min()) if not timed.empty else "—",
            "Tyre Sequence": " → ".join(compounds) if compounds else "Unknown",
        })
    return pd.DataFrame(rows)


def all_driver_pit_stops(session: Any) -> pd.DataFrame:
    """Build a detailed pit-stop log for every driver in one race.

    Duration is measured from the FastF1 pit-entry timestamp to the following
    pit-exit timestamp. It therefore represents total pit-lane transit time,
    not the car's stationary wheel-change time.
    """
    driver_names = {
        str(row.get("Abbreviation", "")): str(row.get("FullName", row.get("Abbreviation", "")))
        for _, row in session.results.iterrows()
    }
    rows = []
    for code, full_name in driver_names.items():
        if not code:
            continue
        try:
            laps = _clean_driver_laps(session, code).reset_index(drop=True)
        except RaceDataError:
            continue
        stop_number = 0
        for index, lap in laps.iterrows():
            if pd.isna(lap.get("PitInTime")):
                continue
            stop_number += 1
            later = laps.iloc[index + 1:]
            exit_rows = later[later["PitOutTime"].notna()] if "PitOutTime" in later else pd.DataFrame()
            pit_out = exit_rows.iloc[0] if not exit_rows.empty else None
            duration = np.nan
            out_lap = "—"
            fitted = "Unknown"
            if pit_out is not None:
                duration = (pit_out["PitOutTime"] - lap["PitInTime"]).total_seconds()
                out_lap = int(pit_out["LapNumber"])
                fitted = str(pit_out["Compound"]).title()
            rows.append({
                "Driver": full_name,
                "Code": code,
                "Stop": stop_number,
                "Pit-in Lap": int(lap["LapNumber"]),
                "Pit-out Lap": out_lap,
                "Tyre Fitted": fitted,
                "Pit-lane Duration Seconds": duration,
                "Pit-lane Duration": f"{duration:.3f} s" if pd.notna(duration) and duration >= 0 else "Unavailable",
            })
    return pd.DataFrame(rows)


def weather_summary(session: Any) -> dict[str, Any]:
    """Summarize the official session weather feed without inferring causation."""
    try:
        weather = session.weather_data
    except Exception:
        return {"available": False}
    if weather is None or weather.empty:
        return {"available": False}
    rainfall = weather.get("Rainfall", pd.Series(False, index=weather.index)).fillna(False).astype(bool)
    def average(column: str) -> float | None:
        if column not in weather:
            return None
        values = pd.to_numeric(weather[column], errors="coerce")
        return float(values.mean()) if values.notna().any() else None
    return {
        "available": True,
        "rain_recorded": bool(rainfall.any()),
        "rain_samples": int(rainfall.sum()),
        "samples": len(weather),
        "air_temp": average("AirTemp"),
        "track_temp": average("TrackTemp"),
        "humidity": average("Humidity"),
        "wind_speed": average("WindSpeed"),
    }


def safety_car_periods(session: Any) -> list[dict[str, Any]]:
    """Convert track-status codes into approximate lap ranges for SC and VSC periods."""
    laps = session.laps[["LapNumber", "TrackStatus"]].dropna(subset=["LapNumber"]).copy()
    periods = []
    for label, codes in (("Safety Car", {"4"}), ("Virtual Safety Car", {"6", "7"})):
        affected = sorted(set(int(lap) for lap, status in zip(laps["LapNumber"], laps["TrackStatus"].astype(str)) if any(code in status for code in codes)))
        if not affected:
            continue
        start = previous = affected[0]
        for lap in affected[1:] + [None]:
            if lap is not None and lap <= previous + 1:
                previous = lap
                continue
            periods.append({"Type": label, "Starting Lap": start, "Ending Lap": previous, "Number of Laps": previous - start + 1})
            if lap is not None:
                start = previous = lap
    return sorted(periods, key=lambda item: item["Starting Lap"])
