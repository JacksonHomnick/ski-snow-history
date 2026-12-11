with source as (

    select * from {{ source('ghcn', 'daily_snow') }}

),

renamed as (

    select
        station_id,
        cast(date as date) as observation_date,
        cast(nullif(snowfall, '') as double) as snowfall_in,
        cast(nullif(snow_depth, '') as double) as snow_depth_in

    from source

)

select * from renamed
