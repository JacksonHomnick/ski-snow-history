-- Question 1: the best weeks of the season at each resort.
-- Score: average weekly snowfall minus 4 points per inch of rain, since rain
-- melts and crusts what fell.
-- Base: the modeled base at the resort's elevation, the same way for every resort.
-- Station depth is shown beside it, but stations sit near resorts, not on them,
-- and a valley station misses most of the mountain's snow.
-- Weeks with a base under 12 inches are left out, except at resorts whose natural
-- base never reaches 12 inches. Those run on snowmaking, so they're kept and flagged.

with history as (

    select * from {{ ref('fct_resort_week_history') }}

),

with_base_rule as (

    select
        history.*,
        max(median_modeled_depth_in) over (partition by resort_name) < 12
            as relies_on_snowmaking
    from history

),

scored as (

    select
        with_base_rule.*,
        round(avg_snowfall_in - 4 * avg_rain_in, 2) as week_score
    from with_base_rule
    where relies_on_snowmaking or median_modeled_depth_in >= 12

),

ranked as (

    select
        scored.*,
        row_number() over (
            partition by resort_name
            order by week_score desc, week_of_season
        ) as week_rank
    from scored

)

select
    ranked.resort_name,
    resorts.region,
    resorts.state,
    ranked.week_rank,
    ranked.week_of_season,
    ranked.week_starts,
    ranked.week_score,
    ranked.avg_snowfall_in,
    ranked.pct_weeks_6in_snow,
    ranked.avg_rain_in,
    ranked.pct_weeks_rain,
    ranked.median_modeled_depth_in as median_base_in,
    ranked.median_observed_depth_in as median_station_base_in,
    ranked.relies_on_snowmaking

from ranked
inner join {{ ref('dim_resort') }} as resorts
    on ranked.resort_name = resorts.resort_name
where ranked.week_rank <= 3
