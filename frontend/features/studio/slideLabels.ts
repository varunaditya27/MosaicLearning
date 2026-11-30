import { createContext, useContext } from "react";
import type { Language } from "@/lib/api/engine";

/** The words printed on every slide, in the deck's own language. Written by the developer; not yet checked by a native speaker. */
export const SLIDE_LABELS = {
  en: {
    "plain": "In plain words",
    "example": "Example",
    "check": "Check yourself",
    "show": "Show answer",
    "answer": "Answer",
    "watch": "Watch out",
    "question": "Today's question",
    "now": "You can now"
  },
  "hi": {
    "plain": "आसान शब्दों में",
    "example": "उदाहरण",
    "check": "खुद को परखें",
    "show": "उत्तर देखें",
    "answer": "उत्तर",
    "watch": "ध्यान दें",
    "question": "आज का प्रश्न",
    "now": "अब आप कर सकते हैं"
  },
  "kn": {
    "plain": "ಸರಳ ಪದಗಳಲ್ಲಿ",
    "example": "ಉದಾಹರಣೆ",
    "check": "ನಿಮ್ಮನ್ನು ಪರೀಕ್ಷಿಸಿ",
    "show": "ಉತ್ತರ ನೋಡಿ",
    "answer": "ಉತ್ತರ",
    "watch": "ಎಚ್ಚರಿಕೆ",
    "question": "ಇಂದಿನ ಪ್ರಶ್ನೆ",
    "now": "ಈಗ ನೀವು ಮಾಡಬಹುದು"
  },
  "te": {
    "plain": "సరళమైన మాటల్లో",
    "example": "ఉదాహరణ",
    "check": "మిమ్మల్ని మీరు పరీక్షించుకోండి",
    "show": "జవాబు చూడండి",
    "answer": "జవాబు",
    "watch": "జాగ్రత్త",
    "question": "నేటి ప్రశ్న",
    "now": "ఇప్పుడు మీరు చేయగలరు"
  },
  "ta": {
    "plain": "எளிய சொற்களில்",
    "example": "எடுத்துக்காட்டு",
    "check": "உங்களைச் சோதியுங்கள்",
    "show": "விடையைக் காட்டு",
    "answer": "விடை",
    "watch": "கவனிக்க",
    "question": "இன்றைய கேள்வி",
    "now": "இப்போது உங்களால் முடியும்"
  }
} satisfies Record<Language, Record<string, string>>;

export type SlideLabels = (typeof SLIDE_LABELS)["en"];
export const SlideLabelsContext = createContext<SlideLabels>(SLIDE_LABELS.en);
export const useSlideLabels = () => useContext(SlideLabelsContext);
