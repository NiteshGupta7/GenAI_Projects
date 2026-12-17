from __future__ import annotations

import os

PROMOTER_MIN = 9
PROMOTER_MAX = 10
PASSIVE_MIN = 7
PASSIVE_MAX = 8
DETRACTOR_MIN = 0
DETRACTOR_MAX = 6

CHURN_RATES = {
    "promoter": 0.03,
    "passive": 0.10,
    "detractor": 0.25,
}

THEME_KEYWORDS = {
    "otp_login_issues": ["otp", "login", "password", "signin", "auth", "unable to log in"],
    "app_performance": ["slow", "crash", "freeze", "lag", "loading", "timeout", "hang"],
    "customer_service": ["call centre", "customer care", "support", "agent", "service", "waiting time"],
    "fees_and_charges": ["fee", "charges", "pricing", "advisory", "cost", "charged"],
    "mobile_banking": ["upi", "mobile app", "app", "wallet", "payment", "recharge"],
}

MODEL_NAME = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
LANGSMITH_DEFAULT_PROJECT = os.getenv("LANGSMITH_PROJECT", "Scaler_Project_1")
MAX_CALLBACKS = 10
