-- One row per season day (Nov 1 to Apr 30), through the season after the last full one,
-- so the daily load of the current season has dates to join to.

with days as (

    select cast(day as date) as calendar_date
    from generate_series(
        make_date({{ var('first_season') }}, 11, 1),
        make_date({{ var('last_season') }} + 2, 4, 30),
        interval 1 day
    ) as t(day)

),

season_days as (

    select
        calendar_date,
        {{ season_start_year('calendar_date') }} as season_start_year
    from days
    where month(calendar_date) in (11, 12, 1, 2, 3, 4)

)

select
    calendar_date,
    season_start_year,
    season_start_year || ' to ' || right(cast(season_start_year + 1 as varchar), 2) as season_label,
    calendar_date - make_date(season_start_year, 11, 1) + 1 as day_of_season,
    least(26, (calendar_date - make_date(season_start_year, 11, 1)) // 7 + 1) as week_of_season,
    month(calendar_date) as month_number,
    strftime(calendar_date, '%b') as month_name,
    dayofweek(calendar_date) in (0, 6) as is_weekend,
    -- Peak crowd dates: Christmas to New Year, and the Monday holiday weekends.
    (month(calendar_date) = 12 and day(calendar_date) >= 24)
        or (month(calendar_date) = 1 and day(calendar_date) = 1) as is_holiday_week,
    (month(calendar_date) = 1 and dayofweek(calendar_date) = 1 and day(calendar_date) between 15 and 21)
        as is_mlk_day,
    (month(calendar_date) = 2 and dayofweek(calendar_date) = 1 and day(calendar_date) between 15 and 21)
        as is_presidents_day

from season_days
