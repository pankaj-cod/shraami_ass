-- Mock data only. 555 numbers are not real customers.
INSERT INTO technicians VALUES (1, 'Ravi'), (2, 'Imran'), (3, 'Sunita');
INSERT INTO slots VALUES ('09-11', '9 to 11 am'), ('11-13', '11 am to 1 pm'), ('14-16', '2 to 4 pm'), ('16-18', '4 to 6 pm');

INSERT INTO customers (id, name, phone, language) VALUES
 (1,'Asha','+91-555-0001','en'), (2,'Bharat','+91-555-0002','en'), (3,'Charu','+91-555-0003','en'),
 (4,'Dev','+91-555-0004','en'), (5,'Esha','+91-555-0005','en'), (6,'Farhan','+91-555-0006','en'),
 (7,'Gita','+91-555-0007','en'), (8,'Harish','+91-555-0008','en'), (9,'Indu','+91-555-0009','hi'),
 (10,'Jatin','+91-555-0010','en'),
 (11,'Kavya','+91-555-0011','hi'), (12,'Lalit','+91-555-0012','en'), (13,'Meena','+91-555-0013','en'),
 (14,'Nitin','+91-555-0014','en');

INSERT INTO visits (id, customer_id, appliance, visit_date) VALUES
 (1,1,'washing machine',CURRENT_DATE+1), (2,2,'refrigerator',CURRENT_DATE+1), (3,3,'microwave',CURRENT_DATE+1),
 (4,4,'air conditioner',CURRENT_DATE+1), (5,5,'water purifier',CURRENT_DATE+1), (6,6,'washing machine',CURRENT_DATE+1),
 (7,7,'refrigerator',CURRENT_DATE+1), (8,8,'geyser',CURRENT_DATE+1), (9,9,'refrigerator',CURRENT_DATE+1),
 (10,10,'microwave',CURRENT_DATE+1);

-- 3 technicians x 4 slots = 12 places, 10 taken. 09-11, 11-13 and 14-16 start full.
INSERT INTO schedule (visit_date, slot_id, technician_id, visit_id) VALUES
 (CURRENT_DATE+1,'09-11',1,2),  (CURRENT_DATE+1,'09-11',2,3), (CURRENT_DATE+1,'09-11',3,5),
 (CURRENT_DATE+1,'11-13',1,1),  (CURRENT_DATE+1,'11-13',2,4), (CURRENT_DATE+1,'11-13',3,7),
 (CURRENT_DATE+1,'14-16',1,6),  (CURRENT_DATE+1,'14-16',2,8), (CURRENT_DATE+1,'14-16',3,9),
 (CURRENT_DATE+1,'16-18',1,10);

INSERT INTO waiting_list (id, customer_id, appliance, problem, preferred_slots, joined_at) VALUES
 (1,11,'refrigerator','Not cooling','{09-11}',            now() - interval '4 days'),
 (2,12,'geyser','No hot water','{11-13}',                 now() - interval '3 days'),
 (3,13,'washing machine','Drum not spinning','{16-18,14-16}', now() - interval '2 days'),
 (4,14,'air conditioner','Weak airflow','{09-11,16-18}',  now() - interval '1 day');
