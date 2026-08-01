import os
import sys
import pandas as pd

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from agents.text_agent import TextAgent
from agents.vision_agent import VisionAgent
from agents.audio_agent import AudioAgent
from agents.risk_agent import RiskAgent
from agents.personalization import PersonalizationEngine
from agents.decision_agent import DecisionAgent
from sklearn.metrics import classification_report, accuracy_score, f1_score

def run_evaluation(messages_csv="data/messages.csv", output_csv="output.csv", transcript_log="logs/transcript.txt"):
    os.makedirs("logs", exist_ok=True)

    print("==================================================")
    print("  WhatsApp AI Notification Intelligence Evaluator")
    print("==================================================")

    # Initialize Agents
    text_agent = TextAgent()
    vision_agent = VisionAgent()
    audio_agent = AudioAgent()
    risk_agent = RiskAgent()
    personalization_engine = PersonalizationEngine()
    decision_agent = DecisionAgent(risk_agent, personalization_engine)

    # Load dataset
    df = pd.read_csv(messages_csv)
    predictions = []
    output_rows = []
    log_lines = []

    log_lines.append("=== MULTIMODAL NOTIFICATION ROUTER EVALUATION LOG ===")
    log_lines.append(f"Total test messages: {len(df)}\n")

    for _, row in df.iterrows():
        msg_id = row["message_id"]
        text = str(row.get("text", "")) if pd.notna(row.get("text")) else ""
        media_path = str(row.get("media_path", "")) if pd.notna(row.get("media_path")) else ""
        true_decision = str(row.get("true_decision", "")).strip().lower()

        # Step 1: Multimodal Preprocessing & Agent Understanding
        t_res = text_agent.analyze_text(text)
        v_res = vision_agent.analyze_image(media_path)
        a_res = audio_agent.analyze_audio(media_path, text)

        # Step 2: Multi-Agent Decision Engine
        msg_data = {
            "message_id": msg_id,
            "sender_id": row.get("sender_id"),
            "sender_name": row.get("sender_name"),
            "receiver_id": row.get("receiver_id"),
            "group_id": row.get("group_id"),
            "text": text,
            "media_path": media_path
        }

        res = decision_agent.route_message(msg_data, t_res, v_res, a_res)
        pred_decision = res["decision"]
        predictions.append(pred_decision)

        # Record for CSV output
        output_rows.append({
            "message_id": msg_id,
            "decision": pred_decision,
            "reason": res["reason"],
            "confidence": res["confidence"]
        })

        # Detailed Transcript Log
        log_entry = (
            f"[MSG ID {msg_id}] Sender: {row.get('sender_name')} | Group: {row.get('group_id')}\n"
            f"  Text: {text[:60]}...\n"
            f"  Media: {media_path}\n"
            f"  Multimodal: Intent={t_res['intent']}, Visual={v_res['image_type']}, Audio={a_res['speech_intent']}\n"
            f"  Verdict: PRED={pred_decision.upper()} | TRUE={true_decision.upper()} | Conf={res['confidence']}\n"
            f"  Reason: {res['reason']}\n"
            "--------------------------------------------------"
        )
        log_lines.append(log_entry)
        print(f"Msg {msg_id}: Pred = {pred_decision:<8} (True = {true_decision:<8}) | Conf: {res['confidence']} | {res['reason'][:60]}")

    # Export to output.csv
    out_df = pd.DataFrame(output_rows)
    out_df.to_csv(output_csv, index=False)
    print(f"\n[OK] Predictions successfully written to '{output_csv}'")

    # Metrics Calculation
    true_decisions = [str(d).strip().lower() for d in df["true_decision"]]
    accuracy = accuracy_score(true_decisions, predictions)
    macro_f1 = f1_score(true_decisions, predictions, average="macro")
    weighted_f1 = f1_score(true_decisions, predictions, average="weighted")
    report = classification_report(true_decisions, predictions, digits=4)

    print("\n" + "="*50)
    print(f" Accuracy:        {accuracy * 100:.2f}%")
    print(f" Macro F1 Score:  {macro_f1:.4f}")
    print(f" Weighted F1:     {weighted_f1:.4f}")
    print("="*50)
    print("\nClassification Report:\n")
    print(report)

    # Save complete transcript log
    log_lines.append("\n=== FINAL EVALUATION METRICS ===")
    log_lines.append(f"Accuracy: {accuracy * 100:.2f}%")
    log_lines.append(f"Macro F1 Score: {macro_f1:.4f}")
    log_lines.append(f"Weighted F1 Score: {weighted_f1:.4f}\n")
    log_lines.append(report)

    with open(transcript_log, "w", encoding="utf-8") as f:
        f.write("\n".join(log_lines))

    print(f"[OK] Complete evaluation transcript saved to '{transcript_log}'")

if __name__ == "__main__":
    run_evaluation()
