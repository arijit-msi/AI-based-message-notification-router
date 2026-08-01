import json
import re

class DecisionAgent:
    """
    Final Decision Agent with Agent Debate Architecture.
    Combines Safety Agent, Value Agent, and Urgency Agent perspectives,
    then acts as the Judge Agent to determine notify, digest, or mute.
    """
    def __init__(self, risk_agent, personalization_engine):
        self.risk_agent = risk_agent
        self.personalization_engine = personalization_engine

    def route_message(self, message_data: dict, text_analysis: dict, 
                      vision_analysis: dict, audio_analysis: dict) -> dict:
        msg_id = message_data.get("message_id")
        user_id = int(message_data.get("receiver_id", 101))
        sender_id = int(message_data.get("sender_id", 0))
        group_id = str(message_data.get("group_id", "")).strip()
        sender_name = message_data.get("sender_name", "Unknown")

        # 1. Run Safety Agent Check
        sender_info = {
            "sender_id": sender_id,
            "relationship": self.personalization_engine.get_sender_relationship(user_id, sender_id)[0]
        }
        safety_eval = self.risk_agent.evaluate_risk(
            sender_info=sender_info,
            text=message_data.get("text", ""),
            vision_analysis=vision_analysis
        )

        # 2. Run Personalization & Value Engine
        personalization = self.personalization_engine.compute_importance(
            user_id=user_id,
            sender_id=sender_id,
            group_id=group_id,
            text_analysis=text_analysis,
            vision_analysis=vision_analysis,
            audio_analysis=audio_analysis
        )

        importance_score = personalization["importance_score"]

        # 3. Agent Debate Perspectives
        safety_opinion = {
            "is_scam": safety_eval["is_scam"],
            "argument": safety_eval["reason"]
        }
        
        urgency_opinion = {
            "level": text_analysis.get("urgency"),
            "audio_urgency": audio_analysis.get("acoustic_urgency"),
            "argument": f"Urgency level evaluated as {text_analysis.get('urgency', 'low')} with acoustic stress score {audio_analysis.get('voice_stress_score', 0.0)}."
        }
        
        value_opinion = {
            "importance": importance_score,
            "relationship": personalization["relationship"],
            "argument": f"Sender '{sender_name}' holds '{personalization['relationship']}' relationship with interest affinity {personalization['interest_score']}."
        }

        # 4. Judge Agent Synthesis
        
        # Rule 1: Zero-Trust Safety Override -> MUTE
        if safety_eval["is_scam"]:
            return {
                "message_id": msg_id,
                "decision": "mute",
                "confidence": round(safety_eval["risk_score"], 2),
                "reason": f"Muted: {safety_eval['reason']}",
                "debate": {
                    "safety_agent": safety_opinion,
                    "urgency_agent": urgency_opinion,
                    "value_agent": value_opinion,
                    "judge_agent": "Overrode other agents due to high-confidence security/phishing threat."
                }
            }

        # Rule 2: Explicitly Muted Group -> MUTE (unless critical family emergency)
        if personalization["is_muted_group"] and text_analysis.get("intent") != "emergency":
            return {
                "message_id": msg_id,
                "decision": "mute",
                "confidence": 0.95,
                "reason": f"Muted: Group '{group_id}' is explicitly in user mute preferences.",
                "debate": {
                    "safety_agent": safety_opinion,
                    "urgency_agent": urgency_opinion,
                    "value_agent": value_opinion,
                    "judge_agent": "Respecting explicit user group mute preference."
                }
            }

        # Rule 3: High Urgency Emergency / Outage / Close Direct Contact -> NOTIFY
        is_close_direct = personalization.get("is_direct_chat") and personalization["relationship"] in ["family", "close_friend"]
        if text_analysis.get("intent") in ["emergency", "outage"] or importance_score >= 0.70 or is_close_direct:
            reason_details = []
            if text_analysis.get("intent") == "emergency":
                reason_details.append("Emergency detected")
            elif text_analysis.get("intent") == "outage":
                reason_details.append("Critical production outage alert")
            elif is_close_direct:
                reason_details.append(f"Direct message from {personalization['relationship']} ({sender_name})")
            else:
                reason_details.append("High importance score message")
                
            return {
                "message_id": msg_id,
                "decision": "notify",
                "confidence": min(0.98, round(0.75 + (importance_score * 0.23), 2)),
                "reason": f"Notify: {', '.join(reason_details)}",
                "debate": {
                    "safety_agent": safety_opinion,
                    "urgency_agent": urgency_opinion,
                    "value_agent": value_opinion,
                    "judge_agent": "Consensus reached: High priority and immediate actionability."
                }
            }


        # Rule 4: Moderate Importance / Useful Notice -> DIGEST
        if 0.45 <= importance_score < 0.72 or text_analysis.get("intent") in ["meeting", "invitation", "financial_reminder"]:
            return {
                "message_id": msg_id,
                "decision": "digest",
                "confidence": round(0.82 + (importance_score * 0.10), 2),
                "reason": f"Digest: Useful notice from {sender_name} ({text_analysis.get('intent', 'notice')}) but not urgent",
                "debate": {
                    "safety_agent": safety_opinion,
                    "urgency_agent": urgency_opinion,
                    "value_agent": value_opinion,
                    "judge_agent": "Consensus reached: Worth reading, batched for scheduled summary digest."
                }
            }

        # Rule 5: Low importance / Promotional -> MUTE
        return {
            "message_id": msg_id,
            "decision": "mute",
            "confidence": 0.90,
            "reason": f"Muted: Low importance score ({importance_score}) from {sender_name}",
            "debate": {
                "safety_agent": safety_opinion,
                "urgency_agent": urgency_opinion,
                "value_agent": value_opinion,
                "judge_agent": "Consensus reached: Unimportant or low-relevance content."
            }
        }
