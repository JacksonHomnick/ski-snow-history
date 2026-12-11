-- Each ski season's El Nino or La Nina phase, from the Dec, Jan, Feb window,
-- when the pattern peaks. Thresholds follow NOAA's: 0.5 °C either way.

with djf as (

    select
        center_year - 1 as season_start_year,
        oni_anomaly_c
    from {{ ref('stg_noaa__oni') }}
    where season_code = 'DJF'

)

select
    season_start_year,
    oni_anomaly_c,
    case
        when oni_anomaly_c >= 0.5 then 'El Nino'
        when oni_anomaly_c <= -0.5 then 'La Nina'
        else 'Neutral'
    end as enso_phase,
    case
        when abs(oni_anomaly_c) >= 2.0 then 'Very strong'
        when abs(oni_anomaly_c) >= 1.5 then 'Strong'
        when abs(oni_anomaly_c) >= 1.0 then 'Moderate'
        when abs(oni_anomaly_c) >= 0.5 then 'Weak'
        else 'None'
    end as enso_strength

from djf
