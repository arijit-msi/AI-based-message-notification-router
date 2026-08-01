import re

class RiskAgent:
    """
    Dedicated Zero-Trust Security Agent.
    Enforces strict guardrails against phishing, financial scams, and malware links.
    """
    def evaluate_risk(self, sender_info: dict, text: str, vision_analysis: dict) -> dict:
        text_lower = text.lower() if text else ""
        vision_text = vision_analysis.get("extracted_text", "").lower()
        combined_text = f"{text_lower} {vision_text}"
        
        is_unknown_sender = sender_info.get("relationship", "stranger") == "stranger" or sender_info.get("sender_id") in [997, 998, 999]
        
        # 1. Payment or Financial keywords
        payment_keywords = ["payment", "pay", "bank", "account", "unpaid", "bill", "kyc", "crypto", "roi", "investment"]
        has_payment = any(w in combined_text for w in payment_keywords)
        
        # 2. Urgency keywords
        urgency_keywords = ["immediately", "urgent", "tonight", "locked", "frozen", "suspended", "within 1 hour", "act now", "500%"]
        has_urgency = any(w in combined_text for w in urgency_keywords)
        
        # 3. External link detection
        has_external_link = bool(re.search(r"https?://[^\s]+|bit\.ly|\.xyz", combined_text))
        
        # Risk Rule: Unknown sender + Payment/KYC request + Urgency + Link -> SCAM MUTE
        if is_unknown_sender and has_payment and has_urgency and has_external_link:
            return {
                "is_scam": True,
                "risk_level": "critical",
                "risk_score": 0.98,
                "override_action": "mute",
                "reason": "Security Alert: Unknown sender requesting urgent payment/KYC verification with suspicious external link."
            }

        # Vision scam tag override
        if vision_analysis.get("image_type") in ["scam_bill", "phishing_card"] or vision_analysis.get("risk") == "high":
            return {
                "is_scam": True,
                "risk_level": "high",
                "risk_score": 0.95,
                "override_action": "mute",
                "reason": "Security Alert: Visual intelligence identified fake bill or phishing screenshot."
            }
            
        # Crypto spam / promotional scam
        if "crypto" in combined_text or "500% roi" in combined_text or "telegram group" in combined_text:
            return {
                "is_scam": True,
                "risk_level": "high",
                "risk_score": 0.92,
                "override_action": "mute",
                "reason": "Security Alert: Unsolicited high-yield financial spam."
            }

        return {
            "is_scam": False,
            "risk_level": "low",
            "risk_score": 0.05,
            "override_action": None,
            "reason": "No financial or malicious threat detected."
        }
