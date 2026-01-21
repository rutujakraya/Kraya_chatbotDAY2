class PlannerAgent:
    def _is_greeting_misspelling(self, text: str) -> bool:
        """
        Detect greeting misspellings using lenient pattern matching.
        Handles: helo, helloo, hlo, hii, hiiii, heyy, etc.
        """
        # Remove duplicate letters (helloo → helo, heyy → hey, hiiii → hi)
        deduplicated = ""
        prev_char = ""
        for char in text:
            if char != prev_char:
                deduplicated += char
            prev_char = char
        
        greeting_cores = ["hi", "hel", "hey", "greet", "welc"]
        return any(core in deduplicated for core in greeting_cores)

    def _is_goodbye_misspelling(self, text: str) -> bool:
        """
        Detect goodbye misspellings using lenient pattern matching.
        Handles: byee, byebye, goodbyee, seee you, etc.
        """
        # Remove duplicate letters
        deduplicated = ""
        prev_char = ""
        for char in text:
            if char != prev_char:
                deduplicated += char
            prev_char = char
        
        goodbye_cores = ["bye", "good", "farewel", "see ya"]
        return any(core in deduplicated for core in goodbye_cores)

    def _is_thanks_misspelling(self, text: str) -> bool:
        """
        Detect thank you misspellings using lenient pattern matching.
        Handles: thankss, thannk, apreciate, etc.
        """
        # Remove duplicate letters
        deduplicated = ""
        prev_char = ""
        for char in text:
            if char != prev_char:
                deduplicated += char
            prev_char = char
        
        thanks_cores = ["thank", "apprec", "thx"]
        return any(core in deduplicated for core in thanks_cores)

    def detect_greeting_or_goodbye(self, user_query: str) -> str | None:
        """
        Detect greetings, goodbyes, and thank yous BEFORE intent classification.
        Handles misspellings gracefully (helo, helloo, byee, etc).
        
        Returns:
        - 'greeting' → greeting message detected
        - 'goodbye' → goodbye message detected
        - 'thanks' → thank you message detected
        - None → continue with normal intent classification
        """
        q = user_query.lower().strip()
        
        # Greeting patterns (exact and misspellings)
        greetings = [
            "hello", "hi", "hey", "good morning", "good afternoon",
            "good evening", "greetings", "welcome"
        ]
        
        # Goodbye patterns (exact and misspellings)
        goodbyes = [
            "bye", "bye bye", "goodbye", "see you", "see you later",
            "farewell", "talk to you later", "ttyl", "see ya"
        ]
        
        # Thank you patterns (exact and misspellings)
        thanks = [
            "thank you", "thanks", "appreciate it", "appreciate",
            "much appreciated", "thx"
        ]
        
        # Check exact matches first
        for greeting in greetings:
            if greeting in q:
                return "greeting"
        
        for goodbye in goodbyes:
            if goodbye in q:
                return "goodbye"
        
        for thank in thanks:
            if thank in q:
                return "thanks"
        
        # Check for misspellings (lenient)
        if self._is_greeting_misspelling(q):
            return "greeting"
        
        if self._is_goodbye_misspelling(q):
            return "goodbye"
        
        if self._is_thanks_misspelling(q):
            return "thanks"
        
        return None

    def classify_intent(self, user_query: str) -> str:
        """
        INDUSTRY-GRADE Intent Classification
        
        Carefully separates DATABASE vs GENERAL questions.
        - 'rag_sql' → DATABASE question (data lookup, aggregation, business queries)
        - 'direct' → GENERAL question (knowledge, opinion, creative, non-data-related)
        
        IMPORTANT: Lean towards 'rag_sql' if uncertain.
        Only use 'direct' for clearly non-database questions.
        """
        q = user_query.lower()

        # === EXPLICIT NON-DATABASE (GENERAL) QUESTIONS ===
        # ONLY these bypass DB. Everything else tries RAG + SQL.
        general_keywords = [
            # Knowledge and explanation (non-data)
            "what is", "define", "explain", "how does", "meaning of",
            "who was", "who is", "biography", "history of",
            
            # Creative and opinion-based (impossible for DB)
            "tell me a joke", "joke", "poem", "write", "compose", "create",
            "opinion", "opinion on", "think about", "recommend a",
            
            # Real-world data (NOT in our business database)
            "weather", "forecast", "temperature", "climate",
            "news", "current events", "latest news",
            "translate", "translation",
            "movie", "book", "song", "actor", "director",
            
            # Predictions and speculative
            "will win", "who will", "predict", "prediction",
            "possible", "likely", "chance", "probability",
            
            # Instructions and how-tos (not data)
            "how to", "recipe", "instructions", "steps", "guide",
            "philosophy", "ethics", "moral",
        ]

        # Check for EXPLICIT general indicators (strict matching)
        for keyword in general_keywords:
            if keyword in q:
                return "direct"

        # === DEFAULT: TRY DATABASE ===
        # If not explicitly "general", assume it MIGHT be database-related.
        # Let RAG + SQL handle it. If no results, show "not found in database".
        # This way, questions like "List all employees" or "revenue by category"
        # always go through the pipeline instead of being rejected upfront.
        return "rag_sql"
