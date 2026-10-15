"""Localised templates for the deterministic report and history summaries."""

REPORT_HEAD = {
    "en": "This report lists {total} tests:",
    "hi": "इस रिपोर्ट में {total} जाँचें हैं:",
    "mr": "या अहवालात {total} चाचण्या आहेत:",
}

# Count phrases, keyed by status name used in summary_service.
COUNT_PHRASE = {
    "en": {
        "within": "{n} within the reference range",
        "above": "{n} above the reference range",
        "below": "{n} below the reference range",
        "unknown": "{n} without a usable reference range",
    },
    "hi": {
        "within": "{n} संदर्भ सीमा के भीतर",
        "above": "{n} संदर्भ सीमा से ऊपर",
        "below": "{n} संदर्भ सीमा से नीचे",
        "unknown": "{n} की उपयोगी संदर्भ सीमा नहीं",
    },
    "mr": {
        "within": "{n} संदर्भ श्रेणीच्या आत",
        "above": "{n} संदर्भ श्रेणीपेक्षा जास्त",
        "below": "{n} संदर्भ श्रेणीपेक्षा कमी",
        "unknown": "{n} साठी उपयुक्त संदर्भ श्रेणी नाही",
    },
}

FLAGGED = {
    "en": "Outside the reference range: {items}.",
    "hi": "संदर्भ सीमा से बाहर: {items}।",
    "mr": "संदर्भ श्रेणीबाहेर: {items}.",
}

DIRECTION = {
    "en": {"above": "above", "below": "below"},
    "hi": {"above": "ऊपर", "below": "नीचे"},
    "mr": {"above": "जास्त", "below": "कमी"},
}

ALL_WITHIN = {
    "en": "Every test that has a reference range is within it.",
    "hi": "संदर्भ सीमा वाली सभी जाँचें उसके भीतर हैं।",
    "mr": "संदर्भ श्रेणी असलेल्या सर्व चाचण्या तिच्या आत आहेत.",
}

NO_REPORTS = {
    "en": "No confirmed reports saved yet.",
    "hi": "अभी तक कोई पुष्टि की गई रिपोर्ट सहेजी नहीं गई है।",
    "mr": "अजून कोणताही खात्री केलेला अहवाल जतन केलेला नाही.",
}

OVERVIEW_HEAD = {
    "en": "Saved reports: {n} (confirmed: {v}), from {first} to {last}.",
    "hi": "सहेजी गई रिपोर्ट: {n} (पुष्टि की गई: {v}), {first} से {last} तक।",
    "mr": "जतन केलेले अहवाल: {n} (खात्री केलेले: {v}), {first} ते {last}.",
}

OVERVIEW_LATEST = {
    "en": "Latest report ({date}): {out} of {total} tests are outside the reference range.",
    "hi": "नवीनतम रिपोर्ट ({date}): {total} में से {out} जाँचें संदर्भ सीमा से बाहर हैं।",
    "mr": "सर्वात नवीन अहवाल ({date}): {total} पैकी {out} चाचण्या संदर्भ श्रेणीबाहेर आहेत.",
}

OVERVIEW_CHANGE = {
    "en": "Compared with the previous reading: {up} higher, {down} lower, {same} unchanged.",
    "hi": "पिछली रीडिंग की तुलना में: {up} अधिक, {down} कम, {same} अपरिवर्तित।",
    "mr": "मागील नोंदीच्या तुलनेत: {up} जास्त, {down} कमी, {same} तसेच.",
}

DATED_LINE = {
    "en": "{date}: {line}",
    "hi": "{date}: {line}",
    "mr": "{date}: {line}",
}
