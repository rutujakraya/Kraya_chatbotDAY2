import requests
import re


class SQLGeneratorAgent:
    """
    INDUSTRY-GRADE SQL Generation Agent.
    
    Uses LLaMA-3 8B with:
    1) Injected metadata chunks from db_metadata.txt (via Qdrant)
    2) Explicit examples of natural-language → SQL mappings
    3) Strict validation rules
    4) Fallback rule-based generation for edge cases
    """
    
    def __init__(self, model: str = "llama3:8b"):
        self.model = model
        self.url = "http://localhost:11434/api/generate"

    def _format_schema_context(self, context_chunks: list) -> str:
        """
        Format retrieved metadata chunks into a clean, readable schema section.
        
        Args:
            context_chunks: List of dicts from RetrievalAgent with 'text', 'table', 'type'
            
        Returns:
            Formatted schema string for LLM prompt
        """
        if not context_chunks:
            return "No schema information available."
        
        schema_lines = []
        for chunk in context_chunks:
            text = chunk.get("text", "").strip()
            table = chunk.get("table", "")
            chunk_type = chunk.get("type", "")
            
            if text:
                # Format: [table type] text content
                prefix = f"[{table} - {chunk_type}]" if table else f"[{chunk_type}]"
                schema_lines.append(f"{prefix}\n{text}")
        
        return "\n\n".join(schema_lines)

    def generate_sql(self, user_question: str, schema_context: list) -> str:
        """
        Generate PostgreSQL SQL from natural language question.
        
        Pipeline:
        1) Inject retrieved metadata (from db_metadata.txt via Qdrant)
        2) Provide explicit NL→SQL mapping examples
        3) Call LLaMA-3 8B with detailed instructions
        4) Validate output
        5) Fall back to rule-based generation if LLM fails
        """
        
        # Format metadata chunks for inclusion in prompt
        schema_text = self._format_schema_context(schema_context)
        
        # CRITICAL PROMPT: Emphasize metadata-driven generation
        prompt = f"""You are an EXPERT PostgreSQL SQL generator for a business application database.

YOUR TASK:
Convert the user's natural language question into a single PostgreSQL SELECT query.
Use ONLY the tables and columns described in the SCHEMA section below.
The schema is derived from db_metadata.txt and describes what data exists in the database.

STRICT RULES:
1. Generate ONLY SELECT queries (terminated with semicolon).
2. Use ONLY tables and columns found in the SCHEMA section below.
3. NEVER reference information_schema, pg_catalog, or any system tables.
4. Use JOINs when questions involve multiple entities (e.g., user details + orders).
5. Use GROUP BY + aggregate functions (COUNT, SUM, AVG, MIN, MAX) for summaries.
6. Use ORDER BY + LIMIT for top-N or rank queries.
7. Add WHERE filters for date ranges, statuses, or specific conditions.
8. Return ONLY the SQL statement; do NOT explain or add comments.

NATURAL LANGUAGE → SQL EXAMPLES:
- "How many users?" → SELECT COUNT(*) FROM users;
- "Show 5 recent users" → SELECT id, name, email, created_at FROM users ORDER BY created_at DESC LIMIT 5;
- "Total sales" → SELECT SUM(total_amount) FROM orders;
- "Which user has the most orders?" → SELECT u.id, u.name, COUNT(o.id) AS order_count FROM users u JOIN orders o ON o.user_id = u.id GROUP BY u.id, u.name ORDER BY order_count DESC LIMIT 1;
- "Products in Electronics under 100" → SELECT * FROM products WHERE category = 'Electronics' AND price < 100;

SCHEMA (from db_metadata.txt):
{schema_text}

USER QUESTION:
{user_question}

SQL OUTPUT (only the query, no explanation):
"""

        try:
            response = requests.post(
                self.url,
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "temperature": 0.1,  # Lower temperature for more deterministic SQL
                },
                timeout=60
            )
            sql = response.json().get("response", "").strip()
        except Exception as e:
            print(f"SQLGeneratorAgent LLM error: {e}")
            sql = ""

        # === VALIDATION: Reject unsafe SQL ===
        if sql:
            sql_lower = sql.lower()
            # Reject if system tables referenced
            forbidden = ["information_schema", "pg_catalog", "pg_tables", "columns", "constraints"]
            for forbidden_table in forbidden:
                if forbidden_table in sql_lower:
                    print(f"SQLGeneratorAgent rejected SQL (forbidden table: {forbidden_table})")
                    return ""
            
            # Reject if non-SELECT operations
            if not sql_lower.strip().startswith("select"):
                print(f"SQLGeneratorAgent rejected SQL (not a SELECT query)")
                return ""
            
            # Reject if no terminating semicolon
            if not sql.rstrip().endswith(";"):
                sql = sql.rstrip() + ";"
            
            return sql

        # === FALLBACK: Rule-based generation ===
        # If LLM fails, try simple rule-based patterns
        print("SQLGeneratorAgent: LLM returned empty; attempting rule-based fallback")
        return self._fallback_generate_sql(user_question, schema_context)

    def _fallback_generate_sql(self, user_question: str, schema_context: list) -> str:
        """
        Rule-based fallback SQL generation for common patterns.
        
        This ensures we can still answer simple questions even if LLM fails.
        """
        # Extract table names from schema context
        tables = set()
        schema_low = ""
        for chunk in schema_context:
            if isinstance(chunk, dict):
                if chunk.get("table"):
                    tables.add(chunk.get("table").lower())
                if chunk.get("text"):
                    schema_low += chunk.get("text", "").lower() + "\n"
            else:
                schema_low += str(chunk).lower() + "\n"
        
        q = user_question.lower()
        
        def has_table(name):
            return name in tables or name in schema_low

        # PATTERN 1: "show N <table>" e.g., "show 5 users"
        m = re.search(r"show\s+(\d+)\s+(\w+)", q)
        if m:
            n = int(m.group(1))
            t = m.group(2).lower()
            if has_table(t):
                # Common columns to return
                cols = ["id", "name", "email", "created_at"]
                valid_cols = [c for c in cols if c in schema_low]
                cols_str = ", ".join(valid_cols) if valid_cols else "*"
                return f"SELECT {cols_str} FROM {t} LIMIT {n};"

        # PATTERN 2: "how many <table>" → COUNT
        if ("how many" in q or "count" in q) and re.search(r"\b(user|order|product)\w*\b", q):
            match = re.search(r"\b(user|order|product|customer)\w*\b", q)
            if match:
                table = match.group(1).lower()
                if "order" in table:
                    table = "orders"
                elif "user" in table:
                    table = "users"
                elif "product" in table:
                    table = "products"
                elif "customer" in table:
                    table = "users"
                
                if has_table(table):
                    return f"SELECT COUNT(*) AS count FROM {table};"

        # PATTERN 3: "top users by orders" / "most orders"
        if ("most orders" in q or "top" in q and "order" in q) and has_table("users") and has_table("orders"):
            return (
                "SELECT u.id, u.name, COUNT(o.id) AS orders_count\n"
                "FROM users u\n"
                "JOIN orders o ON o.user_id = u.id\n"
                "GROUP BY u.id, u.name\n"
                "ORDER BY orders_count DESC\nLIMIT 10;"
            )

        # PATTERN 4: "list <table>" → SELECT with LIMIT
        if "list" in q or "show all" in q:
            for t in ["users", "orders", "products"]:
                if has_table(t) and t in q:
                    cols = ["id", "name", "email"]
                    valid_cols = [c for c in cols if c in schema_low]
                    cols_str = ", ".join(valid_cols) if valid_cols else "*"
                    return f"SELECT {cols_str} FROM {t} LIMIT 50;"

        # No fallback pattern matched
        return ""

