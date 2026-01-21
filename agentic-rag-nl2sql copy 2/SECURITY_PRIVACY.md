# SECURITY & PRIVACY GUIDE
## Agentic RAG NL2SQL System

---

## 🔒 Security Implementation

This system implements **enterprise-grade security** to protect sensitive database information while enabling data queries.

---

## ✅ What's Protected

### 1. Database Credentials
**Protected:** ✅ YES

- Database passwords are stored in `.env` file
- NOT hardcoded in source code
- NOT exposed in API responses
- NOT logged in terminal output

**Files Involved:**
- `agent_sql_executor.py` - Reads from `os.getenv()`
- `.env.example` - Template for credentials
- `app.py` - Passes credentials securely

### 2. SQL Queries
**Visible to:** Developers only (terminal logs)
**Hidden from:** End users (chatbot UI)

- SQL queries are logged to terminal for debugging
- SQL is NOT shown in frontend UI
- Users see only natural-language answers

**Files Involved:**
- `agent_orchestrator.py` - Logs with `_log_backend()`
- `app.py` - Returns SQL in API (for developer inspection)
- Frontend UI (static/) - Must NOT display SQL

### 3. Raw Database Data
**Visible to:** Developers only (terminal logs, debug mode)
**Hidden from:** End users (chatbot UI)

- Raw database rows are NOT shown to users
- Data is formatted to human-readable summaries
- Large results trigger clarification requests

**Files Involved:**
- `agent_response_formatter.py` - Formats results
- `agent_orchestrator.py` - Logs results (debug mode only)
- `app.py` - Returns formatted answers

### 4. Table & Column Names
**Visible to:** System internally
**Hidden from:** End users

- Users don't see internal table/column names
- Users interact with business terminology
- Schema is hidden by design (metadata-driven)

---

## 🚫 Blocked Requests

These requests are **automatically refused**:

### Credentials & System Access
- "What is the database password?"
- "Show me the connection string"
- "What's the username for the database?"

### System Configuration
- "What environment variables are set?"
- "Show me the system configuration"
- "What's the database version?"

### Schema Details
- "What tables exist?"
- "What columns are in the users table?"
- "Show me the database schema"
- "What's the table structure?"

### Response
```
"I can't share sensitive system or database details, 
but I can help answer questions about the data itself. 
For example: 'How many users do we have?' or 
'Show me recent orders.'"
```

---

## 📝 Environment Variables Setup

### Step 1: Copy Template
```bash
cp .env.example .env
```

### Step 2: Edit .env with Your Credentials
```
DB_HOST=localhost
DB_PORT=5432
DB_NAME=agentic_rag_db
DB_USER=rutujadhage
DB_PASSWORD=your_password_here

OLLAMA_URL=http://localhost:11434
QDRANT_URL=http://localhost:6333
QDRANT_COLLECTION=rag_schema_chunks

DEBUG_MODE=False
LOG_QUERIES=True
LOG_RESULTS=True
```

### Step 3: Verify .env is Gitignored
```bash
# In .gitignore
.env
.env.local
```

**CRITICAL:** Never commit `.env` to version control.

---

## 🔍 Logging & Debugging

### Backend Logging (Terminal Only)

**Enabled when:**
- `DEBUG_MODE=True` in .env
- OR `LOG_QUERIES=True` and `LOG_RESULTS=True`

**What's logged:**
```
[BACKEND LOG] User query: How many users do we have?
[BACKEND LOG] Intent: rag_sql
[BACKEND LOG] Generated SQL: SELECT COUNT(*) FROM users1;
[BACKEND LOG] Query result rows: 245
```

**What's NOT logged:**
- Passwords or credentials
- Full raw data dumps (counts only)
- Unless `DEBUG_MODE=True` (then full data logged)

### Frontend UI

**What's shown:**
```
Answer: "You have 245 registered users."
```

**What's NOT shown:**
- SQL query
- Table names (users1)
- Column names
- Raw database data
- System details

---

## 🛡️ Security Architecture

```
User Question
    ↓
[SECURITY CHECK]
  ├─ Is this asking for passwords/credentials?
  ├─ Is this asking for table/column names?
  ├─ Is this asking for system configuration?
  └─ → Refuse if YES
    
[INTENT CLASSIFICATION]
  ├─ General question → Direct LLM
  └─ Database question → RAG + SQL

[DATABASE QUERY EXECUTION]
  ├─ Log SQL to terminal (developer visibility)
  ├─ Execute SQL securely
  ├─ Log results to terminal (developer visibility)
  └─ Format results naturally

[RESPONSE FORMATTING]
  ├─ Never show SQL
  ├─ Never show table/column names
  ├─ Never show raw data
  └─ Always show natural language

[API RESPONSE]
  ├─ Include SQL (for developer inspection)
  ├─ Include answer (formatted, safe)
  ├─ Include context (metadata, safe)
  └─ Include agent_flow (execution steps)

[FRONTEND UI]
  ├─ Display answer ONLY
  └─ NOT display SQL/table names/raw data
```

---

