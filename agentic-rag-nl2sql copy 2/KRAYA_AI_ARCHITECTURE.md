# Kraya AI - System Architecture & Flow Diagrams

## 🎯 Request Processing Pipeline

```
┌─────────────────────────────────────────────────────────────────┐
│                      USER QUERY RECEIVED                         │
│                      (from web interface)                        │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
         ┌───────────────────────────────────┐
         │   STEP 0: GREETING DETECTION      │
         │   (PlannerAgent method)           │
         │                                   │
         │  detect_greeting_or_goodbye()     │
         │                                   │
         │  Returns: greeting|goodbye|thanks │
         │           OR None                 │
         └────────┬──────────────────────────┘
                  │
      ┌───────────┼───────────┐
      │           │           │
   greeting?   goodbye?    thanks?
      │           │           │
      ▼           ▼           ▼
  ┌──────────┐ ┌──────────┐ ┌──────────┐
  │"Welcome  │ │"Thank    │ │"You're   │
  │to Kraya  │ │you for   │ │welcome.  │
  │AI..."    │ │using..." │ │Kraya AI  │
  │          │ │          │ │is happy" │
  └──────────┘ └──────────┘ └──────────┘
      │           │           │
      └───────────┴───────────┴──────┐
                                     │
                    RETURN TO USER (No agentic logic)
                                     │
                                     ▼
                         (User receives response)
                                     
                    ═══════════════════════════════════════════════════════════════
                    
                    IF NONE DETECTED: Continue to Step 1...
                                     │
                                     ▼
         ┌───────────────────────────────────┐
         │  STEP 1: SECURITY CHECK           │
         │  (AgentOrchestrator method)       │
         │                                   │
         │  _check_sensitive_request()       │
         │                                   │
         │  Blocks: passwords, credentials,  │
         │  schema details, system config    │
         └────────┬──────────────────────────┘
                  │
          ┌───────┴────────┐
          │                │
       BLOCKED         SAFE
          │                │
          ▼                ▼
    ┌──────────────┐   ┌─────────────────────────┐
    │"I can't      │   │ STEP 2: INTENT CLASS    │
    │share         │   │ (PlannerAgent method)   │
    │sensitive..." │   │                         │
    └──────────────┘   │ classify_intent()       │
          │            │                         │
          │            │ Returns: 'direct' OR    │
          │            │          'rag_sql'      │
          │            └────┬────────────────────┘
          │                 │
          │        ┌────────┴──────────┐
          │        │                   │
          │      direct             rag_sql
          │    (general Q)          (database)
          │        │                   │
          │        ▼                   ▼
          │    ┌──────────┐      ┌──────────────┐
          │    │ LLaMA-3  │      │ STEP 3: RAG  │
          │    │ 8B Call  │      │ + SQL        │
          │    │          │      │ Pipeline     │
          │    │ (1-2     │      │              │
          │    │  lines)  │      │ • Retrieve   │
          │    │ Formal   │      │ • Generate   │
          │    │ tone     │      │ • Validate   │
          │    │          │      │ • Execute    │
          │    │ prompt:  │      │ • Format     │
          │    │ "Kraya   │      │              │
          │    │  AI..."  │      │ (Up to 2     │
          │    │          │      │  retries)    │
          │    └────┬─────┘      └────┬─────────┘
          │         │                 │
          │    ┌────┴─────┐      ┌────┴──────────┐
          │    │           │      │ All attempts  │
          │    ▼           ▼      │ failed?       │
          │   SUCCESS    ERROR    │               │
          │    │           │      │ YES   NO      │
          │    │           │      │  │     │      │
          │    │           │      │  │     ▼      │
          │    │           │      │  │  SUCCESS   │
          │    │           │      │  │     │      │
          │    │      ┌────┴──────┘  │     │      │
          │    │      │              │     │      │
          └────┴──────┼──────────────┴─────┴──────┐
                      ▼
         ┌────────────────────────────────────┐
         │  RETURN STRUCTURED RESPONSE        │
         │                                    │
         │  {                                 │
         │    "answer": <string>,    [SHOWN] │
         │    "sql": <string|None>,  [DEBUG] │
         │    "context": <list>,     [DEBUG] │
         │    "agent_flow": <list>,  [DEBUG] │
         │    "result": <dict|None>  [DEBUG] │
         │  }                                 │
         └────────┬─────────────────────────┘
                  │
                  ▼
      ┌──────────────────────────────┐
      │  API Response to Frontend     │
      │  (app.js, index.html)        │
      │                              │
      │  Only "answer" shown in UI   │
      │  Debug info logged to        │
      │  backend console only        │
      └──────────────────────────────┘
```

