from app.retrieval.translate import script_of


def test_the_script_names_the_language():
    assert script_of("पौधे अपना भोजन कैसे बनाते हैं?") == "hin_Deva"
    assert script_of("ಸಸ್ಯಗಳು ಆಹಾರವನ್ನು ಹೇಗೆ ತಯಾರಿಸುತ್ತವೆ?") == "kan_Knda"
    assert script_of("మొక్కలు ఆహారాన్ని ఎలా తయారు చేసుకుంటాయి?") == "tel_Telu"
    assert script_of("தாவரங்கள் உணவை எப்படி தயாரிக்கின்றன?") == "tam_Taml"


def test_english_and_mostly_english_text_is_left_alone():
    assert script_of("How do plants make food?") is None
    assert script_of("What is the pH of नींबू juice in the lab experiment today?") is None
    assert script_of("12345 ?!") is None
