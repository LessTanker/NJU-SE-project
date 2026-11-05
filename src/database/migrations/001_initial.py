"""初始关系模型；表结构由 OrmMapping 提供，保留原有迁移版本。"""

from sqlalchemy import text


class InitialMigration:
    @staticmethod
    def upgrade(connection, metadata):
        metadata.create_all(connection)
        if connection.dialect.name == "postgresql":
            connection.execute(
                text("""
                CREATE FUNCTION reject_log_change() RETURNS trigger LANGUAGE plpgsql AS $$
                BEGIN RAISE EXCEPTION 'audit logs are append-only'; END $$
            """)
            )
            connection.execute(
                text("""
                CREATE TRIGGER logs_append_only BEFORE UPDATE OR DELETE ON logs
                FOR EACH ROW EXECUTE FUNCTION reject_log_change()
            """)
            )
        else:
            for action in ("UPDATE", "DELETE"):
                connection.execute(
                    text(f"""
                    CREATE TRIGGER logs_no_{action.lower()} BEFORE {action} ON logs
                    BEGIN SELECT RAISE(ABORT, 'audit logs are append-only'); END
                """)
                )
