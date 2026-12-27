-- Tomorrow's schedule by technician (the demo query).
SELECT t.name AS technician, s.slot_id AS slot, c.name AS customer,
       COALESCE(v.appliance, w.appliance) AS appliance, s.status, s.reason
FROM schedule s
JOIN technicians t       ON t.id = s.technician_id
LEFT JOIN visits v       ON v.id = s.visit_id
LEFT JOIN waiting_list w ON w.id = s.waiting_id
JOIN customers c         ON c.id = COALESCE(v.customer_id, w.customer_id)
WHERE s.visit_date = CURRENT_DATE + 1
ORDER BY t.name, s.slot_id;
