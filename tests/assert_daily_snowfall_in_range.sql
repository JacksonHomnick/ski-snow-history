-- No day has negative snowfall or more than 60 inches. Either would mean a unit or parsing error.
select resort_name, snow_date, source, snowfall_in
from {{ ref('fct_resort_daily_snow') }}
where snowfall_in < 0 or snowfall_in > 60
