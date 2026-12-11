-- Every resort with weather history gets 3 best weeks.
-- A resort missing here was silently dropped by a filter.
with resorts_with_history as (

    select distinct resort_name
    from {{ ref('fct_resort_week_history') }}

)

select resorts_with_history.resort_name, count(best.week_rank) as weeks
from resorts_with_history
left join {{ ref('mart_best_weeks') }} as best
    on resorts_with_history.resort_name = best.resort_name
group by 1
having count(best.week_rank) <> 3
