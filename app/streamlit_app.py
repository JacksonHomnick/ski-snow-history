"""Ski Snow History dashboard: 20 seasons of snow at 32 Ikon and Epic resorts."""

from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

DATA_DIR = Path(__file__).resolve().parent / "data"

st.set_page_config(page_title="Ski Snow History", page_icon="❄️", layout="wide")


@st.cache_data
def load(name):
    return pd.read_csv(DATA_DIR / f"{name}.csv")


resorts = load("dim_resort")
weeks = load("week_history").merge(resorts[["resort_name", "region"]], on="resort_name")
best = load("best_weeks")
enso = load("enso_effect")
agreement = load("source_agreement")
oni = load("oni_latest").iloc[0]

st.title("Ski Snow History")
st.caption(
    "20 seasons (2006 to 07 through 2025 to 26) of daily snow and weather at 32 Ikon and "
    "Epic resorts, modeled by Open Meteo and measured at nearby NOAA stations. "
    "Built with dbt and DuckDB."
)

with st.sidebar:
    region = st.radio("Region", ["All", "East", "West"], horizontal=True)
    names = sorted(resorts["resort_name"] if region == "All"
                   else resorts.loc[resorts["region"] == region, "resort_name"])
    picked = st.multiselect("Resorts", names, default=[])
    shown = picked or names


# 32 lines on one chart is unreadable, so the rain chart starts with a few well known
# resorts until you pick your own in the sidebar.
RAIN_DEFAULTS = {
    "All": ["Snowshoe", "Killington", "Stowe", "Alta", "Vail", "Palisades Tahoe"],
    "East": ["Snowshoe", "Seven Springs", "Killington", "Stowe", "Sunday River", "Tremblant"],
    "West": ["Alta", "Vail", "Jackson Hole", "Big Sky", "Palisades Tahoe", "Mammoth"],
}


def week_order(frame):
    return frame.sort_values("week_of_season")["week_starts"].drop_duplicates().tolist()


best_tab, rain_tab, enso_tab, model_tab = st.tabs(
    ["Best weeks", "Rain risk", "El Nino", "Model vs station"])

with best_tab:
    st.subheader("Which weeks are best at each resort?")
    st.write("Score: average weekly snowfall, minus 4 points per inch of rain. "
             "Weeks with a base under 12 inches are left out, except at resorts whose "
             "natural base never gets that deep; those run on snowmaking.")
    top = best[best["resort_name"].isin(shown) & (best["week_rank"] == 1)]
    st.dataframe(
        top[["resort_name", "region", "week_starts", "avg_snowfall_in",
             "pct_weeks_6in_snow", "pct_weeks_rain", "median_base_in", "relies_on_snowmaking"]]
        .sort_values("avg_snowfall_in", ascending=False)
        .rename(columns={"resort_name": "Resort", "region": "Region",
                         "week_starts": "Best week starts", "avg_snowfall_in": "Avg snow (in)",
                         "pct_weeks_6in_snow": "6 inch weeks (%)", "pct_weeks_rain": "Rainy weeks (%)",
                         "median_base_in": "Median base (in)",
                         "relies_on_snowmaking": "Snowmaking"}),
        hide_index=True, width="stretch")

    resort = st.selectbox("Snow by week at", shown)
    one = weeks[weeks["resort_name"] == resort]
    st.altair_chart(
        alt.Chart(one).mark_bar().encode(
            x=alt.X("week_starts:N", sort=week_order(one), title="Week starting"),
            y=alt.Y("avg_snowfall_in:Q", title="Average modeled snowfall (in)"),
            tooltip=["week_starts", "avg_snowfall_in", "pct_weeks_6in_snow", "pct_weeks_rain"],
        ).properties(height=320),
        width="stretch")