---

## 📊 Intent Classification Logic

```
                    User Query
                         │
                         ▼
         ┌─────────────────────────────┐
         │ Check for GENERAL keywords  │
         │ (what is, define, explain,  │
         │  joke, poem, weather, etc)  │
         └────────┬────────────────────┘
                  │
         YES ─────┼─────► INTENT = "direct"
                  │          ↓
                  │       LLaMA-3 8B
                  │       1-2 lines
                  │
         NO      │
                  ▼
         ┌─────────────────────────────┐
         │ Check for DATABASE keywords │
         │ (how many, count, sum, avg, │
         │  show, list, find, order,   │
         │  user, customer, product)   │
         └────────┬────────────────────┘
                  │
         YES ─────┼─────► INTENT = "rag_sql"
                  │          ↓
                  │       RAG + SQL
                  │       Pipeline
                  │
         NO      │
                  ▼
            DEFAULT = "direct"
            (user-friendly default)
```

---

## 🔐 Security Check Patterns (Blocked)

```
SENSITIVE KEYWORDS:
├─ Credentials: password, secret, api key, token
├─ Connection: hostname, port, username, db url
├─ Config: environment variable, setting, config
├─ Schema: table name, column name, schema, all tables
└─ System: server, database version, infrastructure

If any match → "I can't share sensitive details..."
```

---

## 💬 Response Examples

### Greeting Test
```
Input:   "Hello there"
Step 0:  ✓ Greeting detected
Output:  "Welcome to Kraya AI. How can I assist you today?"
SQL:     None (no agentic logic triggered)
```

### Goodbye Test
```
Input:   "See you later"
Step 0:  ✓ Goodbye detected
Output:  "Thank you for using Kraya AI. Have a great day."
SQL:     None (no agentic logic triggered)
```

### General Question Test
```
Input:   "What is procurement?"
Step 0:  ✗ Not greeting/goodbye/thanks
Step 1:  ✓ Safe to proceed
Step 2:  ✓ Intent = "direct" (general question)
Output:  [LLaMA-3 8B response, 1-2 lines, formal]
Example: "Procurement is the process of acquiring goods and services from external suppliers."
SQL:     None
```

### Database Question Test
```
Input:   "How many orders did we receive last month?"
Step 0:  ✗ Not greeting/goodbye/thanks
Step 1:  ✓ Safe to proceed
Step 2:  ✓ Intent = "rag_sql" (database question)
Step 3:  ▶ RAG + SQL pipeline
   - Retrieve metadata from Qdrant
   - Generate SQL with context
   - Validate SQL syntax
   - Execute on PostgreSQL
   - Format result as natural language
Output:  "Your organization received 247 orders last month."
SQL:     SELECT COUNT(*) FROM orders WHERE DATE_PART('month', created_at) = CURRENT_DATE::date - interval '1 month'
```

### Fallback Test (After retries fail)
```
Input:   [Ambiguous query that fails SQL generation]
Steps:   0-3 completed but all SQL attempts failed
Output:  "I can assist with product, order, and vendor-related information. Please try rephrasing your question."
SQL:     None (all attempts failed)
```

---

## 🎯 Key Design Principles

1. **Stateless Processing** - Each request is independent
2. **Early Exit** - Handle greetings/goodbyes ASAP without agentic logic
3. **Graceful Degradation** - Failures show professional clarifications, not errors
4. **Clean Abstraction** - Frontend only sees natural language; backend logs contain technical details
5. **Enterprise Tone** - All responses reflect professional "Kraya AI" identity

---

## 📌 Important Notes

- **Greeting detection RUNS FIRST** to avoid unnecessary database calls
- **All responses are human-readable** - no SQL, schema details, or technical jargon
- **Debug information** is logged to backend console only, never shown to users
- **Tone is consistently formal** across all response types
- **Error messages guide users** rather than confuse them

---

**Architecture Version:** 1.0  
**Status:** Production Ready ✅  
**Last Updated:** January 21, 2026
