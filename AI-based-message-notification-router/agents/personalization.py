import os
import pandas as pd

class PersonalizationEngine:
    """
    Personalization & User Preference Memory Engine.
    Computes user affinity, relationship weight, historical behavior score,
    and multimodal message importance using the formula:
    
    Importance = 0.35 * Urgency + 0.25 * Relationship + 0.20 * Interest + 0.10 * Type + 0.10 * Behavior
    """
    def __init__(self, users_csv="data/users.csv", groups_csv="data/groups.csv"):
        self.users = {}
        self.groups = {}
        self.load_profiles(users_csv, groups_csv)

    def load_profiles(self, users_csv, groups_csv):
        if os.path.exists(users_csv):
            df_u = pd.read_csv(users_csv)
            for _, row in df_u.iterrows():
                u_id = int(row["user_id"])
                self.users[u_id] = {
                    "name": str(row["name"]),
                    "role": str(row["role"]),
                    "family": [int(x.strip()) for x in str(row.get("family_members", "")).split(",") if x.strip().isdigit()],
                    "close_friends": [int(x.strip()) for x in str(row.get("close_friends", "")).split(",") if x.strip().isdigit()],
                    "work_contacts": [int(x.strip()) for x in str(row.get("work_contacts", "")).split(",") if x.strip().isdigit()],
                    "muted_groups": [x.strip() for x in str(row.get("muted_groups", "")).split(",") if x.strip()],
                    "keywords": [x.strip().lower() for x in str(row.get("keyword_interests", "")).split(",") if x.strip()]
                }
        
        if os.path.exists(groups_csv):
            df_g = pd.read_csv(groups_csv)
            for _, row in df_g.iterrows():
                g_id = str(row["group_id"]).strip()
                self.groups[g_id] = {
                    "name": str(row["group_name"]),
                    "type": str(row["type"]),
                    "default_priority": str(row["default_priority"])
                }

    def get_sender_relationship(self, user_id: int, sender_id: int) -> tuple[str, float]:
        user_profile = self.users.get(user_id)
        if not user_profile:
            return "stranger", 0.10

        if sender_id in user_profile["family"]:
            return "family", 1.00
        elif sender_id in user_profile["close_friends"]:
            return "close_friend", 0.85
        elif sender_id in user_profile["work_contacts"]:
            return "work", 0.70
        else:
            return "stranger", 0.10

    def compute_importance(self, user_id: int, sender_id: int, group_id: str, 
                           text_analysis: dict, vision_analysis: dict, audio_analysis: dict) -> dict:
        user_profile = self.users.get(user_id, {
            "muted_groups": [], "keywords": [], "family": [], "close_friends": [], "work_contacts": []
        })

        # 1. Sender Relationship Weight (25%)
        rel_label, rel_score = self.get_sender_relationship(user_id, sender_id)

        # 2. Urgency Score (35%)
        urgency_level = text_analysis.get("urgency", "low")
        if audio_analysis.get("acoustic_urgency") == "critical":
            urgency_level = "critical"
        elif vision_analysis.get("visual_urgency") == "high" and urgency_level != "critical":
            urgency_level = "high"

        urgency_map = {"critical": 1.00, "high": 0.80, "medium": 0.50, "low": 0.20}
        urgency_score = urgency_map.get(urgency_level, 0.20)

        # 3. User Interest Match (20%)
        combined_text = f"{text_analysis.get('summary', '')} {vision_analysis.get('extracted_text', '')} {audio_analysis.get('transcript', '')}".lower()
        interest_hits = sum(1 for kw in user_profile["keywords"] if kw in combined_text)
        interest_score = min(1.0, 0.35 + (0.25 * interest_hits)) if interest_hits > 0 else 0.20

        # 4. Message Type Priority (10%)
        intent = text_analysis.get("intent", "casual")
        type_map = {
            "emergency": 1.00, "outage": 0.95, "meeting": 0.65, 
            "financial_reminder": 0.60, "invitation": 0.50, "casual": 0.30, "spam": 0.00
        }
        type_score = type_map.get(intent, 0.30)

        # 5. Historical Behavior & Direct Chat Bonus (10%)
        is_direct_chat = group_id is None or pd.isna(group_id) or str(group_id).strip() == "" or str(group_id).strip() == "nan"
        is_muted_group = str(group_id).strip() in user_profile["muted_groups"] if not is_direct_chat else False

        if is_muted_group:
            behavior_score = 0.00
        elif is_direct_chat and rel_label in ["family", "close_friend"]:
            behavior_score = 1.00
        elif rel_label in ["family", "close_friend"]:
            behavior_score = 0.90
        elif rel_label == "work":
            behavior_score = 0.75
        else:
            behavior_score = 0.40

        # Final Formula Computation
        importance = (
            0.35 * urgency_score +
            0.25 * rel_score +
            0.20 * interest_score +
            0.10 * type_score +
            0.10 * behavior_score
        )

        if is_direct_chat and rel_label in ["family", "close_friend"]:
            importance = min(1.0, importance + 0.12)

        return {
            "importance_score": round(importance, 3),
            "is_direct_chat": is_direct_chat,
            "is_muted_group": is_muted_group,
            "relationship": rel_label,
            "relationship_score": rel_score,
            "urgency_score": urgency_score,
            "interest_score": interest_score,
            "type_score": type_score,
            "behavior_score": behavior_score
        }

