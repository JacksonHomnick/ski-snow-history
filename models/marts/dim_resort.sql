-- One row per resort, with its matched snow station.

with resorts as (

    select * from {{ ref('resorts') }}

),

stations as (

    select * from {{ ref('resort_stations') }}

)

select
    resorts.name as resort_name,
    resorts.state,
    case
        when resorts.state in ('CO', 'UT', 'WY', 'MT', 'NM', 'CA') then 'West'
        else 'East'
    end as region,
    resorts.pass,
    resorts.latitude,
    resorts.longitude,
    resorts.elevation_m,
    stations.station_id,
    stations.station_name,
    stations.station_network,
    stations.distance_km as station_distance_km,
    stations.elevation_gap_m as station_elevation_gap_m,
    stations.snow_depth_coverage_pct as station_coverage_pct

from resorts
left join stations
    on resorts.name = stations.resort_name
