{{
    config(
        materialized='incremental',
        unique_key=['resort_name', 'snow_date', 'source'],
        incremental_strategy='delete+insert',
        on_schema_change='fail'
    )
}}

-- One row per resort per day per source: 'modeled' (Open Meteo) or 'observed' (GHCN station).
-- Incremental: a run after the first only rebuilds the last 14 days and anything newer,
-- because stations sometimes report late.

with modeled as (

    select
        resort_name,
        weather_date as snow_date,
        'modeled' as source,
        snowfall_in,
        snow_depth_in,
        rain_in,
        high_f,
        low_f,
        wind_gust_mph
    from {{ ref('int_resort_daily_modeled') }}

),

observed as (

    select
        resort_name,
        observation_date as snow_date,
        'observed' as source,
        snowfall_in,
        snow_depth_in,
        cast(null as double) as rain_in,
        cast(null as double) as high_f,
        cast(null as double) as low_f,
        cast(null as double) as wind_gust_mph
    from {{ ref('int_resort_daily_observed') }}

),

unioned as (

    select * from modeled
    union all
    select * from observed

)

select * from unioned

{% if is_incremental() %}
where snow_date >= (select max(snow_date) - interval 14 day from {{ this }})
{% endif %}
