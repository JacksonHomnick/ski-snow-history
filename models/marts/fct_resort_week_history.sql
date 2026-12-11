-- One row per resort per week of the season (week 1 starts Nov 1), summarizing every
-- complete season. Snowfall and rain are modeled, so they show timing well but undercount
-- mountain snow; base depth comes from both sources.

with daily as (

    select
        daily.*,
        dates.season_start_year,
        dates.week_of_season
    from {{ ref('fct_resort_daily_snow') }} as daily
    inner join {{ ref('dim_date') }} as dates
        on daily.snow_date = dates.calendar_date
    where dates.season_start_year <= {{ var('last_season') }}

),

weekly as (

    select
        resort_name,
        season_start_year,
        week_of_season,
        sum(snowfall_in) filter (where source = 'modeled') as snowfall_in,
        sum(rain_in) filter (where source = 'modeled') as rain_in,
        avg(snow_depth_in) filter (where source = 'modeled') as modeled_depth_in,
        avg(snow_depth_in) filter (where source = 'observed') as observed_depth_in
    from daily
    group by 1, 2, 3

)

select
    resort_name,
    week_of_season,
    -- Label each week by its start date in a year without Feb 29.
    strftime(date '2025-11-01' + cast((week_of_season - 1) * 7 as integer), '%b %-d') as week_starts,
    -- Count only seasons with modeled data that week, so a gap can't pull the shares down.
    count(snowfall_in) as seasons,
    round(avg(snowfall_in), 1) as avg_snowfall_in,
    round(median(snowfall_in), 1) as median_snowfall_in,
    round(100.0 * count(*) filter (where snowfall_in >= 6) / count(snowfall_in)) as pct_weeks_6in_snow,
    round(avg(rain_in), 2) as avg_rain_in,
    round(100.0 * count(*) filter (where rain_in >= 0.25) / count(rain_in)) as pct_weeks_rain,
    round(median(modeled_depth_in), 1) as median_modeled_depth_in,
    round(median(observed_depth_in), 1) as median_observed_depth_in

from weekly
group by 1, 2
