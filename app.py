import os
import re
import sqlite3
from functools import wraps
from pathlib import Path
from datetime import datetime, timedelta
import json
from collections import defaultdict
from time import time
from dotenv import load_dotenv

import requests
import cv2
import mediapipe as mp
from flask import Flask, jsonify, redirect, render_template, request, session, url_for, send_from_directory, Response
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename
import google.generativeai as genai

from pose_classifier import PoseClassifier


BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "ayurwell.db"

# Configuration for file uploads
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Load environment variables from .env file
load_dotenv(BASE_DIR / ".env")

# Configure Gemini API
api_key = os.getenv("GEMINI_API_KEY")
if api_key:
  genai.configure(api_key=api_key)

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY", "dev-secret-change-in-production")
app.config["DATABASE_PATH"] = str(DATABASE_PATH)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# ================= Pose Detection Configuration =================
mp_pose = mp.solutions.pose
pose = mp_pose.Pose(static_image_mode=True, min_detection_confidence=0.3, model_complexity=2)
mp_drawing = mp.solutions.drawing_utils

# ================= Global Error Handlers =================
@app.errorhandler(Exception)
def handle_global_error(e):
    # Log the error for production debugging
    app.logger.error(f"Global Error: {str(e)}")
    if request.path.startswith('/api/'):
        # Return JSON for API routes
        code = 500
        if hasattr(e, 'code'): code = e.code
        return jsonify({"error": "An internal server error occurred.", "details": str(e)}), code
    # Fallback to default behavior for HTML routes
    return e

# Global tracking for pose session
pose_session = {
    'current_pose': 'Unknown',
    'current_confidence': 0,
    'feedback': '',
    'session_start': None,
    'poses_completed': [],
    'total_duration': 0
}

# ================= End Pose Detection Configuration ===============

MEAL_TYPES = ("breakfast", "lunch", "dinner")
FOOD_TYPES = ("breakfast", "lunch", "dinner", "snack")
DEFAULT_MEAL_TIMES = {
  "breakfast": 8 * 60,  # 8:00 AM
  "lunch": 13 * 60,     # 1:00 PM
  "dinner": 20 * 60,    # 8:00 PM
}
REMINDER_LEAD_MINUTES = 10
# Global cache for daily nutrition fact
daily_fact_cache = {
    "fact": "Did you know? Drinking warm water with lemon in the morning can kickstart your digestion for the day! 🍋",
    "last_updated": None
}


def get_db():
  conn = sqlite3.connect(app.config["DATABASE_PATH"])
  conn.row_factory = sqlite3.Row
  return conn


def init_db():
  conn = get_db()
  conn.execute(
    """
    CREATE TABLE IF NOT EXISTS users (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      name TEXT NOT NULL,
      email TEXT NOT NULL UNIQUE,
      password_hash TEXT NOT NULL,
      age INTEGER NOT NULL,
      gender TEXT NOT NULL,
      avatar_url TEXT,
      telegram_chat_id TEXT,
      created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """
  )
  conn.execute(
    """
    CREATE TABLE IF NOT EXISTS meal_logs (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id INTEGER NOT NULL,
      meal_type TEXT NOT NULL,
      logged_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY(user_id) REFERENCES users(id)
    )
    """
  )
  conn.execute(
    """
    CREATE TABLE IF NOT EXISTS food_logs (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id INTEGER NOT NULL,
      item TEXT NOT NULL,
      calories REAL NOT NULL,
      meal_type TEXT NOT NULL,
      logged_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY(user_id) REFERENCES users(id)
    )
    """
  )
  conn.execute(
    """
    CREATE TABLE IF NOT EXISTS assessment_results (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id INTEGER NOT NULL,
      profile_json TEXT NOT NULL,
      analysis_json TEXT NOT NULL,
      created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY(user_id) REFERENCES users(id)
    )
    """
  )
  conn.execute(
    """
    CREATE TABLE IF NOT EXISTS pose_practice (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id INTEGER NOT NULL,
      pose_name TEXT NOT NULL,
      duration_seconds REAL NOT NULL,
      confidence_score REAL NOT NULL,
      practice_date DATETIME DEFAULT CURRENT_TIMESTAMP,
      notes TEXT,
      FOREIGN KEY(user_id) REFERENCES users(id)
    )
    """
  )
  # Backfill telegram_chat_id if existing DB was created before this column
  cols = [row["name"] for row in conn.execute("PRAGMA table_info(users)")]
  if "avatar_url" not in cols:
    conn.execute("ALTER TABLE users ADD COLUMN avatar_url TEXT")
  if "telegram_chat_id" not in cols:
    conn.execute("ALTER TABLE users ADD COLUMN telegram_chat_id TEXT")
  conn.commit()
  conn.close()


def to_public_user(row):
  return {
    "id": row["id"],
    "name": row["name"],
    "email": row["email"],
    "age": row["age"],
    "gender": row["gender"],
    "avatar_url": row["avatar_url"] if "avatar_url" in row.keys() else None,
  }


def get_logged_in_user():
  user_id = session.get("user_id")
  if not user_id:
    return None

  conn = get_db()
  row = conn.execute(
    "SELECT id, name, email, age, gender, avatar_url FROM users WHERE id = ?",
    (user_id,),
  ).fetchone()
  conn.close()
  return dict(row) if row else None


def login_required(view_func):
  @wraps(view_func)
  def wrapped(*args, **kwargs):
    if not get_logged_in_user():
      return redirect(url_for("index"))
    return view_func(*args, **kwargs)

  return wrapped


def minutes_since_midnight(dt: datetime) -> float:
  return dt.hour * 60 + dt.minute + dt.second / 60


def parse_logged_at(value: str) -> datetime:
  try:
    return datetime.fromisoformat(value)
  except Exception:
    try:
      return datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
    except Exception:
      return datetime.now()


def minutes_to_label(total_minutes: float) -> str:
  total_minutes = int(round(total_minutes)) % (24 * 60)
  hours, minutes = divmod(total_minutes, 60)
  suffix = "PM" if hours >= 12 else "AM"
  display_hour = hours % 12 or 12
  return f"{display_hour}:{minutes:02d} {suffix}"


def parse_calories(value) -> float:
  try:
    calories = float(value)
    return calories if calories > 0 else 0
  except Exception:
    return 0


def json_dumps(obj) -> str:
  return json.dumps(obj, ensure_ascii=False)


def json_loads(text: str):
  try:
    return json.loads(text)
  except Exception:
    return {}


NUTRIENT_KEYS = ("protein", "fiber", "carbs", "fat", "sugar")
NUTRIENT_PROFILES = (
  {
    "keywords": ("egg", "omelette", "omelet", "boiled egg"),
    "calories": 95,
    "protein": 7,
    "fiber": 0,
    "carbs": 1,
    "fat": 7,
    "sugar": 0,
  },
  {
    "keywords": ("chicken", "fish", "tuna", "meat", "prawn", "turkey"),
    "calories": 180,
    "protein": 26,
    "fiber": 0,
    "carbs": 0,
    "fat": 8,
    "sugar": 0,
  },
  {
    "keywords": ("paneer", "tofu", "soy", "soya"),
    "calories": 170,
    "protein": 16,
    "fiber": 2,
    "carbs": 6,
    "fat": 10,
    "sugar": 2,
  },
  {
    "keywords": ("dal", "lentil", "rajma", "chana", "chickpea", "bean", "beans"),
    "calories": 160,
    "protein": 10,
    "fiber": 8,
    "carbs": 24,
    "fat": 2,
    "sugar": 3,
  },
  {
    "keywords": ("milk", "curd", "yogurt", "lassi", "buttermilk"),
    "calories": 120,
    "protein": 7,
    "fiber": 0,
    "carbs": 10,
    "fat": 5,
    "sugar": 8,
  },
  {
    "keywords": ("rice", "biryani", "poha", "upma", "idli", "dosa", "oats", "oatmeal"),
    "calories": 190,
    "protein": 5,
    "fiber": 3,
    "carbs": 36,
    "fat": 4,
    "sugar": 2,
  },
  {
    "keywords": ("roti", "chapati", "paratha", "bread", "toast", "naan", "wrap"),
    "calories": 170,
    "protein": 5,
    "fiber": 4,
    "carbs": 28,
    "fat": 5,
    "sugar": 2,
  },
  {
    "keywords": ("salad", "sabzi", "vegetable", "broccoli", "spinach", "palak", "bhindi"),
    "calories": 90,
    "protein": 3,
    "fiber": 5,
    "carbs": 11,
    "fat": 3,
    "sugar": 4,
  },
  {
    "keywords": ("apple", "banana", "fruit", "mango", "orange", "berry", "papaya"),
    "calories": 100,
    "protein": 1,
    "fiber": 4,
    "carbs": 25,
    "fat": 0,
    "sugar": 18,
  },
  {
    "keywords": ("almond", "peanut", "nuts", "cashew", "walnut", "seed", "seeds"),
    "calories": 170,
    "protein": 6,
    "fiber": 4,
    "carbs": 8,
    "fat": 14,
    "sugar": 2,
  },
  {
    "keywords": ("cake", "cookie", "biscuit", "chocolate", "ice cream", "dessert", "sweet"),
    "calories": 220,
    "protein": 3,
    "fiber": 1,
    "carbs": 28,
    "fat": 11,
    "sugar": 20,
  },
  {
    "keywords": ("juice", "cola", "soda", "soft drink", "shake"),
    "calories": 160,
    "protein": 2,
    "fiber": 1,
    "carbs": 30,
    "fat": 3,
    "sugar": 24,
  },
)


