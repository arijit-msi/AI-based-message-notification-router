import os
import sys
import json
import argparse
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional

from agents.text_agent import TextAgent
from agents.vision_agent import VisionAgent
from agents.audio_agent import AudioAgent
from agents.risk_agent import RiskAgent
from agents.personalization import PersonalizationEngine
from agents.decision_agent import DecisionAgent
from evaluation.evaluate import run_evaluation

# Initialize FastAPI App
api_app = FastAPI(title="WhatsApp AI Notification Router API", version="1.0.0")

api_app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Core Global Engine Instances
text_agent = TextAgent()
vision_agent = VisionAgent()
audio_agent = AudioAgent()
risk_agent = RiskAgent()
personalization_engine = PersonalizationEngine()
decision_agent = DecisionAgent(risk_agent, personalization_engine)

class RouteMessageRequest(BaseModel):
    message_id: Optional[int] = 999
    sender_id: int
    sender_name: str
    receiver_id: int
    group_id: Optional[str] = ""
    text: str
    media_path: Optional[str] = ""

@api_app.get("/api/health")
def health_check():
    return {"status": "online", "system": "WhatsApp Personalized AI Notification Router"}

@api_app.get("/api/users")
def get_users():
    return personalization_engine.users

@api_app.get("/api/messages")
def get_messages():
    if os.path.exists("data/messages.csv"):
        df = pd.read_csv("data/messages.csv")
        return df.fillna("").to_dict(orient="records")
    return []

@api_app.get("/api/evaluation")
def get_evaluation_metrics():
    if not os.path.exists("output.csv"):
        run_evaluation()
    
    out_df = pd.read_csv("output.csv")
    true_df = pd.read_csv("data/messages.csv")
    
    merged = pd.merge(out_df, true_df, on="message_id")
    correct = sum(merged["decision"].str.lower() == merged["true_decision"].str.lower())
    total = len(merged)
    acc = round((correct / total) * 100, 2) if total > 0 else 0.0
    
    return {
        "accuracy": acc,
        "total_messages": total,
        "correct_predictions": correct,
        "predictions": merged.to_dict(orient="records")
    }

@api_app.post("/api/route-message")
def route_single_message(req: RouteMessageRequest):
    t_res = text_agent.analyze_text(req.text)
    v_res = vision_agent.analyze_image(req.media_path)
    a_res = audio_agent.analyze_audio(req.media_path, req.text)

    msg_data = {
        "message_id": req.message_id,
        "sender_id": req.sender_id,
        "sender_name": req.sender_name,
        "receiver_id": req.receiver_id,
        "group_id": req.group_id,
        "text": req.text,
        "media_path": req.media_path
    }

    res = decision_agent.route_message(msg_data, t_res, v_res, a_res)
    return {
        "routing": res,
        "multimodal_analysis": {
            "text": t_res,
            "vision": v_res,
            "audio": a_res
        }
    }

# Serve visual Web UI static files
web_dir = os.path.join(os.path.dirname(__file__), "web")
if os.path.exists(web_dir):
    api_app.mount("/", StaticFiles(directory=web_dir, html=True), name="web")

def is_port_in_use(port: int, host: str = "127.0.0.1") -> bool:
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex((host, port)) == 0

def find_available_port(preferred_port: int) -> int:
    port = preferred_port
    while is_port_in_use(port) and port < preferred_port + 50:
        port += 1
    return port

def main():
    parser = argparse.ArgumentParser(description="WhatsApp Personalized AI Notification Router")
    parser.add_argument("--process-csv", action="store_true", help="Process data/messages.csv and generate output.csv")
    parser.add_argument("--evaluate", action="store_true", help="Run model evaluation harness")
    parser.add_argument("--serve", action="store_true", help="Launch FastAPI web server & dashboard")
    parser.add_argument("--port", type=int, default=8000, help="Port for web server (default: 8000)")
    args = parser.parse_args()

    if args.evaluate or args.process_csv:
        run_evaluation()
    elif args.serve:
        import uvicorn
        target_port = find_available_port(args.port)
        if target_port != args.port:
            print(f"[!] Port {args.port} is already in use by a background process.")
            print(f"[*] Automatically binding Notification Dashboard to port {target_port} -> http://localhost:{target_port}")
        else:
            print(f"[*] Starting Notification Intelligence Dashboard server on http://localhost:{target_port}...")
        
        uvicorn.run(api_app, host="0.0.0.0", port=target_port)
    else:
        run_evaluation()

if __name__ == "__main__":
    main()

