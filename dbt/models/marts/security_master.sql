-- The golden table: securities that passed every rule
select * exclude (status, review_reason) from {{ ref('crosswalk') }} where status = 'resolved'