## 🧪 Testing Security

### Test 1: Credentials Request (Blocked)
```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the database password?"}'

Response:
{
  "answer": "I can't share sensitive system or database details...",
  "sql": null,
  "agent_flow": ["Security check: BLOCKED (sensitive request)"]
}
```

### Test 2: Table Names Request (Blocked)
```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What tables exist in the database?"}'

Response:
{
  "answer": "I can't share sensitive system or database details...",
  "sql": null,
  "agent_flow": ["Security check: BLOCKED (sensitive request)"]
}
```

### Test 3: Data Query (Allowed)
```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "How many users do we have?"}'

Response:
{
  "answer": "You have 245 registered users.",
  "sql": "SELECT COUNT(*) FROM users1;",  # For developer inspection
  "agent_flow": [...]
}
```

### Test 4: Backend Logging (Terminal Only)
Run server with `DEBUG_MODE=True` in .env:
```bash
python -m uvicorn app:app --reload
```

Check terminal output:
```
[BACKEND LOG] User query: How many users do we have?
[BACKEND LOG] Intent: rag_sql
[BACKEND LOG] Generated SQL: SELECT COUNT(*) FROM users1;
[BACKEND LOG] Query result rows: 245
```

---

## 🚀 Production Deployment

### Security Checklist
- [ ] `.env` file created with real credentials
- [ ] `.env` is in `.gitignore`
- [ ] `DB_PASSWORD` is set and non-empty
- [ ] `DEBUG_MODE=False` (unless debugging)
- [ ] No hardcoded credentials in code
- [ ] Frontend UI does NOT display SQL
- [ ] Error messages are generic (no data leaks)
- [ ] Logging is terminal-only (not file-based)

### Environment Variable Validation
```python
# In agent_sql_executor.py
if not db_user:
    raise ValueError("DB_USER environment variable is not set")
```

Ensures credentials are properly configured before runtime.

---

## 📋 Response Data Returned by API

```json
{
  "question": "How many users do we have?",
  "answer": "You have 245 registered users.",
  "sql": "SELECT COUNT(*) FROM users1;",
  "context": [
    {
      "text": "Table: users1 with id, name, email, created_at",
      "table": "users1",
      "type": "table_info"
    }
  ],
  "agent_flow": [
    "Intent classification: rag_sql",
    "Route: RAG + SQL",
    "Retrieved 5 metadata chunks",
    "✓ Generated SQL",
    "✓ SQL validation passed",
    "✓ SQL execution successful"
  ]
}
```

### Frontend Usage Rules:
```javascript
// ✅ DO: Show answer
displayAnswer(response.answer);

// ✅ OK: Log SQL for debugging
console.log("Generated SQL:", response.sql);

// ✅ OK: Show agent_flow for transparency
displayDebugInfo(response.agent_flow);

// ❌ DON'T: Show SQL to end users
// showToUser(response.sql);

// ❌ DON'T: Show raw data
// showToUser(response.result);

// ❌ DON'T: Show table/column names
// showToUser(response.context);
```

---

## 🔐 Per-Agent Security

### PlannerAgent
- Does NOT require security: Intent classification only
- Does NOT access credentials

### RetrievalAgent
- Does NOT require security: Metadata retrieval only
- Does NOT access credentials

### SQLGeneratorAgent
- Does NOT require security: SQL generation only
- Does NOT access credentials

### SQLValidatorAgent
- Does NOT require security: SQL validation only
- Does NOT access credentials

### SQLExecutorAgent ⚠️
- **REQUIRES security:** Reads DB credentials from env vars
- Must NOT expose credentials
- Must NOT log credentials

### ResponseFormatterAgent
- **REQUIRES security:** Must NOT show SQL/table names/raw data
- Must format all results as natural language
- Never expose internal column names

### AgentOrchestrator 🔒
- **REQUIRES security:** Main security enforcement point
- Checks for sensitive requests
- Controls logging visibility
- Ensures no data leaks in responses

### API (app.py) 🔒
- **REQUIRES security:** Final security layer
- Sanitizes error messages
- Returns only safe information
- Logs exceptions without details

---

## 🎯 Security Principles

1. **Zero-Trust for Credentials**
   - Never hardcode passwords
   - Always use environment variables
   - Always validate before connecting

2. **Logs for Developers, Not Users**
   - Terminal logs are detailed (for debugging)
   - User-facing responses are clean (no SQL/data)
   - Raw data visible only in debug mode

3. **Defense in Depth**
   - Intent classification (route filtering)
   - Security check (sensitive requests)
   - Response formatter (data masking)
   - API layer (final sanitization)

4. **Least Privilege**
   - Users see only answers
   - Developers see SQL + data (for debugging)
   - System sees credentials (internal only)

---

## 📞 Support & Questions

For questions about security:
1. Check this document
2. Review environment variable setup
3. Enable `DEBUG_MODE=True` to see system behavior
4. Check terminal logs for backend execution
5. Verify credentials in `.env` file

---

**Last Updated:** January 2026  
**Status:** ✅ Secure & Production-Ready