def empty_nutrient_totals():
  return {key: 0.0 for key in NUTRIENT_KEYS}


def round_nutrient_row(row: dict):
  return {key: round(value, 1) if isinstance(value, float) else value for key, value in row.items()}


def estimate_nutrients(description: str, calories: float | None = None):
  text = f" {(description or '').lower()} "
  totals = empty_nutrient_totals()
  assumed_calories = 0.0
  matched = 0

  for profile in NUTRIENT_PROFILES:
    hits = sum(1 for keyword in profile["keywords"] if keyword in text)
    if not hits:
      continue
    matched += 1
    weight = 1.0 + min(1.4, 0.3 * (hits - 1))
    assumed_calories += profile["calories"] * weight
    for key in NUTRIENT_KEYS:
      totals[key] += profile[key] * weight

  if matched == 0:
    assumed_calories = 260.0
    totals.update({
      "protein": 8.0,
      "fiber": 4.0,
      "carbs": 30.0,
      "fat": 9.0,
      "sugar": 6.0,
    })

  if any(word in text for word in ("large", "big", "extra", "double", "combo")):
    size_multiplier = 1.2
  elif any(word in text for word in ("small", "light", "half")):
    size_multiplier = 0.85
  else:
    size_multiplier = 1.0

  assumed_calories *= size_multiplier
  for key in NUTRIENT_KEYS:
    totals[key] *= size_multiplier

  final_calories = float(calories) if calories else assumed_calories
  if assumed_calories > 0:
    scale = max(0.6, min(2.2, final_calories / assumed_calories))
    for key in NUTRIENT_KEYS:
      totals[key] *= scale

  totals["sugar"] = min(totals["sugar"], totals["carbs"])
  nutrient_data = {"calories": round(final_calories, 1)}
  for key in NUTRIENT_KEYS:
    nutrient_data[key] = round(max(0.0, totals[key]), 1)
  return nutrient_data


def fetch_food_summary(conn: sqlite3.Connection, user_id: int, days: int = 7, end_date: str = None):
  if end_date:
      try:
          end_dt = datetime.fromisoformat(end_date)
      except:
          end_dt = datetime.now()
  else:
      end_dt = datetime.now()
      
  since = end_dt - timedelta(days=max(0, days - 1))
  # Set since to start of day and end_dt to end of day for cleaner range
  since = since.replace(hour=0, minute=0, second=0, microsecond=0)
  end_dt_limit = end_dt.replace(hour=23, minute=59, second=59, microsecond=999999)

  rows = conn.execute(
    """
    SELECT item, calories, meal_type, logged_at
    FROM food_logs
    WHERE user_id = ? AND logged_at >= ? AND logged_at <= ?
    ORDER BY logged_at ASC
    """,
    (user_id, since.isoformat(), end_dt_limit.isoformat()),
  ).fetchall()

  recent = conn.execute(
    """
    SELECT item, calories, meal_type, logged_at
    FROM food_logs
    WHERE user_id = ? AND logged_at <= ?
    ORDER BY logged_at DESC
    LIMIT 5
    """,
    (user_id, end_dt_limit.isoformat()),
  ).fetchall()

  date_keys = [
    (end_dt.date() - timedelta(days=offset)).isoformat()
    for offset in range(days - 1, -1, -1)
  ]
  by_day_map = {
    day: {"day": day, "calories": 0.0, **empty_nutrient_totals()}
    for day in date_keys
  }
  by_meal_map = {
    meal_type: {"meal_type": meal_type, "calories": 0.0, **empty_nutrient_totals()}
    for meal_type in FOOD_TYPES
  }
  totals = {"calories": 0.0, **empty_nutrient_totals(), "entries": 0}

  for row in rows:
    nutrients = estimate_nutrients(row["item"], row["calories"])
    logged_at = str(row["logged_at"])
    try:
      day = datetime.fromisoformat(logged_at).date().isoformat()
    except Exception:
      day = logged_at.split("T")[0].split(" ")[0]
    meal_type = row["meal_type"] if row["meal_type"] in FOOD_TYPES else "snack"

    if day not in by_day_map:
      by_day_map[day] = {"day": day, "calories": 0.0, **empty_nutrient_totals()}

    by_day_map[day]["calories"] += nutrients["calories"]
    by_meal_map[meal_type]["calories"] += nutrients["calories"]
    totals["calories"] += nutrients["calories"]
    totals["entries"] += 1

    for key in NUTRIENT_KEYS:
      by_day_map[day][key] += nutrients[key]
      by_meal_map[meal_type][key] += nutrients[key]
      totals[key] += nutrients[key]

  by_day = [round_nutrient_row(by_day_map[day]) for day in sorted(by_day_map.keys())]
  by_meal = [
    round_nutrient_row(by_meal_map[meal_type])
    for meal_type in FOOD_TYPES
    if by_meal_map[meal_type]["calories"] > 0
  ]
  recent_rows = []
  for row in recent:
    nutrient_row = estimate_nutrients(row["item"], row["calories"])
    recent_rows.append(
      {
        "item": row["item"],
        "calories": nutrient_row["calories"],
        "meal_type": row["meal_type"],
        "logged_at": row["logged_at"],
        **{key: nutrient_row[key] for key in NUTRIENT_KEYS},
      }
    )

  rounded_totals = {key: round(value, 1) if isinstance(value, float) else value for key, value in totals.items()}
  return by_meal, by_day, recent_rows, rounded_totals


def fetch_latest_assessment(conn: sqlite3.Connection, user_id: int):
  row = conn.execute(
    """
    SELECT profile_json, analysis_json, created_at
    FROM assessment_results
    WHERE user_id = ?
    ORDER BY created_at DESC
    LIMIT 1
    """,
    (user_id,),
  ).fetchone()
  if not row:
    return None
  return {
    "profile": json_loads(row["profile_json"]),
    "analysis": json_loads(row["analysis_json"]),
    "created_at": row["created_at"],
  }


def ai_estimate_calories(description: str) -> float | None:
  api_key = os.getenv("GEMINI_API_KEY")
  if not api_key:
    return None

  prompt = (
    "Estimate total calories for the described food/snack. "
    "Return only a single number in kcal, no units or words.\n"
    f"Food description: {description}"
  )
  try:
    model = genai.GenerativeModel("gemini-3-flash-preview")
    response = model.generate_content(prompt)
    text = getattr(response, "text", "") or str(response)
    match = re.search(r"([0-9]+(?:\.[0-9]+)?)", text)
    if not match:
      return None
    return float(match.group(1))
  except Exception as exc:
    msg = str(exc)
    if "API key not valid" in msg or "API_KEY_INVALID" in msg or "API key" in msg:
      # Invalid API key — surface as None so callers can fallback
      return None
    return None


def build_chat_context(user, latest_assessment, by_meal, by_day, message: str) -> str:
  """Create a conversational context string for the wellness chatbot."""
  lines = [
    "You are AyurWell's friendly wellness coach. Speak naturally and conversationally.",
    "Be warm, empathetic, and practical - like a supportive friend who's also knowledgeable.",
    "Use natural language, ask follow-up questions, and maintain a flowing conversation.",
    f"The user is {user['name']}, a {user['age']} year old {user['gender']}.",
  ]
  
  if latest_assessment:
    analysis = latest_assessment["analysis"]
    profile = latest_assessment["profile"]
    dominant = analysis.get('dominant', 'balanced')
    confidence = analysis.get('confidence', 0)
    
    lines.append(f"Based on their assessment, they likely have {dominant} tendencies (confidence: {confidence}%).")
    
    conditions = ", ".join(profile.get("conditions", [])) or "no specific conditions"
    symptoms = ", ".join(profile.get("symptoms", [])) or "no major symptoms"
    goal = profile.get("goal", "general wellness")
    
    lines.append(f"Their main goal is: {goal}.")
    lines.append(f"They mentioned: {conditions} and experience {symptoms}.")
    
    # Add personalized recommendations context
    recs = analysis.get("recommendations", {})
    if recs:
      lines.append("Some areas to focus on based on their profile:")
      for key, value in list(recs.items())[:3]:
        if value:
          lines.append(f"- {key}: {value}")

  if by_meal:
    meal_lines = "; ".join(
      f"{row.get('meal_type', '--')} ({int(row.get('calories') or 0)} kcal)" for row in by_meal
    )
    lines.append(f"Recent meal patterns: {meal_lines}")
    
  if by_day:
    recent_cals = [int(row.get("calories") or 0) for row in by_day[-3:]]
    if recent_cals:
      avg_cal = sum(recent_cals) // len(recent_cals)
      lines.append(f"Their average recent intake: {avg_cal} kcal per day.")

    lines.append(f"Current conversation: {message}")
    
    # Add search/knowledge base context if applicable
    if any(word in message.lower() for word in ["what is", "define", "how to", "tell me about", "ayurveda", "dosha", "yoga"]):
        lines.append("Provide educational information based on Ayurvedic principles and Yoga science.")
    
    lines.extend([
        "Respond conversationally - be natural, ask questions, and show genuine interest.",
        "Keep responses under 150 words but make them feel personal, not robotic.",
        "If they ask about specific topics (diet, yoga, sleep, stress), provide practical tips.",
        "Use your knowledge of Ayurveda to explain concepts if asked.",
        "Always end with an open-ended question or invitation to continue the conversation.",
        "Use emojis occasionally to make it friendly 😊",
        "Remember: you're a coach, not just an AI - be encouraging and actionable!"
    ])
  
  return "\n".join(lines)


