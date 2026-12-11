with source as (

    select * from {{ source('openmeteo', 'daily_weather') }}

),

renamed as (

    select
        resort_name,
        cast(date as date) as weather_date,
        round(cast(snowfall_sum as double) / 2.54, 2) as snowfall_in,
        round(cast(rain_sum as double) / 25.4, 2) as rain_in,
        round(cast(temperature_2m_max as double) * 9 / 5 + 32, 1) as high_f,
        round(cast(temperature_2m_min as double) * 9 / 5 + 32, 1) as low_f,
        round(cast(wind_gusts_10m_max as double) / 1.609344, 1) as wind_gust_mph,
        cast(grid_elevation_m as double) as grid_elevation_m,
        cast(extracted_at as timestamp) as extracted_at

    from source

)

select * from renamed
