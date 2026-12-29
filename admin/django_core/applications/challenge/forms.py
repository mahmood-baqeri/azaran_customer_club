from pathlib import Path
from uuid import uuid4

from django import forms
from django.core.files.storage import default_storage

from .models import Challenge, WeeklyReward


class ChallengeForm(forms.ModelForm):
    class Meta:
        model = Challenge
        fields = ("weekday", "position", "game", "title", "description", "reward", "enabled")
        widgets = {"description": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *args, bank_plan=None, **kwargs):
        super().__init__(*args, **kwargs)
        if bank_plan is not None:
            self.instance.is_day_plan = False
            for name in ("weekday", "game"):
                self.initial[name] = getattr(bank_plan, name)
                self.fields[name].disabled = True
        self.fields["position"].required = False
        self.fields["position"].games = "quiz puzzle treasure"
        self.fields["position"].widget.attrs["data-challenge-games"] = "quiz puzzle treasure"
        self.fields["position"].help_text = "عدد کوچک‌تر زودتر نمایش داده می‌شود."
        config = self.instance.config or {}
        self.uploads = {}
        self.add_setting("question", forms.CharField(label="متن سؤال", max_length=400), "quiz", config.get("question"))
        self.add_setting("correct", forms.IntegerField(label="شماره گزینه درست (از ۱)", min_value=1, max_value=6), "quiz", config.get("correct", 0) + 1)
        for index in range(6):
            options = config.get("options", [])
            self.add_setting(f"option_{index}", forms.CharField(label=f"گزینه {index+1}", max_length=160), "quiz", options[index] if index < len(options) else None)
        self.add_setting("boxes", forms.IntegerField(label="تعداد جعبه", min_value=2, max_value=12), "box", config.get("boxes", 6))
        self.add_setting("tries", forms.IntegerField(label="تعداد فرصت‌ها", min_value=1, max_value=11), "treasure", config.get("tries", 3))
        self.add_setting("seconds", forms.IntegerField(label="زمان پازل (ثانیه)", min_value=10, max_value=300), "puzzle", config.get("seconds", 60))
        self.add_image("puzzle", "تصویر پازل", "puzzle", config.get("image"))
        prizes = config.get("prizes", [])
        tiles = config.get("tiles", [])
        for index in range(12):
            prize = prizes[index] if index < len(prizes) else {}
            tile = tiles[index] if index < len(tiles) else {}
            self.add_setting(f"points_{index}", forms.IntegerField(label=f"امتیاز جایزه {index+1}", min_value=0, max_value=1000), "wheel box", prize.get("points"))
            self.add_setting(f"weight_{index}", forms.IntegerField(label=f"وزن جایزه {index+1}", min_value=1, max_value=10000), "wheel box", prize.get("weight"))
            self.add_setting(f"label_{index}", forms.CharField(label=f"نام کارت {index+1}", max_length=80), "treasure", tile.get("label"))
            self.add_image(f"tile_{index}", f"تصویر کارت {index+1}", "treasure", tile.get("image"))
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-check-input" if isinstance(field.widget, forms.CheckboxInput) else "form-control"
        if self.is_bound:
            game = self.initial["game"] if bank_plan else self.data.get(self.add_prefix("game"))
            for name, field in self.fields.items():
                games = getattr(field, "games", None)
                if games and game not in games.split():
                    field.disabled = True
                    self.initial[name] = None

    def add_setting(self, name, field, games, initial=None):
        field.required = False
        field.games = games
        field.widget.attrs["data-challenge-games"] = games
        self.fields[name] = field
        self.initial[name] = initial

    def add_image(self, key, label, games, initial):
        self.add_setting(f"{key}_url", forms.CharField(label=f"نشانی {label}", max_length=500), games, initial)
        self.add_setting(f"{key}_upload", forms.ImageField(label=f"بارگذاری {label}"), games)

    def image(self, key, data):
        upload = data.get(f"{key}_upload")
        if upload:
            formats = {"PNG": ".png", "JPEG": ".jpg", "WEBP": ".webp"}
            if upload.size > 5 * 1024 * 1024 or upload.image.format not in formats:
                self.add_error(f"{key}_upload", "تصویر JPEG، PNG یا WebP با حجم حداکثر ۵ مگابایت انتخاب کنید.")
                return None
            name = f"challenge/{uuid4().hex}{formats[upload.image.format]}"
            url = default_storage.url(name)
            self.uploads[url] = (name, upload)
            return url
        return data.get(f"{key}_url")

    def clean(self):
        data = super().clean()
        if data.get("position") is None and "position" not in self.errors:
            data["position"] = self.instance.position
        game = data.get("game")
        config = {}
        if game in {"wheel", "box"}:
            config["prizes"] = [{"points": data.get(f"points_{i}"), "weight": data.get(f"weight_{i}")}
                                for i in range(12) if data.get(f"points_{i}") is not None or data.get(f"weight_{i}") is not None]
            if game == "wheel":
                if sum(p["weight"] or 0 for p in config["prizes"]) != 100:
                    self.add_error(None, "مجموع احتمال‌های گردونه باید ۱۰۰ درصد باشد.")
            if game == "box":
                config["boxes"] = data.get("boxes") or 6
        elif game == "quiz":
            slots = [data.get(f"option_{i}") for i in range(6)]
            choices = [value for value in slots if value]
            if len(choices) != len(set(choices)):
                self.add_error("question", "گزینه‌های سؤال باید متفاوت باشند.")
            if self.data.get("four_choices") and len(choices) != 4:
                self.add_error("question", "چهار گزینه برای سؤال وارد کنید.")
            correct = (data.get("correct") or 0) - 1
            config = {"question": data.get("question"), "options": [text for text in slots if text],
                      "correct": sum(bool(text) for text in slots[:correct]) if 0 <= correct < 6 and slots[correct] else -1}
        elif game == "puzzle":
            config = {"image": self.image("puzzle", data), "seconds": data.get("seconds") or 60}
        elif game == "treasure":
            config = {"tries": data.get("tries") or 3, "tiles": []}
            for i in range(12):
                image = self.image(f"tile_{i}", data)
                label = data.get(f"label_{i}")
                if label or image:
                    config["tiles"].append({"label": label, "image": image})
        if game == "treasure" and self.data.get("nine_tiles") and len(config["tiles"]) != 9:
            self.add_error(None, "برای این سری ۹ تصویر و نام محصول وارد کنید.")
        self.instance.config = config
        return data

    def save(self, commit=True):
        instance = super().save(commit=False)
        if commit:
            self.save_with_images(instance)
        return instance

    def save_with_images(self, instance):
        saved_names = []
        try:
            urls = {}
            for url, (name, upload) in self.uploads.items():
                saved_name = default_storage.save(name, upload)
                saved_names.append(saved_name)
                urls[url] = default_storage.url(saved_name)
            config = instance.config
            if config.get("image") in urls:
                config["image"] = urls[config["image"]]
            for tile in config.get("tiles", []):
                tile["image"] = urls.get(tile["image"], tile["image"])
            instance.save()
        except Exception:
            for name in saved_names:
                default_storage.delete(name)
            raise



class WeeklyRewardForm(forms.ModelForm):
    class Meta:
        model = WeeklyReward
        fields = ("points",)
        widgets = {"points": forms.NumberInput(attrs={"class": "form-control"})}
