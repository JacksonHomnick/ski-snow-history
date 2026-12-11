select resort_name, snow_date, source, snow_depth_in
from {{ ref('fct_resort_daily_snow') }}
where snow_depth_in < 0