with rain_tab:
    st.subheader("How often does a trip get rained on?")
    st.write("Share of seasons with a quarter inch or more of rain that week.")
    rain_resorts = picked or RAIN_DEFAULTS[region]
    if not picked:
        st.caption(f"Showing {len(rain_resorts)} resorts: {', '.join(rain_resorts)}. "
                   "Pick resorts in the sidebar to compare others.")
    rain = weeks[weeks["resort_name"].isin(rain_resorts)]
    st.altair_chart(
        alt.Chart(rain).mark_line(point=True).encode(
            x=alt.X("week_starts:N", sort=week_order(rain), title="Week starting"),
            y=alt.Y("pct_weeks_rain:Q", title="Seasons with a rainy week (%)"),
            color=alt.Color("resort_name:N", title="Resort"),
            tooltip=["resort_name", "week_starts", "pct_weeks_rain"],
        ).properties(height=380),
        width="stretch")
    # Dec 1 to Mar 31 is weeks 5 to 22 of the season.
    winter_weeks = weeks[weeks["week_of_season"].between(5, 22)]
    by_region = winter_weeks.groupby("region")["pct_weeks_rain"].mean().round().astype(int)
    st.write(f"Across Dec to Mar weeks, an average East resort week is rainy in "
             f"{by_region.get('East', 0)}% of seasons; a West resort week, "
             f"{by_region.get('West', 0)}%.")

with enso_tab:
    st.subheader("Does El Nino help Utah or Vermont more?")
    phase = "El Nino" if oni["oni_anomaly_c"] >= 0.5 else "La Nina" if oni["oni_anomaly_c"] <= -0.5 else "Neutral"
    st.info(f"Latest index: {oni['season_code']} {int(oni['center_year'])} at "
            f"{oni['oni_anomaly_c']:+.2f} °C, so this winter is {phase}.")
    pick = st.radio("Phase", ["El Nino", "La Nina"], horizontal=True, key="phase")
    effect = enso[enso["resort_name"].isin(shown) & (enso["enso_phase"] == pick)]
    st.altair_chart(
        alt.Chart(effect).mark_bar().encode(
            x=alt.X("snowfall_vs_average_pct:Q", title=f"Snowfall in {pick} winters vs average (%)"),
            y=alt.Y("resort_name:N", sort="-x", title=None),
            color=alt.Color("region:N", title="Region"),
            tooltip=["resort_name", "seasons", "avg_modeled_snowfall_in",
                     "snowfall_vs_average_pct", "peak_depth_vs_average_pct"],
        ).properties(height=max(300, 22 * len(effect))),
        width="stretch")

with model_tab:
    st.subheader("How far off is modeled snow from what stations measured?")
    st.write("Modeled snow depth divided by measured depth, Dec to Mar. "
             "1.0 means they agree; 0.5 means the model shows half the snow.")
    winter = agreement[agreement["month_number"].isin([12, 1, 2, 3]) & agreement["resort_name"].isin(shown)]
    # Weight each month by its paired days, so months with more data count more.
    winter = winter.assign(
        modeled_x_days=winter["avg_modeled_depth_in"] * winter["paired_days"],
        observed_x_days=winter["avg_observed_depth_in"] * winter["paired_days"])
    ratio = (winter.groupby(["resort_name", "region", "station_name", "station_distance_km",
                             "station_elevation_gap_m"], as_index=False)
             [["modeled_x_days", "observed_x_days"]].sum())
    ratio["ratio"] = (ratio["modeled_x_days"] / ratio["observed_x_days"]).round(2)
    if ratio.empty:
        st.write("No resort in this filter has a matched station.")
    st.altair_chart(
        alt.Chart(ratio).mark_bar().encode(
            x=alt.X("ratio:Q", title="Modeled depth / measured depth"),
            y=alt.Y("resort_name:N", sort="x", title=None),
            color=alt.Color("region:N", title="Region"),
            tooltip=["resort_name", "station_name", "station_distance_km",
                     "station_elevation_gap_m", "ratio"],
        ).properties(height=max(300, 22 * len(ratio))),
        width="stretch")
    st.caption("Stations sit near resorts, not on them. A station far below a resort "
               "measures less snow than the slopes get, which pushes the ratio up.")

st.divider()
st.caption("Weather data by Open-Meteo.com (CC BY 4.0). Station data: NOAA GHCN Daily. "
           "El Nino index: NOAA Climate Prediction Center.")
