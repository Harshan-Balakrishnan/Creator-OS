from typing import Literal

SUPPORTED_LANGUAGE_CODES = (
    "en", "si", "ta", "es", "fr", "de", "pt", "ar", "hi", "zh", "ja",
    "ko", "ru", "id", "tr", "sw", "bn", "ur", "it", "nl", "vi", "th",
)

LanguageCode = Literal[
    "en", "si", "ta", "es", "fr", "de", "pt", "ar", "hi", "zh", "ja",
    "ko", "ru", "id", "tr", "sw", "bn", "ur", "it", "nl", "vi", "th",
]

LANGUAGE_NAMES = {
    "en": "English",
    "si": "Sinhala written in Sinhala script",
    "ta": "Tamil written in Tamil script",
    "es": "Spanish",
    "fr": "French",
    "de": "German",
    "pt": "Portuguese",
    "ar": "Arabic written right-to-left in Arabic script",
    "hi": "Hindi written in Devanagari",
    "zh": "Chinese; use the script and vocabulary appropriate to the intended audience",
    "ja": "Japanese",
    "ko": "Korean",
    "ru": "Russian written in Cyrillic",
    "id": "Indonesian",
    "tr": "Turkish",
    "sw": "Swahili",
    "bn": "Bengali written in Bengali script",
    "ur": "Urdu written right-to-left in Urdu script",
    "it": "Italian",
    "nl": "Dutch",
    "vi": "Vietnamese",
    "th": "Thai",
}
