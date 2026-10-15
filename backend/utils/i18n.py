"""Localised fixed strings used by the backend (status phrases, disclaimers, fallbacks)."""

from backend.services import range_service as rs

LANGUAGE_NAMES = {"en": "English", "hi": "Hindi (हिंदी)", "mr": "Marathi (मराठी)"}

STATUS = {
    "en": {
        rs.WITHIN: "within the reference range provided in the report",
        rs.ABOVE: "above the reference range shown in the report",
        rs.BELOW: "below the reference range shown in the report",
        rs.UNKNOWN: "not comparable, because the report gives no usable reference range",
    },
    "hi": {
        rs.WITHIN: "रिपोर्ट में दी गई संदर्भ सीमा के भीतर",
        rs.ABOVE: "रिपोर्ट में दिखाई गई संदर्भ सीमा से ऊपर",
        rs.BELOW: "रिपोर्ट में दिखाई गई संदर्भ सीमा से नीचे",
        rs.UNKNOWN: "तुलना संभव नहीं, क्योंकि रिपोर्ट में उपयोगी संदर्भ सीमा नहीं दी गई है",
    },
    "mr": {
        rs.WITHIN: "अहवालात दिलेल्या संदर्भ श्रेणीच्या आत",
        rs.ABOVE: "अहवालात दाखवलेल्या संदर्भ श्रेणीपेक्षा जास्त",
        rs.BELOW: "अहवालात दाखवलेल्या संदर्भ श्रेणीपेक्षा कमी",
        rs.UNKNOWN: "तुलना शक्य नाही, कारण अहवालात उपयुक्त संदर्भ श्रेणी दिलेली नाही",
    },
}

DISCLAIMER = {
    "en": "This is educational information only, not a medical diagnosis. "
    "Please consult a qualified healthcare professional about your report.",
    "hi": "यह केवल शैक्षणिक जानकारी है, चिकित्सकीय निदान नहीं। "
    "कृपया अपनी रिपोर्ट के बारे में किसी योग्य स्वास्थ्य विशेषज्ञ से परामर्श करें।",
    "mr": "ही केवळ शैक्षणिक माहिती आहे, वैद्यकीय निदान नाही. "
    "कृपया आपल्या अहवालाबद्दल पात्र आरोग्य तज्ञांचा सल्ला घ्या.",
}

NOT_IN_REPORT = {
    "en": "This information is not provided in your report.",
    "hi": "यह जानकारी आपकी रिपोर्ट में उपलब्ध नहीं है।",
    "mr": "ही माहिती तुमच्या अहवालात उपलब्ध नाही.",
}

VERIFY_FIRST = {
    "en": "Please confirm the values read from your document first.",
    "hi": "कृपया पहले अपने दस्तावेज़ से पढ़े गए मानों की पुष्टि करें।",
    "mr": "कृपया आधी तुमच्या दस्तऐवजातून वाचलेल्या मूल्यांची खात्री करा.",
}

SUMMARY_INTRO = {
    "en": "Here is a simple summary of the values listed in your report:",
    "hi": "आपकी रिपोर्ट में दिए गए मानों का सरल सारांश:",
    "mr": "तुमच्या अहवालातील मूल्यांचा सोपा सारांश:",
}

VALUE_LINE = {
    "en": "{test}: your report lists {value}{unit}, which is {status}{rng}.",
    "hi": "{test}: आपकी रिपोर्ट में {value}{unit} दिया है, जो {status} है{rng}।",
    "mr": "{test}: तुमच्या अहवालात {value}{unit} दिले आहे, जे {status} आहे{rng}.",
}

RANGE_SUFFIX = {
    "en": " ({range})",
    "hi": " ({range})",
    "mr": " ({range})",
}
