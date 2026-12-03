INSERT INTO resources (resource_id, department, classification, title, summary) VALUES
('FIN-001', 'Finance', 'internal', 'Quarterly budget draft', 'Invented budget allocation for a sample organization'),
('FIN-002', 'Finance', 'confidential', 'Vendor payment schedule', 'Synthetic payment timing with no real vendor details'),
('ENG-001', 'Engineering', 'internal', 'Service maintenance guide', 'Fictional instructions for a demonstration service'),
('ENG-002', 'Engineering', 'confidential', 'Architecture review', 'Made-up architecture notes for authorization tests'),
('HR-001', 'Human Resources', 'internal', 'Onboarding checklist', 'Generic steps for new demonstration employees'),
('HR-002', 'Human Resources', 'confidential', 'Compensation policy draft', 'Fictional policy without employee data'),
('LEG-001', 'Legal', 'internal', 'Contract review workflow', 'Invented contract routing procedure'),
('LEG-002', 'Legal', 'confidential', 'Retention policy draft', 'Synthetic retention rules for test cases')
ON CONFLICT (resource_id) DO NOTHING;
