-- Business numbers for one run, overall and by universe group
select
    coalesce(universe_group, 'all') as universe_group,
    count(*) as securities,
    count(*) filter (where status = 'resolved') as resolved,
    count(*) filter (where status = 'review') as review,
    round(1000.0 * count(*) filter (where status = 'review') / count(*), 1) as review_per_1000,
    sum(value_usd) as value_usd,
    sum(value_usd) filter (where status = 'resolved') as value_usd_resolved
from {{ ref('crosswalk') }}
group by rollup (universe_group)