def run_gemini_chat(prompt: str):
  """Call Gemini with fallbacks; return (text or None, meta dict)."""
  token = os.getenv("GEMINI_API_KEY")
  
  # Debug: Check if we have an API key
  if not token or token.strip() == "":
    return None, {"source": "fallback", "reason": "missing_api_key", "debug": "No API key found in environment"}
  
  # Check if the API key looks valid (should start with AIza)
  if not token.startswith("AIza"):
    return None, {"source": "fallback", "reason": "invalid_api_key_format", "error": f"API key format incorrect: starts with {token[:4]}..."}

  try:
    # Configure Gemini with the API key
    genai.configure(api_key=token)
    
    model_candidates = [
      "gemini-3-flash-preview",
      "gemini-3-pro-preview",
      "gemini-flash-latest",
      "gemini-pro-latest",
      "gemini-1.5-flash",
      "gemini-pro",
    ]

    last_error = None
    for model_name in model_candidates:
      try:
        model = genai.GenerativeModel(model_name)
        response = model.generate_content(prompt)
        text = getattr(response, "text", "") or str(response)
        if text:
          return text.strip(), {"source": "gemini", "model": model_name}
      except Exception as exc:
        last_error = exc
        msg = str(exc)
        if "API key not valid" in msg or "API_KEY_INVALID" in msg or "API key" in msg:
          return None, {"source": "fallback", "reason": "invalid_api_key", "error": msg}

    return None, {"source": "fallback", "reason": "gemini_error", "error": str(last_error) if last_error else "unknown"}
  
  except Exception as config_error:
    return None, {"source": "fallback", "reason": "config_error", "error": str(config_error)}


def rule_based_chat_response(latest_assessment, by_meal, by_day, message: str) -> str:
  """Conversational backup when Gemini is unavailable."""
  message_lower = message.lower()
  
  # Knowledge base for specific common questions
  kb = {
      "vata": "Vata is characterized by the elements of Air and Space. It governs movement and communication. People with dominant Vata tend to be thin, light-framed, and energetic but may struggle with anxiety or irregular digestion.",
      "pitta": "Pitta is characterized by the elements of Fire and Water. It governs digestion and transformation. Pitta types are often athletic, focused, and intense, but can be prone to irritability and acidity.",
      "kapha": "Kapha is characterized by the elements of Earth and Water. It governs structure and lubrication. Kapha individuals are typically calm, steady, and strong, though they may face issues with sluggishness or weight gain.",
      "ayurveda": "Ayurveda is an ancient Indian system of medicine focused on balancing bodily systems through diet, herbal treatment, and yogic breathing. It emphasizes prevention and personalized wellness based on your unique constitution (Prakriti).",
      "yoga": "Yoga is a group of physical, mental, and spiritual practices which originated in ancient India. In AyurWell, we use it to balance your specific Dosha through targeted postures and breathing exercises.",
      "diet": "Ayurvedic diet focuses on eating according to your Dosha. Vata needs warm, grounding foods; Pitta needs cooling, non-spicy foods; Kapha needs light, warming, and stimulating foods.",
      "meditation": "Meditation in Ayurveda helps calm the mind and balance the nervous system. Different techniques like Nadi Shodhana (Alternate Nostril Breathing) are used depending on your current state of balance.",
  }

  response_parts = []
  
  # Check if it's a specific knowledge base question
  found_kb = False
  for key, value in kb.items():
      if key in message_lower:
          response_parts.append(f"Regarding '{key.capitalize()}': {value}")
          found_kb = True
          break

  if not found_kb:
      response_parts.append("Hey there! 👋 I'd love to help you with that.")

  if latest_assessment:
    analysis = latest_assessment["analysis"]
    dominant = analysis.get("dominant", "balanced")
    
    if not found_kb:
        response_parts.append(f"Based on your assessment, you seem to have {dominant} tendencies. ")
    
    recs = analysis.get("recommendations", {})
    if recs:
      response_parts.append("\nHere are some personalized suggestions for you:")
      
      key_mapping = {
        "morning": "Morning routine",
        "water": "Hydration", 
        "yoga": "Movement",
        "sleep": "Sleep quality",
        "food": "Nutrition"
      }
      
      count = 0
      for key, display_name in key_mapping.items():
        value = recs.get(key)
        if value:
          if isinstance(value, list):
            tip = value[0] if value else ""
          else:
            tip = str(value)
          if tip:
            response_parts.append(f"• {display_name}: {tip}")
            count += 1
        if count >= 3: break
  
  if not found_kb:
      # Add general wellness advice
      response_parts.append("\nFor today, I'd suggest:")
      response_parts.append("• Drink plenty of water throughout the day 💧")
      response_parts.append("• Take a 15-20 minute walk in nature 🌿")
      response_parts.append("• Choose warm, nourishing meals over cold ones 🍲")
  
  if message and not found_kb:
    response_parts.append(f"\nRegarding your question about '{message}', ")
    response_parts.append("I'd be happy to explore that more when my AI connection is fully updated!")
  
  response_parts.append("\nWhat's one small wellness goal you'd like to focus on today? 😊")
  
  return "\n".join(response_parts)


def predict_meal_minutes(conn: sqlite3.Connection, user_id: int, meal_type: str) -> float:
  rows = conn.execute(
    """
    SELECT logged_at
    FROM meal_logs
    WHERE user_id = ? AND meal_type = ?
    ORDER BY logged_at ASC
    LIMIT ?
    """,
    (user_id, meal_type, PREDICTION_WINDOW),
  ).fetchall()

  if not rows:
    return DEFAULT_MEAL_TIMES.get(meal_type, 13 * 60)

  times = [minutes_since_midnight(parse_logged_at(row["logged_at"])) for row in rows]
  n = len(times)
  xs = list(range(n))
  x_mean = sum(xs) / n
  y_mean = sum(times) / n
  denom = sum((x - x_mean) ** 2 for x in xs) or 1
  slope = sum((x - x_mean) * (y - y_mean) for x, y in zip(xs, times)) / denom
  intercept = y_mean - slope * x_mean
  trend_prediction = slope * n + intercept
  blended = 0.6 * trend_prediction + 0.4 * y_mean
  return max(0, min(blended, 24 * 60))


def should_send_notification(target_minutes: float) -> bool:
  now_minutes = minutes_since_midnight(datetime.now())
  notify_at = max(target_minutes - REMINDER_LEAD_MINUTES, 0)
  return notify_at <= now_minutes < notify_at + NOTIFY_WINDOW_MINUTES


def send_telegram_message(chat_id: str, text: str) -> bool:
  token = os.getenv("TELEGRAM_BOT_TOKEN")
  if not token or not chat_id:
    return False
  try:
    response = requests.post(
      f"https://api.telegram.org/bot{token}/sendMessage",
      json={"chat_id": chat_id, "text": text},
      timeout=8,
    )
    return response.status_code == 200
  except Exception:
    return False


def run_smart_diet_notifications():
  conn = get_db()
  users = conn.execute(
    "SELECT id, name, telegram_chat_id FROM users WHERE telegram_chat_id IS NOT NULL AND telegram_chat_id != ''"
  ).fetchall()

  sent = []
  for user in users:
    for meal in MEAL_TYPES:
      predicted = predict_meal_minutes(conn, user["id"], meal)
      if should_send_notification(predicted):
        label = minutes_to_label(predicted - REMINDER_LEAD_MINUTES)
        success = send_telegram_message(
          user["telegram_chat_id"],
          f"Hi {user['name']}! Based on your recent pattern, it's almost time for {meal}. Next reminder is set for {label}.",
        )
        if success:
          sent.append({"user_id": user["id"], "meal": meal, "reminder_for": label})
  conn.close()
  return sent


