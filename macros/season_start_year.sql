{#
    The year a ski season starts in. Seasons run Nov 1 to Apr 30, so
    Nov and Dec belong to that year's season, and Jan to Apr belong to
    the season that started the year before. May to Oct get null.
#}
{% macro season_start_year(date_column) %}
    case
        when month({{ date_column }}) >= 11 then year({{ date_column }})
        when month({{ date_column }}) <= 4 then year({{ date_column }}) - 1
    end
{% endmacro %}
