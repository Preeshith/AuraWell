"""Deterministic Mock AI provider for development, testing, and offline fallback."""

import re
from typing import Any, Dict, List, Optional

from backend.ai.providers.base_provider import AIResponse, BaseAIProvider
from backend.services.nutrition_service import NUTRITION_DB


WORD_NUMBERS = {
    "a": 1.0,
    "an": 1.0,
    "one": 1.0,
    "two": 2.0,
    "three": 3.0,
    "four": 4.0,
    "five": 5.0,
    "six": 6.0,
    "half": 0.5,
}


class MockAIProvider(BaseAIProvider):
    """Rule-based conversational mock provider that never requires an external API key."""

    provider_name = "mock"
    DEFAULT_MODEL = "aurawell-mock-v1"

    def __init__(self, model: str = ""):
        self.model = (model or "").strip() or self.DEFAULT_MODEL

    def is_configured(self) -> bool:
        return True

    async def generate(
        self,
        system_prompt: str,
        messages: List[Dict[str, str]],
        json_mode: bool = False,
    ) -> AIResponse:
        last_user = ""
        for msg in reversed(messages):
            if msg.get("role") == "user":
                last_user = msg.get("content", "").strip()
                break

        lower = last_user.lower()
        structured: Dict[str, Any] = {
            "reply": "",
            "food_logs": [],
            "activity_logs": [],
            "hydration_logs": [],
            "sleep_logs": [],
            "profile_updates": {},
            "onboarding_completed": False,
        }

        # 1. Medical safety guardrail
        medical_terms = ("diagnose", "diagnosis", "prescribe", "medication", "chest pain", "fever", "infection", "disease")
        if any(term in lower for term in medical_terms):
            structured["reply"] = (
                "I can share general nutrition and lifestyle information, but I cannot diagnose medical conditions "
                "or recommend medical treatments. Please consult a qualified healthcare professional for personalized medical advice."
            )
            return AIResponse(text=structured["reply"], provider=self.provider_name, model=self.model, structured_data=structured)

        # 2. Extract natural-language food logs
        meal_type = self._detect_meal_type(lower)
        food_items = self._extract_foods(lower, meal_type)
        if food_items:
            structured["food_logs"] = food_items

        # 3. Extract natural-language activity logs
        activity_items = self._extract_activities(lower)
        if activity_items:
            structured["activity_logs"] = activity_items

        # 4. Extract hydration
        hydration_items = self._extract_hydration(lower)
        if hydration_items:
            structured["hydration_logs"] = hydration_items

        # 5. Extract sleep
        sleep_items = self._extract_sleep(lower)
        if sleep_items:
            structured["sleep_logs"] = sleep_items

        # 6. Build natural conversational reply
        reply_parts: List[str] = []
        if food_items:
            names = ", ".join(f"{item['quantity']:g} {item['food_name']}" for item in food_items)
            reply_parts.append(
                f"I've added {names} to your {meal_type} food journal. "
                "The approximate nutrition details are calculated from our food database."
            )
        if activity_items:
            acts = ", ".join(f"{a['activity_name']} ({a['duration_minutes']} min)" for a in activity_items)
            reply_parts.append(f"I've logged your {acts} to your activity history. Great job staying active!")
        if hydration_items:
            total_ml = sum(h["amount_ml"] for h in hydration_items)
            reply_parts.append(f"Recorded {total_ml} ml of hydration for today.")
        if sleep_items:
            hrs = sleep_items[0]["duration_hours"]
            reply_parts.append(f"Logged {hrs} hours of sleep. Consistent rest supports daily energy.")

        if reply_parts:
            reply_parts.append("Would you like to log anything else or ask a nutrition question?")
            structured["reply"] = " ".join(reply_parts)
        elif "suggest" in lower or "meal" in lower or "breakfast" in lower or "lunch" in lower or "dinner" in lower:
            structured["reply"] = (
                "For a balanced meal, try pairing complex carbohydrates with protein and fiber—"
                "for example: 2 idlis with sambar, vegetable poha with curd, or 2 whole-wheat rotis with dal and mixed sabzi. "
                "Tell me what you'd like to eat and I can log it for you!"
            )
        elif "history" in lower or "summary" in lower or "progress" in lower:
            structured["reply"] = (
                "You can review your daily meals, movement minutes, hydration, and sleep trends right on your Dashboard "
                "and Progress tabs, or tell me what you ate or did today and I'll add it to your journal."
            )
        elif "onboarding" in system_prompt.lower() and ("routine" in lower or "prefer" in lower or "usually" in lower or "goal" in lower or len(messages) <= 2):
            structured["reply"] = (
                "Thanks for sharing! I've noted that for your wellness routine. "
                "You can now tell me anytime what you ate (e.g., 'I had two idlis and sambar for breakfast') "
                "or how you moved (e.g., 'I played badminton for 45 minutes')."
            )
            structured["onboarding_completed"] = True
        else:
            structured["reply"] = (
                "I'm here to help with your daily wellness! You can tell me what you ate "
                "(e.g., 'I had 2 rotis and dal for lunch'), log an activity ('I walked for 30 minutes'), "
                "track water or sleep, or ask for balanced meal ideas."
            )

        return AIResponse(
            text=structured["reply"],
            provider=self.provider_name,
            model=self.model,
            structured_data=structured,
        )

    def _detect_meal_type(self, text: str) -> str:
        for meal in ("breakfast", "lunch", "dinner", "snack", "beverage"):
            if meal in text:
                return meal
        if any(w in text for w in ("chai", "tea", "coffee", "buttermilk", "chaas", "lassi")):
            return "beverage"
        if any(w in text for w in ("almonds", "nuts", "fruit", "apple", "banana", "sandwich")):
            return "snack"
        return "lunch"

    def _extract_foods(self, text: str, meal_type: str) -> List[Dict[str, Any]]:
        # Avoid false positives on questions like "what should I eat for breakfast"
        if any(q in text for q in ("suggest", "what should", "recommend", "idea", "?")):
            return []

        found: List[Dict[str, Any]] = []
        seen_keys = set()
        for key, entry in NUTRITION_DB.items():
            for alias in sorted(entry.aliases, key=len, reverse=True):
                pattern = rf"(?:\b(\d+(?:\.\d+)?|{'|'.join(WORD_NUMBERS.keys())})\s+)?\b{re.escape(alias)}\b"
                match = re.search(pattern, text)
                if match and key not in seen_keys:
                    qty_raw = match.group(1)
                    qty = 1.0
                    if qty_raw:
                        qty = WORD_NUMBERS.get(qty_raw, 1.0) if qty_raw in WORD_NUMBERS else float(qty_raw)
                    seen_keys.add(key)
                    found.append(
                        {
                            "meal_type": meal_type,
                            "food_name": alias,
                            "matched_food_key": key,
                            "quantity": min(20.0, max(0.25, qty)),
                            "serving_unit": entry.default_unit,
                        }
                    )
                    break
        return found

    def _extract_activities(self, text: str) -> List[Dict[str, Any]]:
        activity_map = {
            "badminton": ("sports", "Badminton"),
            "cricket": ("sports", "Cricket"),
            "tennis": ("sports", "Tennis"),
            "football": ("sports", "Football"),
            "basketball": ("sports", "Basketball"),
            "swim": ("sports", "Swimming"),
            "walk": ("walking", "Walking"),
            "walked": ("walking", "Walking"),
            "run": ("running", "Running"),
            "ran": ("running", "Running"),
            "jog": ("running", "Jogging"),
            "cycl": ("cycling", "Cycling"),
            "bike": ("cycling", "Cycling"),
            "gym": ("gym", "Gym Workout"),
            "workout": ("gym", "Workout"),
            "yoga": ("other", "Yoga"),
        }
        duration_match = re.search(r"(\d+)\s*(?:min|mins|minutes|hr|hrs|hour|hours)\b", text)
        duration = 30
        if duration_match:
            val = int(duration_match.group(1))
            if "hr" in duration_match.group(0) or "hour" in duration_match.group(0):
                val *= 60
            duration = max(5, min(600, val))

        for keyword, (act_type, act_name) in activity_map.items():
            if keyword in text and (duration_match or any(v in text for v in ("played", "did", "went", "for "))):
                return [
                    {
                        "activity_type": act_type,
                        "activity_name": act_name,
                        "duration_minutes": duration,
                        "intensity": "vigorous" if act_type in ("running", "sports") else "moderate",
                    }
                ]
        return []

    def _extract_hydration(self, text: str) -> List[Dict[str, Any]]:
        ml_match = re.search(r"(\d+)\s*ml\b", text)
        if ml_match and any(w in text for w in ("water", "drank", "drink", "hydration")):
            return [{"amount_ml": max(50, min(3000, int(ml_match.group(1)))), "beverage_type": "water"}]
        glass_match = re.search(r"(\d+)\s*(?:glass|glasses)\s+(?:of\s+)?water", text)
        if glass_match:
            return [{"amount_ml": max(100, min(3000, int(glass_match.group(1)) * 250)), "beverage_type": "water"}]
        return []

    def _extract_sleep(self, text: str) -> List[Dict[str, Any]]:
        sleep_match = re.search(r"(?:slept|sleep)\s+(?:for\s+)?(\d+(?:\.\d+)?)\s*(?:hr|hrs|hour|hours)", text)
        if sleep_match:
            hrs = max(1.0, min(16.0, float(sleep_match.group(1))))
            return [{"duration_hours": hrs, "quality": "good" if hrs >= 7 else "fair"}]
        return []