@app.route("/")
def index():
  if get_logged_in_user():
    return redirect(url_for("home_page"))
  return render_template("auth.html")


@app.route("/home")
@login_required
def home_page():
  return render_template("home.html", user=to_public_user(get_logged_in_user()))


@app.route("/music/<path:filename>")
def music_file(filename: str):
  return send_from_directory(BASE_DIR / "music", filename)


@app.route("/assessment")
@login_required
def assessment_page():
  return render_template("assessment.html", user=to_public_user(get_logged_in_user()))


@app.route("/dashboard")
@login_required
def dashboard_page():
  return render_template("dashboard.html", user=to_public_user(get_logged_in_user()))


@app.route("/diet")
@login_required
def diet_page():
  return render_template("diet.html", user=to_public_user(get_logged_in_user()))


@app.route("/posture")
@login_required
def posture_page():
  return render_template("posture.html", user=to_public_user(get_logged_in_user()))

@app.route("/meditation")
@login_required
def meditation_page():
  return render_template("meditation.html", user=to_public_user(get_logged_in_user()))


@app.route("/about")
@login_required
def about_page():
  return render_template("about.html", user=to_public_user(get_logged_in_user()))


@app.route("/api/session", methods=["GET"])
def api_session():
  row = get_logged_in_user()
  if not row:
    return jsonify({"logged_in": False})
  return jsonify({"logged_in": True, "user": to_public_user(row)})


@app.route("/api/meals/log", methods=["POST"])
def api_log_meal():
  user = get_logged_in_user()
  if not user:
    return jsonify({"error": "Login required."}), 401

  data = request.get_json(silent=True) or {}
  meal_type = str(data.get("meal_type", "lunch")).strip().lower()
  if meal_type not in MEAL_TYPES:
    return jsonify({"error": f"meal_type must be one of {MEAL_TYPES}."}), 400

  logged_at_raw = data.get("logged_at")
  try:
    logged_at = datetime.fromisoformat(logged_at_raw) if logged_at_raw else datetime.now()
  except Exception:
    return jsonify({"error": "logged_at must be ISO timestamp (YYYY-MM-DDTHH:MM:SS)."}), 400

  conn = get_db()
  conn.execute(
    "INSERT INTO meal_logs (user_id, meal_type, logged_at) VALUES (?, ?, ?)",
    (user["id"], meal_type, logged_at.isoformat()),
  )
  conn.commit()
  predicted = predict_meal_minutes(conn, user["id"], meal_type)
  conn.close()

  return jsonify(
    {
      "ok": True,
      "meal_type": meal_type,
      "logged_at": logged_at.isoformat(),
      "next_prediction_minutes": predicted,
      "next_prediction_label": minutes_to_label(predicted),
    }
  )


@app.route("/api/meals/prediction", methods=["GET"])
def api_meal_prediction():
  user = get_logged_in_user()
  if not user:
    return jsonify({"error": "Login required."}), 401

  meal_type = str(request.args.get("meal_type", "lunch")).strip().lower()
  if meal_type not in MEAL_TYPES:
    return jsonify({"error": f"meal_type must be one of {MEAL_TYPES}."}), 400

  conn = get_db()
  predicted = predict_meal_minutes(conn, user["id"], meal_type)
  conn.close()
  return jsonify(
    {
      "meal_type": meal_type,
      "prediction_minutes": predicted,
      "prediction_label": minutes_to_label(predicted),
      "lead_minutes": REMINDER_LEAD_MINUTES,
    }
  )


@app.route("/api/activity/history", methods=["GET"])
def api_activity_history():
  user = get_logged_in_user()
  if not user:
    return jsonify({"error": "Login required."}), 401
    
  limit = int(request.args.get("limit", 20))
  end_date = request.args.get("date")
  
  if end_date:
      try:
          end_dt = datetime.fromisoformat(end_date).replace(hour=23, minute=59, second=59)
          end_ts = end_dt.isoformat()
      except:
          end_ts = datetime.now().isoformat()
  else:
      end_ts = datetime.now().isoformat()

  conn = get_db()
  
  activities = []
  
  # Fetch Meal Logs
  meals = conn.execute(
    "SELECT 'meal' as type, meal_type as title, logged_at as timestamp FROM meal_logs WHERE user_id = ? AND logged_at <= ? ORDER BY logged_at DESC LIMIT ?", 
    (user["id"], end_ts, limit)
  ).fetchall()
  for m in meals: activities.append(dict(m))
    
  # Fetch Food Logs
  foods = conn.execute(
    "SELECT 'food' as type, item as title, logged_at as timestamp, calories FROM food_logs WHERE user_id = ? AND logged_at <= ? ORDER BY logged_at DESC LIMIT ?",
    (user["id"], end_ts, limit)
  ).fetchall()
  for f in foods:
    d = dict(f)
    d["title"] = f"Logged {f['title']} ({f['calories']} kcal)"
    activities.append(d)
    
  # Fetch Pose Practice
  poses = conn.execute(
    "SELECT 'pose' as type, pose_name as title, practice_date as timestamp, duration_seconds as duration, confidence_score as confidence FROM pose_practice WHERE user_id = ? AND practice_date <= ? ORDER BY practice_date DESC LIMIT ?",
    (user["id"], end_ts, limit)
  ).fetchall()
  for p in poses:
    d = dict(p)
    d["title"] = f"Practiced {p['title'].title()} Pose"
    d["meta"] = f"{int(p['duration'])}s, {int(p['confidence']*100)}% accuracy"
    activities.append(d)
    
  # Fetch Assessments
  assessments = conn.execute(
    "SELECT 'assessment' as type, created_at as timestamp FROM assessment_results WHERE user_id = ? AND created_at <= ? ORDER BY created_at DESC LIMIT ?",
    (user["id"], end_ts, limit)
  ).fetchall()
  for a in assessments:
    d = dict(a)
    d["title"] = "Completed Dosha Assessment"
    activities.append(d)
    
  conn.close()
  
  # Sort by timestamp DESC
  activities.sort(key=lambda x: parse_logged_at(x["timestamp"]), reverse=True)
  
  return jsonify({
    "ok": True,
    "history": activities[:limit]
  })


@app.route("/api/food/log", methods=["POST"])
def api_food_log():

  data = request.get_json(silent=True) or {}
  item = str(data.get("item", "")).strip()
  meal_type = str(data.get("meal_type", "snack")).strip().lower()
  calories = parse_calories(data.get("calories"))
  if not item or calories <= 0:
    return jsonify({"error": "Item and positive calories are required."}), 400
  if meal_type not in FOOD_TYPES:
    return jsonify({"error": f"meal_type must be one of {FOOD_TYPES}."}), 400

  logged_at_raw = data.get("logged_at")
  if logged_at_raw:
    try:
      logged_at = datetime.fromisoformat(logged_at_raw)
    except Exception:
      return jsonify({"error": "logged_at must be ISO timestamp (YYYY-MM-DDTHH:MM:SS)."}), 400
  else:
    logged_at = datetime.now()

  conn = get_db()
  conn.execute(
    "INSERT INTO food_logs (user_id, item, calories, meal_type, logged_at) VALUES (?, ?, ?, ?, ?)",
    (user["id"], item, calories, meal_type, logged_at.isoformat()),
  )
  conn.commit()
  conn.close()
  return jsonify(
    {
      "ok": True,
      "item": item,
      "calories": calories,
      "meal_type": meal_type,
      "logged_at": logged_at.isoformat(),
    }
  )


@app.route("/api/food/summary", methods=["GET"])
def api_food_summary():
  user = get_logged_in_user()
  if not user:
    return jsonify({"error": "Login required."}), 401

  try:
    days = int(request.args.get("days", 7))
    end_date = request.args.get("date") # YYYY-MM-DD
  except Exception:
    days = 7
    end_date = None
  days = max(1, min(days, 30))

  conn = get_db()
  by_meal, by_day, recent, totals = fetch_food_summary(conn, user["id"], days, end_date)
  conn.close()

  return jsonify(
    {
      "by_meal": by_meal,
      "by_day": by_day,
      "recent": recent,
      "totals": totals,
      "range_days": days,
    }
  )


@app.route("/api/food/ai_estimate", methods=["POST"])
def api_food_ai_estimate():
  user = get_logged_in_user()
  if not user:
    return jsonify({"error": "Login required."}), 401

  data = request.get_json(silent=True) or {}
  description = str(data.get("description", "")).strip()
  meal_type = str(data.get("meal_type", "snack")).strip().lower()
  if not description:
    return jsonify({"error": "description is required."}), 400
  if meal_type not in FOOD_TYPES:
    return jsonify({"error": f"meal_type must be one of {FOOD_TYPES}."}), 400

  calories = ai_estimate_calories(description)
  source = "ai" if calories is not None else "fallback"
  if calories is None:
    calories = 250.0
  nutrients = estimate_nutrients(description, calories)

  logged_at = datetime.now()
  conn = get_db()
  conn.execute(
    "INSERT INTO food_logs (user_id, item, calories, meal_type, logged_at) VALUES (?, ?, ?, ?, ?)",
    (user["id"], description, calories, meal_type, logged_at.isoformat()),
  )
  conn.commit()
  conn.close()

  return jsonify(
    {
      "ok": True,
      "item": description,
      "calories": calories,
      "meal_type": meal_type,
      "logged_at": logged_at.isoformat(),
      "source": source,
      "nutrients": nutrients,
    }
  )


