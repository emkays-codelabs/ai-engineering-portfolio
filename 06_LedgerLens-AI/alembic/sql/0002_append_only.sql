-- Append-only history: UPDATE and DELETE on decision and history rows are refused by the database.
-- (docs/LLD.md sections 6 and 10.2: review_decisions and exception_history are append-only.)
CREATE FUNCTION forbid_update_delete() RETURNS trigger AS $$
BEGIN
  RAISE EXCEPTION 'append-only table: rows cannot be updated or deleted'
    USING ERRCODE = 'integrity_constraint_violation';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER review_decisions_append_only
  BEFORE UPDATE OR DELETE ON review_decisions
  FOR EACH ROW EXECUTE FUNCTION forbid_update_delete();

CREATE TRIGGER exception_history_append_only
  BEFORE UPDATE OR DELETE ON exception_history
  FOR EACH ROW EXECUTE FUNCTION forbid_update_delete();
