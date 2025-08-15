import os
from dotenv import load_dotenv

load_dotenv()

def get_list_env(var_name: str):
    value = os.getenv(var_name, "")
    return [item.strip() for item in value.split(",") if item.strip()]

ALLOWED_ORIGINS = get_list_env("ALLOWED_ORIGINS")