@app.route("/api/assessment/save", methods=["POST"])
def api_assessment_save():
  user = get_logged_in_user()
  if not user:
    return jsonify({"error": "Login required."}), 401

  data = request.get_json(silent=True) or {}
  profile = data.get("profile")
  analysis = data.get("analysis")
  if not isinstance(profile, dict) or not isinstance(analysis, dict):
    return jsonify({"error": "profile and analysis are required objects."}), 400

  conn = get_db()
  conn.execute(
    "INSERT INTO assessment_results (user_id, profile_json, analysis_json) VALUES (?, ?, ?)",
    (user["id"], json_dumps(profile), json_dumps(analysis)),
  )
  conn.commit()
  conn.close()
  return jsonify({"ok": True})


@app.route("/api/assessment/latest", methods=["GET"])
def api_assessment_latest():
  user = get_logged_in_user()
  if not user:
    return jsonify({"error": "Login required."}), 401

  conn = get_db()
  latest = fetch_latest_assessment(conn, user["id"])
  conn.close()
  if not latest:
    return jsonify({"exists": False})

  return jsonify(
    {
      "exists": True,
      "created_at": latest["created_at"],
      "profile": latest["profile"],
      "analysis": latest["analysis"],
    }
  )


@app.route("/api/assessment/enhance", methods=["POST"])
def api_assessment_enhance():
  user = get_logged_in_user()
  if not user:
    return jsonify({"error": "Login required."}), 401

  data = request.get_json(silent=True) or {}
  profile = data.get("profile")
  analysis = data.get("analysis")
  if not profile or not analysis:
    return jsonify({"error": "profile and analysis are required."}), 400

  prompt = (
    "You are an Ayurvedic lifestyle coach AI for AyurWell.\n"
    "Based on the following user profile and rule-based dosha analysis, generate 5 specific, actionable recommendations.\n"
    "Format your response as a simple paragraph focusing on these 5 areas: Exercises, Foods to Eat, Foods to Avoid, Drinks/Hydration, and Daily Lifestyle.\n\n"
    f"User profile:\n{json_dumps(profile)}\n\n"
    f"Rule-based analysis:\n{json_dumps(analysis)}\n\n"
    "Constraints:\n"
    "- Keep language clear and non-medical.\n"
    "- Include a caution that chronic conditions need doctor guidance.\n"
    "- Do not use markdown bullet points, write flowing sentences that mention the 5 key areas clearly."
  )
  text, meta = run_gemini_chat(prompt)
  if not text:
    return jsonify({"error": meta.get("reason", "unknown error")}), 500

  return jsonify({"ok": True, "text": text, "meta": meta})


@app.route("/api/telegram/chat", methods=["POST"])
def api_save_telegram_chat():
  user = get_logged_in_user()
  if not user:
    return jsonify({"error": "Login required."}), 401

  data = request.get_json(silent=True) or {}
  chat_id = str(data.get("chat_id", "")).strip()
  if not chat_id:
    return jsonify({"error": "chat_id is required."}), 400

  conn = get_db()
  conn.execute("UPDATE users SET telegram_chat_id = ? WHERE id = ?", (chat_id, user["id"]))
  conn.commit()
  conn.close()
  return jsonify({"ok": True, "chat_id": chat_id})


@app.route("/api/user/update", methods=["POST"])
def api_update_user():
  current = get_logged_in_user()
  if not current:
    return jsonify({"error": "Login required."}), 401

  # Handle both JSON and FormData requests
  if request.is_json:
      data = request.get_json(silent=True) or {}
      name = str(data.get("name", current["name"])).strip()
      gender = str(data.get("gender", current["gender"])).strip()
      avatar_url = str(data.get("avatar_url", "")).strip() or current.get("avatar_url")
      try:
        age = int(data.get("age", current["age"]))
      except Exception:
        age = current["age"]
  else:
      data = request.form
      name = str(data.get("name", current["name"])).strip()
      gender = str(data.get("gender", current["gender"])).strip()
      avatar_url = current.get("avatar_url")
      try:
        age = int(data.get("age", current["age"]))
      except Exception:
        age = current["age"]
        
      # Handle file upload
      if 'avatar_file' in request.files:
          file = request.files['avatar_file']
          if file and file.filename != '' and allowed_file(file.filename):
              # Create a secure and unique filename
              ext = file.filename.rsplit('.', 1)[1].lower()
              filename = secure_filename(f"user_{current['id']}_{int(time())}.{ext}")
              file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
              file.save(file_path)
              avatar_url = url_for('static', filename=f'uploads/{filename}')

  if not name or age < 10 or age > 110:
    return jsonify({"error": "Provide a name and a valid age (10-110)."}), 400

  try:
      conn = get_db()
      conn.execute(
        "UPDATE users SET name = ?, age = ?, gender = ?, avatar_url = ? WHERE id = ?",
        (name, age, gender, avatar_url, current["id"]),
      )
      conn.commit()
      row = conn.execute(
        "SELECT id, name, email, age, gender, avatar_url FROM users WHERE id = ?",
        (current["id"],),
      ).fetchone()
      conn.close()
      
      if not row:
          return jsonify({"error": "User sync error. Please re-login."}), 500
          
      session["user_id"] = row["id"]
      return jsonify({"ok": True, "user": to_public_user(row)})
  except Exception as e:
      app.logger.error(f"Profile Update Error: {str(e)}")
      return jsonify({"error": "Failed to save profile changes to database."}), 500


@app.route("/cron/notify", methods=["GET"])
def cron_notify():
  expected = os.getenv("NOTIFY_CRON_TOKEN", "")
  token = request.args.get("token", "")
  if expected and token != expected:
    return jsonify({"error": "Forbidden"}), 403

  sent = run_smart_diet_notifications()
  return jsonify({"count": len(sent), "sent": sent})


@app.route("/api/register", methods=["POST"])
def api_register():
  data = request.get_json(silent=True) or {}
  name = str(data.get("name", "")).strip()
  email = str(data.get("email", "")).strip().lower()
  password = str(data.get("password", ""))
  gender = str(data.get("gender", "")).strip()

  try:
    age = int(data.get("age", 0))
  except (TypeError, ValueError):
    age = 0

  if not name or not email or not password or not gender or age < 10 or age > 100:
    return jsonify({"error": "Invalid registration data."}), 400
  if len(password) < 6:
    return jsonify({"error": "Password must be at least 6 characters."}), 400

  conn = get_db()
  exists = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
  if exists:
    conn.close()
    return jsonify({"error": "Email already registered. Please login."}), 409

  password_hash = generate_password_hash(password)
  cursor = conn.execute(
    """
    INSERT INTO users (name, email, password_hash, age, gender)
    VALUES (?, ?, ?, ?, ?)
    """,
    (name, email, password_hash, age, gender),
  )
  conn.commit()
  user_id = cursor.lastrowid
  row = conn.execute(
    "SELECT id, name, email, age, gender FROM users WHERE id = ?",
    (user_id,),
  ).fetchone()
  conn.close()

  session["user_id"] = user_id
  return jsonify({"ok": True, "user": to_public_user(row)})


@app.route("/api/login", methods=["POST"])
def api_login():
  data = request.get_json(silent=True) or {}
  email = str(data.get("email", "")).strip().lower()
  password = str(data.get("password", ""))

  if not email or not password:
    return jsonify({"error": "Email and password are required."}), 400

  conn = get_db()
  row = conn.execute(
    """
    SELECT id, name, email, age, gender, password_hash
    FROM users
    WHERE email = ?
    """,
    (email,),
  ).fetchone()
  conn.close()

  if not row or not check_password_hash(row["password_hash"], password):
    return jsonify({"error": "Invalid email or password."}), 401

  session["user_id"] = row["id"]
  return jsonify(
    {
      "ok": True,
      "user": {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "age": row["age"],
        "gender": row["gender"],
      },
    }
  )


@app.route("/api/logout", methods=["POST"])
def api_logout():
  session.pop("user_id", None)
  return jsonify({"ok": True})


