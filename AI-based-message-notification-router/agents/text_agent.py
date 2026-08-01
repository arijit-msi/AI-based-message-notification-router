import os
import json
import re

class TextAgent:
    def __init__(self, model_name="gpt-5.5-mini", api_key=None):
        self.model_name = model_name
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.client = None
        if self.api_key:
            try:
                from openai import OpenAI
                self.client = OpenAI(api_key=self.api_key)
            except Exception as e:
                self.client = None

    def analyze_text(self, text: str) -> dict:
        """
        Analyzes a WhatsApp text message and returns structured intent, urgency, emotion, risk, and summary.
        """
        if not text:
            return {
                "intent": "unknown",
                "urgency": "low",
                "emotion": "neutral",
                "risk": "none",
                "summary": "No text provided"
            }

        if self.client:
            try:
                prompt = f"""
Analyze this WhatsApp message.

Message:
{text}

Return JSON with exact keys:
{{
  "intent": "emergency | outage | meeting | invitation | financial_reminder | spam | casual",
  "urgency": "critical | high | medium | low",
  "emotion": "panicked | neutral | enthusiastic | urgent | routine",
  "risk": "high | medium | low | none",
  "summary": "Brief 1-sentence summary"
}}
"""
                response = self.client.chat.completions.create(
                    model=self.model_name,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.1
                )
                raw_content = response.choices[0].message.content.strip()
                # Parse JSON block
                json_match = re.search(r"\{.*\}", raw_content, re.DOTALL)
                if json_match:
                    return json.loads(json_match.group(0))
            except Exception as ex:
                print(f"[TextAgent API Warning] Falling back to local analyzer: {ex}")

        # Local High-Precision NLP Rule Engine Fallback
        text_lower = text.lower()
        
        # 1. Emergency Detection
        if any(w in text_lower for w in ["fell down", "hospital", "emergency", "help", "accident", "blood", "ambulance", "heart attack"]):
            return {
                "intent": "emergency",
                "urgency": "critical",
                "emotion": "panicked",
                "risk": "none",
                "summary": text[:80]
            }
        
        # 2. Critical Work Outage
        if any(w in text_lower for w in ["critical", "outage", "spiked", "db pool", "database pool", "latency", "production error", "hotfix asap", "down"]):
            return {
                "intent": "outage",
                "urgency": "critical",
                "emotion": "urgent",
                "risk": "none",
                "summary": text[:80]
            }
            
        # 3. Scam / Phishing
        if any(w in text_lower for w in ["unpaid", "disconnection", "locked", "bank account", "verify kyc", "suspended", "crypto signal", "500% roi"]):
            return {
                "intent": "spam",
                "urgency": "high" if "immediately" in text_lower or "locked" in text_lower else "medium",
                "emotion": "routine",
                "risk": "high",
                "summary": text[:80]
            }

        # 4. Society / Meeting / AGM
        if any(w in text_lower for w in ["meeting", "agm", "society", "assembly", "community hall", "residents association"]):
            return {
                "intent": "meeting",
                "urgency": "medium",
                "emotion": "routine",
                "risk": "none",
                "summary": text[:80]
            }

        # 5. Invitations
        if any(w in text_lower for w in ["invitation", "wedding", "ceremony", "rsvp", "party", "celebration"]):
            return {
                "intent": "invitation",
                "urgency": "low",
                "emotion": "enthusiastic",
                "risk": "none",
                "summary": text[:80]
            }

        # 6. Reimbursement / Invoices
        if any(w in text_lower for w in ["reimbursement", "invoices", "expenses", "expense report", "submit bill"]):
            return {
                "intent": "financial_reminder",
                "urgency": "medium",
                "emotion": "routine",
                "risk": "low",
                "summary": text[:80]
            }

        # Default casual
        return {
            "intent": "casual",
            "urgency": "low",
            "emotion": "neutral",
            "risk": "none",
            "summary": text[:80]
        }
