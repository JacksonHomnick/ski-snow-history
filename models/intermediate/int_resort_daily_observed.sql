-- One row per resort per season day of snow measured at the resort's matched station.
-- Several resorts can share one station, so a station day can appear more than once.

with stations as (

    select * from {{ ref('resort_stations') }}

),

snow as (

    select * from {{ ref('stg_ghcn__daily_snow') }}

)

select
    stations.resort_name,
    stations.station_id,
    snow.observation_date,
    {{ season_start_year('snow.observation_date') }} as season_start_year,
    snow.snowfall_in,
    snow.snow_depth_in

from stations
inner join snow
    on stations.station_id = snow.station_id
where month(snow.observation_date) in (11, 12, 1, 2, 3, 4)