@app.route("/api/chat/coach", methods=["POST"])
def api_chat_coach():
  user = get_logged_in_user()
  if not user:
    return jsonify({"error": "Login required."}), 401

  data = request.get_json(silent=True) or {}
  message = str(data.get("message", "")).strip()
  if not message:
    return jsonify({"error": "message is required."}), 400

  conn = get_db()
  latest_assessment = fetch_latest_assessment(conn, user["id"])
  by_meal, by_day, _recent, _totals = fetch_food_summary(conn, user["id"], 7)
  conn.close()

  prompt = build_chat_context(user, latest_assessment, by_meal, by_day, message)

  ai_text, meta = run_gemini_chat(prompt)
  source = meta.get("source")

  if not ai_text:
    # Gemini unavailable; use deterministic rule-based fallback
    reply = rule_based_chat_response(latest_assessment, by_meal, by_day, message)
    status = 206  # Partial — served fallback
    if meta.get("reason") == "invalid_api_key":
      meta["hint"] = (
        "API key invalid. Set GEMINI_API_KEY in .env from Google Cloud Console and restart the app."
      )
  else:
    reply = ai_text
    status = 200

  payload = {"ok": True, "reply": reply, "source": source}
  payload.update({k: v for k, v in meta.items() if k not in {"source"}})
  return jsonify(payload), status


@app.route("/api/nutrition/fact", methods=["GET"])
def api_nutrition_fact():
    global daily_fact_cache
    today = datetime.now().strftime("%Y-%m-%d")
    
    if daily_fact_cache["last_updated"] == today and daily_fact_cache["fact"]:
        return jsonify({"ok": True, "fact": daily_fact_cache["fact"]})
    
    # Generate new fact using Gemini
    prompt = (
        "You are an Ayurvedic nutrition expert for AyurWell.\n"
        "Generate a single, short, and surprising nutrition fact or tip of the day (max 30 words).\n"
        "The fact should be based on either Ayurveda or modern nutrition science.\n"
        "Format it simply with one or two sentences and an optional emoji at the end."
    )
    
    text, meta = run_gemini_chat(prompt)
    if text:
        daily_fact_cache["fact"] = text
        daily_fact_cache["last_updated"] = today
        return jsonify({"ok": True, "fact": text})
    
    # Fallback if Gemini fails
    fallback_facts = [
        "Sipping warm water throughout the day helps flush out toxins and keeps your digestive fire (Agni) strong.",
        "Honey should never be heated or added to boiling liquids as it is believed to become toxic in Ayurveda.",
        "Chewing fennel seeds after a meal is a natural way to aid digestion and freshen your breath.",
        "Triphala is an ancient Ayurvedic formula that supports colon health and regular elimination.",
        "Ghee (clarified butter) is considered one of the healthiest fats in Ayurveda for its grounding and nourishing properties."
    ]
    import random
    fact = random.choice(fallback_facts)
    return jsonify({"ok": True, "fact": fact})


@app.route("/api/search", methods=["GET"])
def api_search():
    """Dynamic search API using Gemini or fallback knowledge base."""
    user = get_logged_in_user()
    query = request.args.get("q", "").strip()
    if not query:
        return jsonify({"error": "Query is required."}), 400

    # Build search-specific prompt
    prompt = (
        f"You are the AyurWell wellness expert. Search and explain: '{query}'.\n"
        "Provide a concise, helpful answer (max 100 words) based on Ayurveda and modern wellness.\n"
        "If it's a specific health question, give general advice and recommend consulting a doctor."
    )

    ai_text, meta = run_gemini_chat(prompt)
    
    if ai_text:
        return jsonify({
            "ok": True,
            "query": query,
            "result": ai_text,
            "source": "gemini"
        })
    
    # Fallback to local knowledge base
    kb = {
        "vata": "Vata is characterized by the elements of Air and Space. It governs movement and communication. People with dominant Vata tend to be thin, light-framed, and energetic but may struggle with anxiety or irregular digestion.",
        "pitta": "Pitta is characterized by the elements of Fire and Water. It governs digestion and transformation. Pitta types are often athletic, focused, and intense, but can be prone to irritability and acidity.",
        "kapha": "Kapha is characterized by the elements of Earth and Water. It governs structure and lubrication. Kapha individuals are typically calm, steady, and strong, though they may face issues with sluggishness or weight gain.",
        "ayurveda": "Ayurveda is an ancient Indian system of medicine focused on balancing bodily systems through diet, herbal treatment, and yogic breathing. It emphasizes prevention and personalized wellness based on your unique constitution (Prakriti).",
        "yoga": "Yoga is a group of physical, mental, and spiritual practices which originated in ancient India. In AyurWell, we use it to balance your specific Dosha through targeted postures and breathing exercises.",
        "diet": "Ayurvedic diet focuses on eating according to your Dosha. Vata needs warm, grounding foods; Pitta needs cooling, non-spicy foods; Kapha needs light, warming, and stimulating foods.",
        "meditation": "Meditation in Ayurveda helps calm the mind and balance the nervous system. Different techniques like Nadi Shodhana (Alternate Nostril Breathing) are used depending on your current state of balance.",
    }
    
    # Simple keyword match for fallback
    query_lower = query.lower()
    fallback_result = None
    
    # Check for specific doshas first
    if "vata" in query_lower:
        fallback_result = kb["vata"]
    elif "pitta" in query_lower:
        fallback_result = kb["pitta"]
    elif "kapha" in query_lower:
        fallback_result = kb["kapha"]
    elif "dosha" in query_lower:
        fallback_result = "In Ayurveda, Doshas are the three biological energies—Vata, Pitta, and Kapha—that govern our physical and mental processes. Everyone has a unique mix of these three, and health is achieved when they are in their natural state of balance."
    elif "diet" in query_lower or "food" in query_lower:
        fallback_result = kb["diet"]
    elif "yoga" in query_lower or "exercise" in query_lower:
        fallback_result = kb["yoga"]
    elif "meditation" in query_lower or "breath" in query_lower:
        fallback_result = kb["meditation"]
    
    if not fallback_result:
        for key in kb:
            if key in query_lower:
                fallback_result = kb[key]
                break
    
    if not fallback_result:
        fallback_result = "I couldn't find a specific answer, but I'm here to help with your wellness journey! Try asking about Doshas (Vata, Pitta, Kapha), Yoga, or Diet."
            
    return jsonify({
        "ok": True,
        "query": query,
        "result": fallback_result,
        "source": "fallback"
    })


@app.route("/photos/<path:filename>")
def serve_photos(filename):
  photos_dir = BASE_DIR / "photos"
  return send_from_directory(photos_dir, filename)


# ==================== Pose Detection and Yoga Coach Routes ====================

def detect_pose(image, pose_model, display=True):
  """
  Detect pose landmarks in an image using MediaPipe.
  
  Args:
    image: Input image
    pose_model: MediaPipe Pose model
    display: Whether to draw landmarks on image
    
  Returns:
    Tuple of (output_image, landmarks)
  """
  output_image = image.copy()
  imageRGB = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
  results = pose_model.process(imageRGB)
  height, width, _ = image.shape
  landmarks = []
  
  if results.pose_landmarks:
    mp_drawing.draw_landmarks(image=output_image, landmark_list=results.pose_landmarks,
                              connections=mp_pose.POSE_CONNECTIONS)
    for landmark in results.pose_landmarks.landmark:
      landmarks.append((int(landmark.x * width), int(landmark.y * height),
                       (landmark.z * width)))
  
  return output_image, landmarks


