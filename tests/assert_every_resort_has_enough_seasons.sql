-- Every resort needs enough complete seasons for its averages to mean something.
-- CI sets min_seasons to 1, since it runs on a small sample.
select resorts.resort_name, count(seasons.season_start_year) as complete_seasons
from {{ ref('dim_resort') }} as resorts
left join {{ ref('fct_resort_season') }} as seasons
    on resorts.resort_name = seasons.resort_name
    and seasons.is_complete_season
group by 1
having count(seasons.season_start_year) < {{ var('min_seasons') }}
