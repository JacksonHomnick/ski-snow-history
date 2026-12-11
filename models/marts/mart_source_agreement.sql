-- Question 4: how far modeled snow depth is from what the resort's station measured,
-- by resort and month, over days both sources reported.

with daily as (

    select * from {{ ref('fct_resort_daily_snow') }}

),

paired as (

    select
        modeled.resort_name,
        month(modeled.snow_date) as month_number,
        strftime(modeled.snow_date, '%b') as month_name,
        modeled.snow_depth_in as modeled_depth_in,
        observed.snow_depth_in as observed_depth_in
    from daily as modeled
    inner join daily as observed
        on modeled.resort_name = observed.resort_name
        and modeled.snow_date = observed.snow_date
        and observed.source = 'observed'
    where modeled.source = 'modeled'
        and modeled.snow_depth_in is not null
        and observed.snow_depth_in is not null

),

by_month as (

    select
        resort_name,
        month_number,
        month_name,
        count(*) as paired_days,
        round(avg(modeled_depth_in), 1) as avg_modeled_depth_in,
        round(avg(observed_depth_in), 1) as avg_observed_depth_in,
        round(avg(modeled_depth_in - observed_depth_in), 1) as avg_gap_in
    from paired
    group by 1, 2, 3

)

select
    by_month.*,
    round(by_month.avg_modeled_depth_in / nullif(by_month.avg_observed_depth_in, 0), 2)
        as modeled_to_observed_ratio,
    resorts.region,
    resorts.station_name,
    resorts.station_network,
    resorts.station_distance_km,
    resorts.station_elevation_gap_m,
    -- A station far above or below the resort measures different snow than the slopes get.
    abs(resorts.station_elevation_gap_m) > 500 as has_large_elevation_gap

from by_month
inner join {{ ref('dim_resort') }} as resorts
    on by_month.resort_name = resorts.resort_name
