class SchemaReader:
    QUERY = """
        SELECT keyspace_name, table_name, column_name,
               type, kind, position, clustering_order
        FROM system_schema.columns
        WHERE keyspace_name = %s AND table_name = %s
    """

    def __init__(self, session, timeout):
        if timeout <= 0:
            raise ValueError("Schema timeout must be positive")
        self.session = session
        self.timeout = timeout

    def read(self, keyspace, table):
        if not keyspace or not table:
            raise ValueError("Keyspace and table are required")
        return self.session.execute(self.QUERY, (keyspace, table), timeout=self.timeout)
