-- Starting data the app needs. Run after schema.sql.
INSERT INTO role (id, role, description) VALUES
  (1, 'user', 'Standard user')
ON CONFLICT (id) DO NOTHING;

INSERT INTO error_codes (id, message) VALUES
  (1, 'Unexpected Error')
ON CONFLICT (id) DO NOTHING;