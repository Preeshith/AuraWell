"""Dashboard analytics and personalized wellness suggestions service."""

from datetime import date, timedelta
from typing import Any, Dict, List
from sqlalchemy.orm import Session

from backend.models.models import (
    ActivityLog,
    FoodLog,
    HydrationLog,
    SleepLog,
    UserPreference,
    UserProfile,
)


ACTIVITY_MULTIPLIERS = {
    "sedentary": 1.2,
    "light": 1.375,
    "moderate": 1.55,
    "active": 1.725,
    "very_active": 1.9,
}


def compute_body_metrics(profile: UserProfile | None) -> Dict[str, Any]:
    """Compute BMI, Mifflin-St Jeor BMR, TDEE, and daily calorie target from profile metrics."""
    if not profile or not profile.weight_kg or not profile.height_cm or not profile.age:
        return {
            "metrics_configured": False,
            "bmi": None,
            "bmi_category": None,
            "bmr": None,
            "tdee": None,
            "daily_calorie_target": 2000,
        }

    weight = float(profile.weight_kg)
    height_cm = float(profile.height_cm)
    age = int(profile.age)
    height_m = height_cm / 100.0

    bmi = round(weight / (height_m * height_m), 1)
    if bmi < 18.5:
        bmi_cat = "Underweight"
    elif bmi < 25.0:
        bmi_cat = "Normal"
    elif bmi < 30.0:
        bmi_cat = "Overweight"
    else:
        bmi_cat = "Obesity"

    sex = (profile.sex or "").lower()
    if sex == "male":
        bmr = 10.0 * weight + 6.25 * height_cm - 5.0 * age + 5.0
    elif sex == "female":
        bmr = 10.0 * weight + 6.25 * height_cm - 5.0 * age - 161.0
    else:
        bmr = 10.0 * weight + 6.25 * height_cm - 5.0 * age - 78.0

    mult = ACTIVITY_MULTIPLIERS.get((profile.activity_level or "moderate").lower(), 1.55)
    tdee = bmr * mult

    daily_target = round(tdee)
    if profile.goal_weight_kg:
        diff_kg = float(profile.goal_weight_kg) - weight
        if diff_kg < -0.25:
            adjustment = 400.0
            if profile.target_date:
                days_left = max(14, (profile.target_date - date.today()).days)
                # 7700 kcal per kg, capped safely between 200 and 500 kcal/day
                adjustment = min(500.0, max(200.0, abs(diff_kg) * 7700.0 / days_left))
            daily_target = max(1200, round(tdee - adjustment))
        elif diff_kg > 0.25:
            daily_target = round(tdee + 300.0)

    return {
        "metrics_configured": True,
        "bmi": bmi,
        "bmi_category": bmi_cat,
        "bmr": round(bmr),
        "tdee": round(tdee),
        "daily_calorie_target": daily_target,
    }


