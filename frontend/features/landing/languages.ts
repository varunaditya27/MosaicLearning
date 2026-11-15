/** The same short lecture on photosynthesis, written by the content engine in each language (2026-11-15). Words are the engine's own. */
export type Language = { code: "hi" | "kn" | "te" | "ta"; native: string; english: string; title: string; heading: string; line: string };

export const LANGUAGES: Language[] = [
  {
    "code": "hi",
    "native": "हिन्दी",
    "english": "Hindi",
    "title": "पौधे अपना भोजन कैसे बनाते हैं",
    "heading": "प्रकाश संश्लेषण क्या है",
    "line": "यह वह प्रक्रिया है जिसके द्वारा पौधे अपना भोजन बनाते हैं।"
  },
  {
    "code": "kn",
    "native": "ಕನ್ನಡ",
    "english": "Kannada",
    "title": "ಸಸ್ಯಗಳು ಆಹಾರ ತಯಾರಿಸುವ ವಿಧಾನ",
    "heading": "ಸಸ್ಯಗಳ ಆಹಾರ ತಯಾರಿಕೆ",
    "line": "ಸಸ್ಯಗಳು ತಮ್ಮ ಆಹಾರವನ್ನು ತಾವೇ ತಯಾರಿಸಿಕೊಳ್ಳುತ್ತವೆ."
  },
  {
    "code": "te",
    "native": "తెలుగు",
    "english": "Telugu",
    "title": "మొక్కలలో ఆహార తయారీ",
    "heading": "కిరణజన్య సంయోగక్రియ (Photosynthesis)",
    "line": "మొక్కలు తమ ఆహారాన్ని తాము తయారు చేసుకునే ప్రక్రియను కిరణజన్య సంయోగక్రియ అంటారు."
  },
  {
    "code": "ta",
    "native": "தமிழ்",
    "english": "Tamil",
    "title": "தாவரங்கள் எவ்வாறு உணவு தயாரிக்கின்றன",
    "heading": "ஒளிச்சேர்க்கை அறிமுகம்",
    "line": "தாவரங்கள் தமது உணவை எவ்வாறு தயாரிக்கின்றன என்பதைப் பற்றி நாம் கற்கிறோம்."
  }
];
