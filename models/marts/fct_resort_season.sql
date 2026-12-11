-- One row per resort per season: totals from both sources and that winter's El Nino phase.

with daily as (

    select
        daily.*,
        dates.season_start_year,
        dates.season_label
    from {{ ref('fct_resort_daily_snow') }} as daily
    inner join {{ ref('dim_date') }} as dates
        on daily.snow_date = dates.calendar_date

),

by_source as (

    select
        resort_name,
        season_start_year,
        season_label,
        sum(snowfall_in) filter (where source = 'modeled') as modeled_snowfall_in,
        sum(rain_in) filter (where source = 'modeled') as modeled_rain_in,
        count(*) filter (where source = 'modeled' and rain_in >= 0.1) as modeled_rain_days,
        max(snow_depth_in) filter (where source = 'modeled') as modeled_peak_depth_in,
        sum(snowfall_in) filter (where source = 'observed') as observed_snowfall_in,
        count(snowfall_in) filter (where source = 'observed') as observed_snowfall_days,
        max(snow_depth_in) filter (where source = 'observed') as observed_peak_depth_in,
        count(snow_depth_in) filter (where source = 'observed') as observed_depth_days,
        count(*) filter (where source = 'modeled') as modeled_days
    from daily
    group by 1, 2, 3

)

select
    by_source.resort_name,
    by_source.season_start_year,
    by_source.season_label,
    round(by_source.modeled_snowfall_in, 1) as modeled_snowfall_in,
    round(by_source.modeled_rain_in, 1) as modeled_rain_in,
    by_source.modeled_rain_days,
    round(by_source.modeled_peak_depth_in, 1) as modeled_peak_depth_in,
    -- A station season total only counts when the station reported most days.
    case
        when by_source.observed_snowfall_days >= 0.8 * by_source.modeled_days
            then round(by_source.observed_snowfall_in, 1)
    end as observed_snowfall_in,
    case
        when by_source.observed_depth_days >= 0.8 * by_source.modeled_days
            then by_source.observed_peak_depth_in
    end as observed_peak_depth_in,
    by_source.modeled_days,
    by_source.modeled_days >= 181 as is_complete_season,
    enso.enso_phase,
    enso.enso_strength,
    enso.oni_anomaly_c

from by_source
left join {{ ref('int_enso_by_season') }} as enso
    on by_source.season_start_year = enso.season_start_year