def get_dashboard_analytics(db: Session, user_id: int) -> Dict[str, Any]:
    """Compute real-time dashboard metrics, 7-day trends, and personalized suggestions."""
    today = date.today()
    week_start = today - timedelta(days=6)
    days = [week_start + timedelta(days=i) for i in range(7)]
    day_labels = [d.strftime("%a %d") for d in days]

    profile = db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
    prefs = db.query(UserPreference).filter(UserPreference.user_id == user_id).first()

    hydration_goal = prefs.hydration_goal_ml if prefs else 2500
    sleep_goal = prefs.sleep_goal_hours if prefs else 8.0

    foods = (
        db.query(FoodLog)
        .filter(FoodLog.user_id == user_id, FoodLog.log_date >= week_start, FoodLog.log_date <= today)
        .all()
    )
    activities = (
        db.query(ActivityLog)
        .filter(ActivityLog.user_id == user_id, ActivityLog.log_date >= week_start, ActivityLog.log_date <= today)
        .all()
    )
    hydrations = (
        db.query(HydrationLog)
        .filter(HydrationLog.user_id == user_id, HydrationLog.log_date >= week_start, HydrationLog.log_date <= today)
        .all()
    )
    sleeps = (
        db.query(SleepLog)
        .filter(SleepLog.user_id == user_id, SleepLog.log_date >= week_start, SleepLog.log_date <= today)
        .all()
    )

    today_foods = [f for f in foods if f.log_date == today]
    today_activities = [a for a in activities if a.log_date == today]
    today_hydration_ml = sum(h.amount_ml for h in hydrations if h.log_date == today)
    today_sleep_logs = [s for s in sleeps if s.log_date == today]
    latest_sleep = today_sleep_logs[-1] if today_sleep_logs else (sleeps[-1] if sleeps else None)

    today_macros = {
        "protein_g": round(sum(f.protein_g for f in today_foods), 1),
        "carbs_g": round(sum(f.carbs_g for f in today_foods), 1),
        "fat_g": round(sum(f.fat_g for f in today_foods), 1),
        "fiber_g": round(sum(f.fiber_g for f in today_foods), 1),
        "calories_est": round(sum(f.calories_est for f in today_foods), 1),
    }

    metrics = compute_body_metrics(profile)
    cal_target = metrics["daily_calorie_target"]
    cal_eaten = round(today_macros["calories_est"])
    cal_remaining = max(0, cal_target - cal_eaten)
    cal_pct = min(100, round((cal_eaten / max(1, cal_target)) * 100))
    calorie_tracker = {
        "target": cal_target,
        "eaten": cal_eaten,
        "remaining": cal_remaining,
        "progress_pct": cal_pct,
    }

    # 7-day series
    activity_by_day = [sum(a.duration_minutes for a in activities if a.log_date == d) for d in days]
    hydration_by_day = [sum(h.amount_ml for h in hydrations if h.log_date == d) for d in days]
    sleep_by_day = [
        round(
            sum(s.duration_hours for s in sleeps if s.log_date == d)
            / max(1, len([s for s in sleeps if s.log_date == d])),
            2,
        )
        if any(s.log_date == d for s in sleeps)
        else 0.0
        for d in days
    ]
    meals_by_day = [len([f for f in foods if f.log_date == d]) for d in days]

    # Wellness consistency score (0-100) per day based on balanced habits (not calories/weight)
    wellness_trend = []
    for idx, d in enumerate(days):
        score = 0
        if meals_by_day[idx] >= 2:
            score += 35
        elif meals_by_day[idx] == 1:
            score += 20
        if hydration_by_day[idx] >= hydration_goal:
            score += 25
        elif hydration_by_day[idx] > 0:
            score += min(25, round(25 * hydration_by_day[idx] / hydration_goal))
        if activity_by_day[idx] >= 20:
            score += 20
        elif activity_by_day[idx] > 0:
            score += 10
        if sleep_by_day[idx] >= 7.0:
            score += 20
        elif sleep_by_day[idx] > 0:
            score += 10
        wellness_trend.append(min(100, score))

    suggestions = _build_wellness_suggestions(
        profile=profile,
        today_foods=today_foods,
        today_activities=today_activities,
        today_hydration_ml=today_hydration_ml,
        hydration_goal=hydration_goal,
        latest_sleep=latest_sleep,
        sleep_goal=sleep_goal,
    )

    daily_message = _build_daily_message(
        name=profile.name if profile else "there",
        today_meals=len(today_foods),
        today_activity_mins=sum(a.duration_minutes for a in today_activities),
        today_hydration_ml=today_hydration_ml,
        hydration_goal=hydration_goal,
    )

    return {
        "date": today.isoformat(),
        "daily_message": daily_message,
        "metrics": metrics,
        "calorie_tracker": calorie_tracker,
        "summary": {
            "today_meals_count": len(today_foods),
            "today_macros": today_macros,
            "today_activity_minutes": sum(a.duration_minutes for a in today_activities),
            "weekly_activity_minutes": sum(activity_by_day),
            "today_hydration_ml": today_hydration_ml,
            "hydration_goal_ml": hydration_goal,
            "latest_sleep_hours": latest_sleep.duration_hours if latest_sleep else 0.0,
            "latest_sleep_quality": latest_sleep.quality if latest_sleep else None,
            "sleep_goal_hours": sleep_goal,
            "today_wellness_score": wellness_trend[-1] if wellness_trend else 0,
        },
        "charts": {
            "labels": day_labels,
            "activity_minutes": activity_by_day,
            "hydration_ml": hydration_by_day,
            "sleep_hours": sleep_by_day,
            "meals_logged": meals_by_day,
            "wellness_trend": wellness_trend,
        },
        "suggestions": suggestions,
    }


