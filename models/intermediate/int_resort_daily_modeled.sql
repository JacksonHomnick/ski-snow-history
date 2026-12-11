-- One row per resort per season day of modeled weather, with that day's snow depth.

with weather as (

    select * from {{ ref('stg_openmeteo__daily_weather') }}

),

depth as (

    select * from {{ ref('int_openmeteo__daily_snow_depth') }}

)

select
    weather.resort_name,
    weather.weather_date,
    {{ season_start_year('weather.weather_date') }} as season_start_year,
    weather.snowfall_in,
    depth.snow_depth_in,
    weather.rain_in,
    weather.high_f,
    weather.low_f,
    weather.wind_gust_mph

from weather
left join depth
    on weather.resort_name = depth.resort_name
    and weather.weather_date = depth.weather_date
where month(weather.weather_date) in (11, 12, 1, 2, 3, 4)
