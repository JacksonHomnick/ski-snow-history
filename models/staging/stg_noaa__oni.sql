with source as (

    select * from {{ source('noaa', 'oni') }}

),

renamed as (

    select
        season_code,
        cast(year as integer) as center_year,
        -- Each window is named by its 3 month initials; its middle month is the 2nd.
        case season_code
            when 'DJF' then 1 when 'JFM' then 2 when 'FMA' then 3
            when 'MAM' then 4 when 'AMJ' then 5 when 'MJJ' then 6
            when 'JJA' then 7 when 'JAS' then 8 when 'ASO' then 9
            when 'SON' then 10 when 'OND' then 11 when 'NDJ' then 12
        end as center_month,
        cast(total_c as double) as nino34_temp_c,
        cast(anomaly_c as double) as oni_anomaly_c

    from source

)

select * from renamed
