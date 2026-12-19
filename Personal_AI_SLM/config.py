
from pathlib import Path


MODEL_ID = "Qwen/Qwen2.5-1.5B-Instruct"

BASE_DIR = Path(__file__).resolve().parent

MODEL_DIR = BASE_DIR / "model"

PROFILE_PATH = BASE_DIR / "profile.json"

MAX_NEW_TOKENS = 200
