select resort_name, snow_date, rain_in
from {{ ref('fct_resort_daily_snow') }}
where rain_in < 0
