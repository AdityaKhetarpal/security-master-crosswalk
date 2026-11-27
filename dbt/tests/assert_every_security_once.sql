-- Every universe security is in exactly one of the security master and the review queue
with u as (select count(*) as n from {{ ref('stg_universe') }}),
     m as (select count(*) as n from {{ ref('security_master') }}),
     q as (select count(*) as n from {{ ref('review_queue') }}),
     overlap as (select count(*) as n from {{ ref('security_master') }} join {{ ref('review_queue') }} using (security_id))
select * from u, m, q, overlap where u.n <> m.n + q.n or overlap.n > 0
