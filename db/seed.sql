-- Starting data the app needs. Run after schema.sql.
INSERT INTO role (id, role, description) VALUES
  (1, 'user', 'Standard user')
ON CONFLICT (id) DO NOTHING;

INSERT INTO error_codes (id, message) VALUES
  (1, 'Job Error'),
  (2, 'Invalid Parameter Value Error'),
  (3, 'Invalid Parameter Type Error'),
  (4, 'Null Parameter Error')
ON CONFLICT (id) DO NOTHING;