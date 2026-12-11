from functools import lru_cache
from lingua import LanguageDetectorBuilder


@lru_cache(maxsize=1)
def get_detector():
    return LanguageDetectorBuilder.from_all_languages().build()


def detect_user_language(text: str) -> str:
    detected = get_detector().detect_language_of(text)

    if detected is None:
        return "undetermined"

    language_names = {
        "BASQUE": "Basque (Euskara Batua)",
        "SPANISH": "Spanish",
        "ENGLISH": "English",
    }

    return language_names.get(
        detected.name,
        detected.name.replace("_", " ").title()
    )