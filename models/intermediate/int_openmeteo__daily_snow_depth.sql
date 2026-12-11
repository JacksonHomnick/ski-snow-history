-- Snow depth only comes hourly. One number per day: the deepest it got.

select
    resort_name,
    cast(observed_at as date) as weather_date,
    max(snow_depth_in) as snow_depth_in

from {{ ref('stg_openmeteo__hourly_snow_depth') }}
group by 1, 2
