-- Season models hold Nov to Apr only.
select resort_name, snow_date, source
from {{ ref('fct_resort_daily_snow') }}
where month(snow_date) not in (11, 12, 1, 2, 3, 4)
