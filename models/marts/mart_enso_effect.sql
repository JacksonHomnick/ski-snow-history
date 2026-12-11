-- Question 3: how each resort's snow changes in El Nino and La Nina winters,
-- compared with its own average over complete seasons.

with seasons as (

    select * from {{ ref('fct_resort_season') }}
    where is_complete_season

),

averages as (

    select
        resort_name,
        avg(modeled_snowfall_in) as avg_snowfall_in,
        avg(observed_peak_depth_in) as avg_peak_depth_in
    from seasons
    group by 1

),

by_phase as (

    select
        resort_name,
        enso_phase,
        count(*) as seasons,
        avg(modeled_snowfall_in) as phase_snowfall_in,
        avg(observed_peak_depth_in) as phase_peak_depth_in
    from seasons
    group by 1, 2

)

select
    by_phase.resort_name,
    resorts.region,
    resorts.state,
    by_phase.enso_phase,
    by_phase.seasons,
    round(by_phase.phase_snowfall_in, 1) as avg_modeled_snowfall_in,
    round(100 * (by_phase.phase_snowfall_in / averages.avg_snowfall_in - 1)) as snowfall_vs_average_pct,
    round(by_phase.phase_peak_depth_in, 1) as avg_observed_peak_depth_in,
    round(100 * (by_phase.phase_peak_depth_in / averages.avg_peak_depth_in - 1)) as peak_depth_vs_average_pct

from by_phase
inner join averages
    on by_phase.resort_name = averages.resort_name
inner join {{ ref('dim_resort') }} as resorts
    on by_phase.resort_name = resorts.resort_name