def gen_frames():
  """Generate video frames with pose detection"""
  video = cv2.VideoCapture(0)
  frame_count = 0
  pose_start_time = time()
  
  try:
    while True:
      success, frame = video.read()
      if not success:
        break
      
      frame_count += 1
      frame = cv2.flip(frame, 1)
      frame_height, frame_width, _ = frame.shape
      frame = cv2.resize(frame, (int(frame_width * (640 / frame_height)), 640))
      
      frame, landmarks = detect_pose(frame, pose, display=True)
      
      # Classify the pose
      global pose_session
      if landmarks:
        pose_name, confidence, feedback = PoseClassifier.classify_pose(landmarks)
        pose_session['current_pose'] = pose_name
        pose_session['current_confidence'] = confidence
        pose_session['feedback'] = feedback
        
        if pose_session['session_start'] is None:
          pose_session['session_start'] = time()
        
        # Update session duration
        pose_session['total_duration'] = time() - pose_session['session_start']
      
      # Add pose info to frame
      cv2.putText(frame, pose_session['current_pose'], (10, 30), 
                  cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
      cv2.putText(frame, f"Confidence: {pose_session['current_confidence']:.2f}", 
                  (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
      
      ret, buffer = cv2.imencode('.jpg', frame)
      frame = buffer.tobytes()
      yield (b'--frame\r\n'
             b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
  finally:
    video.release()


@app.route('/video_feed')
def video_feed():
  """Serve video stream with pose detection"""
  return Response(gen_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')


@app.route('/pose_detection')
def pose_detection():
  """Render pose detection page"""
  user = get_logged_in_user()
  if user:
    return render_template('posture.html', user=to_public_user(user))
  return redirect(url_for('index'))


@app.route('/api/poses/all', methods=['GET'])
def api_get_all_poses():
  """Get all available yoga poses grouped by difficulty"""
  user = get_logged_in_user()
  if not user:
    return jsonify({"error": "Login required."}), 401
  
  all_poses = PoseClassifier.get_all_poses()
  return jsonify({
    "ok": True,
    "poses": all_poses
  })


@app.route('/api/poses/info', methods=['GET'])
def api_get_pose_info():
  """Get detailed information about a specific pose"""
  user = get_logged_in_user()
  if not user:
    return jsonify({"error": "Login required."}), 401
  
  pose_name = request.args.get('pose_name', '').strip()
  if not pose_name:
    return jsonify({"error": "pose_name is required."}), 400
  
  info = PoseClassifier.get_pose_info(pose_name)
  if not info:
    return jsonify({"error": f"Pose '{pose_name}' not found."}), 404
  
  return jsonify({
    "ok": True,
    "pose_name": pose_name,
    "info": info
  })


@app.route('/api/poses/progression', methods=['GET'])
def api_get_pose_progression():
  """Get suggested next poses based on current pose difficulty"""
  user = get_logged_in_user()
  if not user:
    return jsonify({"error": "Login required."}), 401
  
  current_pose = request.args.get('current_pose', '').strip()
  if not current_pose:
    return jsonify({"error": "current_pose is required."}), 400
  
  suggested = PoseClassifier.get_pose_progression(current_pose)
  return jsonify({
    "ok": True,
    "current_pose": current_pose,
    "suggested_next": suggested
  })


@app.route('/api/poses/status', methods=['GET'])
def api_pose_status():
  """Get current pose detection status"""
  global pose_session
  return jsonify({
    "ok": True,
    "current_pose": pose_session['current_pose'],
    "confidence": pose_session['current_confidence'],
    "feedback": pose_session['feedback'],
    "duration": pose_session['total_duration']
  })


@app.route('/api/poses/track', methods=['POST'])
def api_track_pose_practice():
  """Track a completed pose practice session"""
  user = get_logged_in_user()
  if not user:
    return jsonify({"error": "Login required."}), 401
  
  data = request.get_json(silent=True) or {}
  pose_name = str(data.get('pose_name', '')).strip()
  duration = float(data.get('duration_seconds', 0))
  confidence = float(data.get('confidence_score', 0))
  notes = str(data.get('notes', '')).strip()
  
  if not pose_name or duration <= 0 or confidence < 0 or confidence > 1:
    return jsonify({"error": "Invalid pose practice data."}), 400
  
  conn = get_db()
  conn.execute(
    """
    INSERT INTO pose_practice (user_id, pose_name, duration_seconds, confidence_score, notes)
    VALUES (?, ?, ?, ?, ?)
    """,
    (user["id"], pose_name, duration, confidence, notes if notes else None)
  )
  conn.commit()
  conn.close()
  
  return jsonify({
    "ok": True,
    "pose_name": pose_name,
    "duration_seconds": duration,
    "confidence_score": confidence
  })


@app.route('/api/poses/history', methods=['GET'])
def api_get_pose_history():
  """Get user's pose practice history"""
  user = get_logged_in_user()
  if not user:
    return jsonify({"error": "Login required."}), 401
  
  try:
    days = int(request.args.get('days', 30))
  except Exception:
    days = 30
  days = max(1, min(days, 90))
  
  since = datetime.now() - timedelta(days=days)
  conn = get_db()
  rows = conn.execute(
    """
    SELECT pose_name, duration_seconds, confidence_score, practice_date, notes
    FROM pose_practice
    WHERE user_id = ? AND practice_date >= ?
    ORDER BY practice_date DESC
    """,
    (user["id"], since.isoformat())
  ).fetchall()
  conn.close()
  
  history = [{
    "pose_name": row["pose_name"],
    "duration_seconds": row["duration_seconds"],
    "confidence_score": row["confidence_score"],
    "practice_date": row["practice_date"],
    "notes": row["notes"]
  } for row in rows]
  
  # Calculate statistics
  if history:
    total_duration = sum(h["duration_seconds"] for h in history)
    avg_confidence = sum(h["confidence_score"] for h in history) / len(history)
    unique_poses = len(set(h["pose_name"] for h in history))
  else:
    total_duration = 0
    avg_confidence = 0
    unique_poses = 0
  
  return jsonify({
    "ok": True,
    "history": history,
    "stats": {
      "total_duration_seconds": total_duration,
      "average_confidence": avg_confidence,
      "unique_poses_practiced": unique_poses,
      "total_sessions": len(history),
      "range_days": days
    }
  })


@app.route('/api/poses/stats', methods=['GET'])
def api_pose_stats():
  """Get comprehensive pose practice statistics for user"""
  user = get_logged_in_user()
  if not user:
    return jsonify({"error": "Login required."}), 401
  
  conn = get_db()
  
  # Get all-time stats
  all_rows = conn.execute(
    """
    SELECT pose_name, duration_seconds, confidence_score
    FROM pose_practice
    WHERE user_id = ?
    """,
    (user["id"],)
  ).fetchall()
  
  # Get stats by pose
  pose_stats = defaultdict(lambda: {"count": 0, "total_duration": 0, "avg_confidence": 0})
  for row in all_rows:
    pose_name = row["pose_name"]
    pose_stats[pose_name]["count"] += 1
    pose_stats[pose_name]["total_duration"] += row["duration_seconds"]
    pose_stats[pose_name]["avg_confidence"] += row["confidence_score"]
  
  for pose in pose_stats:
    count = pose_stats[pose]["count"]
    pose_stats[pose]["avg_confidence"] /= count if count > 0 else 1
  
  conn.close()
  
  return jsonify({
    "ok": True,
    "pose_statistics": dict(pose_stats),
    "total_poses_practiced": len(pose_stats),
    "total_sessions": len(all_rows)
  })


# ==================== Voice Feedback Routes ====================

@app.route('/api/voice/speak', methods=['POST'])
def api_voice_speak():
  """
  Generate voice feedback for pose guidance.
  Supports multiple TTS providers (Web Speech API on frontend, or backend TTS)
  """
  user = get_logged_in_user()
  if not user:
    return jsonify({"error": "Login required."}), 401
  
  data = request.get_json(silent=True) or {}
  text = str(data.get('text', '')).strip()
  provider = str(data.get('provider', 'web-speech')).strip().lower()
  
  if not text:
    return jsonify({"error": "text is required."}), 400
  
  if len(text) > 500:
    return jsonify({"error": "Text must be 500 characters or less."}), 400
  
  # Option 1: Use Web Speech API (client-side, no backend needed)
  if provider == 'web-speech':
    return jsonify({
      "ok": True,
      "provider": "web-speech",
      "text": text,
      "message": "Use Web Speech API on the client side"
    })
  
  # Option 2: Use Google Cloud Text-to-Speech (if API key configured)
  elif provider == 'google-tts':
    api_key = os.getenv("GOOGLE_TTS_API_KEY")
    if not api_key:
      return jsonify({"error": "Google TTS API key not configured."}), 500
    
    try:
      response = requests.post(
        f"https://texttospeech.googleapis.com/v1/text:synthesize?key={api_key}",
        json={
          "input": {"text": text},
          "voice": {
            "languageCode": "en-US",
            "name": "en-US-Neural2-C"
          },
          "audioConfig": {"audioEncoding": "MP3"}
        },
        timeout=10
      )
      
      if response.status_code != 200:
        return jsonify({"error": "Google TTS failed"}), 502
      
      data = response.json()
      audio_content = data.get('audioContent', '')
      return jsonify({
        "ok": True,
        "provider": "google-tts",
        "audio_content": audio_content
      })
    except Exception as e:
      return jsonify({"error": f"Google TTS error: {e}"}), 502
  
  # Option 3: Use ElevenLabs (if API key configured)
  elif provider == 'elevenlabs':
    api_key = os.getenv("ELEVENLABS_API_KEY")
    if not api_key:
      return jsonify({"error": "ElevenLabs API key not configured."}), 500
    
    try:
      voice_id = "21m00Tcm4TlvDq8ikWAM"  # Rachel voice (humanoid, female)
      
      response = requests.post(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
        headers={"xi-api-key": api_key},
        json={
          "text": text,
          "model_id": "eleven_monolingual_v1",
          "voice_settings": {
            "stability": 0.5,
            "similarity_boost": 0.75
          }
        },
        timeout=15
      )
      
      if response.status_code != 200:
        return jsonify({"error": f"ElevenLabs failed: {response.text}"}), 502
      
      # Return audio as base64
      import base64
      audio_base64 = base64.b64encode(response.content).decode('utf-8')
      return jsonify({
        "ok": True,
        "provider": "elevenlabs",
        "audio_base64": audio_base64,
        "content_type": "audio/mpeg"
      })
    except Exception as e:
      return jsonify({"error": f"ElevenLabs error: {e}"}), 502
  
  else:
    return jsonify({"error": f"Unknown provider: {provider}"}), 400


@app.route('/api/voice/pose-feedback', methods=['POST'])
def api_voice_pose_feedback():
  """
  Generate voice feedback for the detected pose with real-time suggestions
  Combines pose detection with voice output
  """
  user = get_logged_in_user()
  if not user:
    return jsonify({"error": "Login required."}), 401
  
  data = request.get_json(silent=True) or {}
  pose_name = str(data.get('pose_name', '')).strip()
  confidence = float(data.get('confidence', 0))
  feedback_text = str(data.get('feedback_text', '')).strip()
  provider = str(data.get('provider', 'web-speech')).strip().lower()
  
  if not pose_name or not feedback_text:
    return jsonify({"error": "pose_name and feedback_text are required."}), 400
  
  # Build detailed voice feedback
  voice_feedback = f"{pose_name}. {feedback_text}"
  
  if confidence > 0:
    confidence_pct = int(confidence * 100)
    if confidence_pct >= 80:
      voice_feedback += " You're doing great!"
    elif confidence_pct >= 60:
      voice_feedback += " Good effort. Keep adjusting."
    else:
      voice_feedback += " Keep practicing the alignment."
  
  # Get pose info for additional tips
  pose_info = PoseClassifier.get_pose_info(pose_name)
  if pose_info:
    voice_feedback += f" {pose_info['benefits']}"
  
  # Call the speak endpoint
  return api_voice_speak_internal(voice_feedback, provider)


def api_voice_speak_internal(text, provider='web-speech'):
  """Internal helper for voice synthesis"""
  if provider == 'web-speech':
    return jsonify({
      "ok": True,
      "provider": "web-speech",
      "text": text,
      "use_web_speech_api": True
    })
  
  elif provider == 'google-tts':
    api_key = os.getenv("GOOGLE_TTS_API_KEY")
    if not api_key:
      return jsonify({
        "ok": True,
        "provider": "web-speech",
        "text": text,
        "fallback": True,
        "message": "Falling back to Web Speech API"
      })
    
    try:
      response = requests.post(
        f"https://texttospeech.googleapis.com/v1/text:synthesize?key={api_key}",
        json={
          "input": {"text": text},
          "voice": {
            "languageCode": "en-US",
            "name": "en-US-Neural2-C"
          },
          "audioConfig": {"audioEncoding": "MP3"}
        },
        timeout=10
      )
      
      if response.status_code == 200:
        data = response.json()
        audio_content = data.get('audioContent', '')
        return jsonify({
          "ok": True,
          "provider": "google-tts",
          "audio_content": audio_content
        })
    except:
      pass
  
  elif provider == 'elevenlabs':
    api_key = os.getenv("ELEVENLABS_API_KEY")
    if not api_key:
      return jsonify({
        "ok": True,
        "provider": "web-speech",
        "text": text,
        "fallback": True,
        "message": "Falling back to Web Speech API"
      })
    
    try:
      voice_id = "21m00Tcm4TlvDq8ikWAM"  # Rachel voice
      response = requests.post(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
        headers={"xi-api-key": api_key},
        json={
          "text": text,
          "model_id": "eleven_monolingual_v1",
          "voice_settings": {
            "stability": 0.5,
            "similarity_boost": 0.75
          }
        },
        timeout=15
      )
      
      if response.status_code == 200:
        import base64
        audio_base64 = base64.b64encode(response.content).decode('utf-8')
        return jsonify({
          "ok": True,
          "provider": "elevenlabs",
          "audio_base64": audio_base64,
          "content_type": "audio/mpeg"
        })
    except:
      pass
  
  # Fallback to web speech
  return jsonify({
    "ok": True,
    "provider": "web-speech",
    "text": text,
    "fallback": True
  })


# ==================== Enhanced Pose Coaching Features ====================

@app.route('/api/poses/guidance', methods=['GET'])
def api_pose_guidance():
  """Get detailed guidance for a specific pose with voice suggestions"""
  pose_name = request.args.get('pose_name', '').strip()
  if not pose_name:
    return jsonify({"error": "pose_name is required."}), 400
  
  info = PoseClassifier.get_pose_info(pose_name)
  if not info:
    return jsonify({"error": f"Pose '{pose_name}' not found."}), 404
  
  # Create voice guidance text
  voice_guidance = f"Entering {pose_name}. {info['description']}. Benefits: {info['benefits']}. Hold for {info['duration']}."
  
  return jsonify({
    "ok": True,
    "pose_name": pose_name,
    "info": info,
    "voice_guidance": voice_guidance,
    "next_action": "Start the pose and follow the guidance."
  })


@app.route('/api/poses/next-suggestion', methods=['GET'])
def api_next_pose_suggestion():
  """Get next recommended pose based on current progress"""
  user = get_logged_in_user()
  
  current_pose = request.args.get('current_pose', '').strip()
  
  if not current_pose:
    # Suggest a beginner pose
    all_poses = PoseClassifier.get_all_poses()
    suggestions = all_poses['beginner'][:3]
  else:
    suggestions = PoseClassifier.get_pose_progression(current_pose)
  
  # Get details for suggestions
  suggestions_data = []
  for pose_name in suggestions:
    info = PoseClassifier.get_pose_info(pose_name)
    if info:
      suggestions_data.append({
        "pose_name": pose_name,
        "difficulty": info.get('difficulty', 'Unknown'),
        "description": info.get('description', ''),
        "duration": info.get('duration', '')
      })
  
  voice_suggestion = ""
  if suggestions_data:
    first = suggestions_data[0]
    voice_suggestion = f"Next, try {first['pose_name']}. {first['description']}"
  
  return jsonify({
    "ok": True,
    "current_pose": current_pose,
    "suggestions": suggestions_data,
    "voice_suggestion": voice_suggestion
  })


@app.route('/api/poses/practice-session', methods=['GET'])
def api_practice_session_details():
  """Get current practice session details with voice feedback"""
  user = get_logged_in_user()
  
  global pose_session
  
  session_info = {
    "current_pose": pose_session.get('current_pose', 'Unknown'),
    "confidence": pose_session.get('current_confidence', 0),
    "feedback": pose_session.get('feedback', ''),
    "total_duration": pose_session.get('total_duration', 0),
    "poses_completed": len(pose_session.get('poses_completed', []))
  }
  
  # Build voice feedback
  voice_feedback = ""
  current_pose = session_info['current_pose']
  confidence = session_info['confidence']
  
  if current_pose != 'Unknown':
    voice_feedback = f"Current pose: {current_pose}. "
    if confidence >= 0.8:
      voice_feedback += "Great alignment! Keep it steady."
    elif confidence >= 0.6:
      voice_feedback += "Good effort. Continue adjusting."
    else:
      voice_feedback += "Keep practicing the alignment."
  else:
    voice_feedback = "Ready to start. Choose a pose and I'll guide you."
  
  session_info['voice_feedback'] = voice_feedback
  
  return jsonify({
    "ok": True,
    "session": session_info,
    "voice_feedback": voice_feedback
  })


@app.route('/api/poses/end-session', methods=['POST'])
def api_end_practice_session():
  """End practice session and provide summary with voice feedback"""
  user = get_logged_in_user()
  
  global pose_session
  
  total_duration = pose_session.get('total_duration', 0)
  poses_count = len(pose_session.get('poses_completed', []))
  
  # Create session summary
  voice_summary = f"Session ended. You practiced {poses_count} poses for {int(total_duration)} seconds. Great work!"
  
  # Reset session
  pose_session = {
    'current_pose': 'Unknown',
    'current_confidence': 0,
    'feedback': '',
    'session_start': None,
    'poses_completed': [],
    'total_duration': 0
  }
  
  return jsonify({
    "ok": True,
    "summary": {
      "total_duration_seconds": total_duration,
      "poses_practiced": poses_count,
      "voice_summary": voice_summary
    }
  })


@app.route('/api/voice/guidance', methods=['POST'])
def api_voice_guidance():
  """Enhanced voice guidance for specific poses with real-time feedback"""
  user = get_logged_in_user()
  
  data = request.get_json(silent=True) or {}
  pose_name = str(data.get('pose_name', '')).strip()
  stage = str(data.get('stage', 'start')).strip()  # start, hold, end
  provider = str(data.get('provider', 'web-speech')).strip().lower()
  
  if not pose_name:
    return jsonify({"error": "pose_name is required."}), 400
  
  pose_info = PoseClassifier.get_pose_info(pose_name)
  if not pose_info:
    return jsonify({"error": f"Pose '{pose_name}' not found."}), 404
  
  # Generate stage-specific guidance
  if stage == 'start':
    voice_text = f"Let's begin {pose_name}. {pose_info['description']}."
  elif stage == 'hold':
    voice_text = f"Excellent form. Hold this pose for {pose_info['duration']}. {pose_info['benefits']}"
  elif stage == 'end':
    voice_text = f"Great work on {pose_name}. Slowly release the pose and breathe deeply."
  else:
    voice_text = pose_info['description']
  
  # Use the voice speak endpoint
  return api_voice_speak_internal(voice_text, provider)


# ==================== End Pose Detection and Yoga Coach Routes ====================


init_db()


if __name__ == "__main__":
  app.run(debug=True, port=5001)
