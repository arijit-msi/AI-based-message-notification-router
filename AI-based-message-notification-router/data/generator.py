import os
import wave
import struct
import math
from PIL import Image, ImageDraw, ImageFont

def generate_media_assets(output_dir="data/media"):
    os.makedirs(output_dir, exist_ok=True)
    
    # Helper to generate images with text
    def create_text_image(filename, text_lines, bg_color=(240, 240, 245), text_color=(20, 20, 30), header_color=None):
        img = Image.new("RGB", (600, 400), color=bg_color)
        draw = ImageDraw.Draw(img)
        
        # Draw header box if specified
        if header_color:
            draw.rectangle([0, 0, 600, 70], fill=header_color)
        
        y = 20 if not header_color else 90
        for line in text_lines:
            draw.text((30, y), line, fill=text_color)
            y += 35
            
        filepath = os.path.join(output_dir, filename)
        img.save(filepath)
        print(f"Generated image asset: {filepath}")
        return filepath

    # 1. Electricity Bill Scam / Notice
    create_text_image(
        "poster_electricity.png",
        [
            "ELECTRICITY DISCONNECTION NOTICE",
            "Dear Customer, your power line will be disconnected tonight.",
            "Bill overdue: $142.50",
            "Click link immediately to verify payment:",
            "http://bit.ly/fake-power-pay-now"
        ],
        bg_color=(255, 235, 235),
        text_color=(180, 0, 0),
        header_color=(150, 0, 0)
    )

    # 2. Wedding Invitation Poster
    create_text_image(
        "wedding_card.png",
        [
            "YOU ARE CORDIALLY INVITED!",
            "Wedding Ceremony of Rahul & Ananya",
            "Date: Saturday, Nov 15th at 6:00 PM",
            "Venue: Grand Palace Ballroom, Downtown",
            "RSVP: Family & Friends Welcome!"
        ],
        bg_color=(253, 246, 236),
        text_color=(100, 60, 20),
        header_color=(212, 175, 55)
    )

    # 3. Bank Phishing Scam Poster
    create_text_image(
        "scam_bank_alert.png",
        [
            "URGENT: BANK ACCOUNT SUSPENDED",
            "Suspicious transaction of $2,400 detected.",
            "Update your KYC details within 1 hour or account will be frozen.",
            "Tap here now: http://verify-sec-bank-update.xyz"
        ],
        bg_color=(255, 220, 220),
        text_color=(150, 0, 0),
        header_color=(200, 20, 20)
    )

    # 4. Society Meeting Notice Poster
    create_text_image(
        "society_meeting.png",
        [
            "GREENWOOD HEIGHTS RESIDENTS ASSOCIATION",
            "Annual General Body Meeting (AGM)",
            "Agenda: Solar Panel Installation & Parking Slots",
            "Sunday at 10:00 AM - Community Hall",
            "All flat owners requested to attend."
        ],
        bg_color=(235, 245, 255),
        text_color=(20, 50, 100),
        header_color=(40, 100, 180)
    )

    # Helper to generate WAV audio note
    def create_wav_file(filename, duration_sec=3.0, freq=440.0, tone_type="emergency"):
        filepath = os.path.join(output_dir, filename)
        sample_rate = 16000
        n_samples = int(sample_rate * duration_sec)
        
        with wave.open(filepath, "w") as wav_file:
            wav_file.setnchannels(1)  # Mono
            wav_file.setsampwidth(2) # 16-bit
            wav_file.setframerate(sample_rate)
            
            for i in range(n_samples):
                t = float(i) / sample_rate
                # Modulate frequency to simulate voice pitch variation
                if tone_type == "emergency":
                    mod_freq = freq + 150 * math.sin(2 * math.pi * 5 * t)
                else:
                    mod_freq = freq + 30 * math.sin(2 * math.pi * 2 * t)
                
                value = int(16000 * math.sin(2 * math.pi * mod_freq * t))
                data = struct.pack("<h", value)
                wav_file.writeframesraw(data)
                
        print(f"Generated audio asset: {filepath}")
        return filepath

    # 5. Emergency voice note
    create_wav_file("voice_emergency.wav", duration_sec=4.0, freq=520.0, tone_type="emergency")
    # 6. Casual voice note
    create_wav_file("voice_lunch.wav", duration_sec=3.0, freq=380.0, tone_type="casual")

if __name__ == "__main__":
    generate_media_assets()
