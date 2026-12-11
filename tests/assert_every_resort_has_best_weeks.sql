-- Every resort gets 3 best weeks. A resort missing here was silently dropped by a filter.
select resorts.resort_name, count(best.week_rank) as weeks
from {{ ref('dim_resort') }} as resorts
left join {{ ref('mart_best_weeks') }} as best
    on resorts.resort_name = best.resort_name
group by 1
having count(best.week_rank) <> 3