def _build_daily_message(
    name: str,
    today_meals: int,
    today_activity_mins: int,
    today_hydration_ml: int,
    hydration_goal: int,
) -> str:
    if today_meals == 0 and today_activity_mins == 0 and today_hydration_ml == 0:
        return (
            f"Good day, {name}! Start small today—a glass of water and logging your first meal "
            "or a short walk will set a positive rhythm."
        )
    parts = [f"Great momentum today, {name}."]
    if today_activity_mins > 0:
        parts.append(f"You've logged {today_activity_mins} minutes of enjoyable movement.")
    if today_hydration_ml >= hydration_goal:
        parts.append("Your hydration goal is complete!")
    elif today_hydration_ml > 0:
        parts.append(f"You're at {today_hydration_ml} ml of your {hydration_goal} ml hydration goal.")
    return " ".join(parts)


def _build_wellness_suggestions(
    profile: UserProfile | None,
    today_foods: List[FoodLog],
    today_activities: List[ActivityLog],
    today_hydration_ml: int,
    hydration_goal: int,
    latest_sleep: SleepLog | None,
    sleep_goal: float,
) -> List[Dict[str, str]]:
    suggestions: List[Dict[str, str]] = []

    if today_hydration_ml < hydration_goal * 0.6:
        suggestions.append(
            {
                "category": "Hydration",
                "title": "Steady Hydration Reminder",
                "detail": f"You've logged {today_hydration_ml} ml so far toward your {hydration_goal} ml daily goal. Keeping a water bottle nearby or having buttermilk/chaas can help.",
            }
        )

    protein_total = sum(f.protein_g for f in today_foods)
    fiber_total = sum(f.fiber_g for f in today_foods)
    if today_foods and protein_total < 25:
        suggestions.append(
            {
                "category": "Balanced Nutrition",
                "title": "Pair Meals with Plant or Dairy Protein",
                "detail": "Adding dal, sambar, curd, paneer, or nuts alongside grains helps sustain steady energy throughout the day.",
            }
        )
    if today_foods and fiber_total < 10:
        suggestions.append(
            {
                "category": "Balanced Nutrition",
                "title": "Include Colourful Vegetables or Fruit",
                "detail": "A bowl of sabzi, fresh kachumber salad, or whole fruit adds natural fiber and micronutrients.",
            }
        )

    if not today_activities:
        fav = ""
        if profile and profile.favourite_activities:
            fav = f" such as {profile.favourite_activities[0]}"
        suggestions.append(
            {
                "category": "Movement",
                "title": "Enjoyable Movement Break",
                "detail": f"Even a 15–20 minute walk or an activity you enjoy{fav} can boost mood and energy.",
            }
        )

    if latest_sleep and latest_sleep.duration_hours < sleep_goal - 1.0:
        suggestions.append(
            {
                "category": "Rest & Recovery",
                "title": "Prioritize Wind-Down Time",
                "detail": f"Your last logged sleep was {latest_sleep.duration_hours} hrs (goal: {sleep_goal} hrs). A consistent wind-down routine supports recovery.",
            }
        )

    if not suggestions:
        suggestions.append(
            {
                "category": "Wellness Habit",
                "title": "Consistent Routine",
                "detail": "Your meals, hydration, and movement are well balanced today. Keep listening to your body and enjoying your routine.",
            }
        )

    return suggestions
