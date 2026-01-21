import re

class SQLValidatorAgent:
    def validate(self, sql: str) -> bool:
        if not sql or not isinstance(sql, str):
            return False

        sql_strip = sql.strip()
        sql_upper = sql_strip.upper()

        # Allow only SELECT (allow WITH/SELECT prefixes)
        if not re.match(r'^(WITH\s+|SELECT\s+)', sql_upper):
            return False

        # Block dangerous keywords (whole-word match)
        forbidden = ["DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "TRUNCATE", "EXEC", "COPY"]
        for word in forbidden:
            if re.search(r"\b" + re.escape(word) + r"\b", sql_upper):
                return False

        # Semicolon is preferred but not strictly required — append later if needed
        return True
