-- No resolved security may carry a disagreement or an inactive reported LEI
select security_id from {{ ref('security_master') }}
where leis_agree = false or reported_lei_status not in ('ISSUED', 'LAPSED')
