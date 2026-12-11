with source as (

    select * from {{ source('openmeteo', 'hourly_snow_depth') }}

),

renamed as (

    select
        resort_name,
        cast(time as timestamp) as observed_at,
        round(cast(snow_depth as double) * 39.3701, 1) as snow_depth_in,
        cast(extracted_at as timestamp) as extracted_at

    from source

)

select * from renamed
