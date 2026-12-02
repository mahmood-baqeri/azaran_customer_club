from secrets import SystemRandom

from django.core.validators import URLValidator


random = SystemRandom()


def integer(value, low, high):
    return type(value) is int and low <= value <= high


def image_url(value):
    if not isinstance(value, str) or not value:
        raise ValueError("آدرس تصویر لازم است")
    if value.startswith("/") and not value.startswith("//") and "\\" not in value:
        return
    URLValidator(schemes=["https"])(value)


def validate_config(game, config):
    if not isinstance(config, dict):
        raise ValueError("تنظیمات باید یک شیء JSON باشد")
    if game in {"wheel", "box"}:
        prizes = config.get("prizes")
        if not isinstance(prizes, list) or not 2 <= len(prizes) <= 12 or not all(
            isinstance(p, dict) and integer(p.get("points"), 0, 1000)
            and integer(p.get("weight"), 1, 10000) for p in prizes
        ):
            raise ValueError("برای هر یک از ۲ تا ۱۲ جایزه، امتیاز و وزن را وارد کنید.")
        if game == "box" and not integer(config.get("boxes", 6), 2, 12):
            raise ValueError("تعداد جعبه باید بین ۲ و ۱۲ باشد")
    elif game == "quiz":
        options = config.get("options")
        question = config.get("question")
        if not isinstance(question, str) or not question.strip() or len(question) > 400:
            raise ValueError("متن سؤال لازم است")
        if not isinstance(options, list) or not 2 <= len(options) <= 6 or not all(
            isinstance(o, str) and o.strip() and len(o) <= 160 for o in options
        ) or not integer(config.get("correct"), 0, len(options) - 1):
            raise ValueError("۲ تا ۶ گزینه وارد کنید و شماره یکی از گزینه‌های تکمیل‌شده را به‌عنوان پاسخ درست انتخاب کنید.")
    elif game == "treasure":
        tiles = config.get("tiles")
        if not isinstance(tiles, list) or not 3 <= len(tiles) <= 12:
            raise ValueError("۳ تا ۱۲ تصویر محصول وارد کنید")
        for tile in tiles:
            if not isinstance(tile, dict) or not isinstance(tile.get("label"), str) or len(tile["label"]) > 80:
                raise ValueError("نام محصول لازم است")
            image_url(tile.get("image"))
        if not integer(config.get("tries", 3), 1, len(tiles) - 1):
            raise ValueError("تعداد فرصت‌ها باید کمتر از تعداد کارت‌ها باشد")
    elif game == "puzzle":
        image_url(config.get("image"))
        if not integer(config.get("seconds", 60), 10, 300):
            raise ValueError("زمان پازل باید بین ۱۰ تا ۳۰۰ ثانیه باشد")
    elif game != "attendance":
        raise ValueError("نوع بازی نامعتبر است")


def create_state(game, config):
    if game == "treasure":
        return {"target": random.randrange(len(config["tiles"])), "picks": []}
    if game == "box":
        count = config.get("boxes", 6)
        prizes = config["prizes"]
        return {"prizes": random.choices(prizes, weights=[p["weight"] for p in prizes], k=count)}
    if game == "puzzle":
        order = list(range(6))
        random.shuffle(order)
        if order == list(range(6)):
            order[0], order[1] = order[1], order[0]
        return {"order": order}
    return {}


def public_game(attempt):
    config = attempt.snapshot["config"]
    game = attempt.game
    if game == "wheel":
        return {"points": [p["points"] for p in config["prizes"]]}
    if game == "box":
        return {"boxes": config.get("boxes", 6)}
    if game == "quiz":
        return {"question": config["question"], "options": config["options"]}
    if game == "treasure":
        return {"tiles": [{"label": t["label"], "image": t["image"]} for t in config["tiles"]],
                "tries": config.get("tries", 3), "picks": attempt.state["picks"]}
    if game == "puzzle":
        return {"image": config["image"], "order": attempt.state["order"]}
    return {}


def play(attempt, value, now):
    game = attempt.game
    config = attempt.snapshot["config"]
    reward = attempt.snapshot["reward"]
    if game == "wheel":
        prizes = config["prizes"]
        index = random.choices(range(len(prizes)), weights=[p["weight"] for p in prizes])[0]
        return {"points": prizes[index]["points"], "segment": index}
    if game == "box" and integer(value, 0, len(attempt.state["prizes"]) - 1):
        return {"points": attempt.state["prizes"][value]["points"], "box": value}
    if game == "quiz" and integer(value, 0, len(config["options"]) - 1):
        correct = config["correct"]
        return {"points": reward if value == correct else 0, "correct": correct, "won": value == correct}
    if game == "treasure" and integer(value, 0, len(config["tiles"]) - 1):
        picks = attempt.state["picks"]
        if value in picks:
            return None
        picks.append(value)
        won = value == attempt.state["target"]
        if won or len(picks) == config.get("tries", 3):
            return {"points": reward if won else 0, "won": won}
        return None
    if game == "puzzle":
        if now >= attempt.deadline:
            return {"points": 0, "won": False}
        if isinstance(value, list) and len(value) == 6 and all(integer(v, 0, 5) for v in value) and len(set(value)) == 6:
            won = value == list(range(6))
            return {"points": reward if won else 0, "won": won}
    if game == "attendance":
        return {"points": reward, "won": True}
    raise ValueError("انتخاب نامعتبر است")
