"""Natural search requests, independent of any AI model."""
import re
from voice import WAKE

GOOGLE = r"(?:google|गूगल|गुगल|गूगलवर|गुगलवर|गूगल पे|गूगल पर|गूगल वर|गुगल वर)"
SEARCH = r"(?:search|सर्च|सर्चिंग|शोध|खोज|सर्च करो|सर्च करा|सर्च कर|शोध घे|शोधून सांग|खोजो)"
NEG = r"(?:^|\s)(?:not|don't|never|नको|नाही|मत|नहीं)(?:\s|$)"

def clean(words):
    s = " ".join(re.sub(r"[,.!?।]+", " ", words.casefold()).split())
    s = re.sub(r"^" + WAKE + r"\s+", "", s)
    return re.sub(r"^(?:please|कृपया|प्लीज)\s+", "", s)

def search_intent(words):
    """None = not search, empty string = ask what to search."""
    s = clean(words)
    if re.search(NEG, s):
        return None
    if re.search(r"(?:^|\s)(?:youtube|यूट्यूब|युट्यूब|यूटूब)(?:\s|$)", s):
        # YouTube media parser handles explicit YouTube actions.
        return None
    if re.fullmatch(r"(?:search|सर्च|शोध|खोज|सर्च कर|सर्च करा|सर्च करो|google search|गूगल सर्च)", s):
        return ""
    patterns = (
        r"search\s+(?:on\s+google\s+(?:for\s+)?|google\s+for\s+|for\s+)?(.+?)(?:\s+on google)?",
        GOOGLE + r"\s+(?:वर\s+|पर\s+|पे\s+)?"+SEARCH+r"\s+(.+)",
        GOOGLE + r"\s+(?:वर\s+|पर\s+|पे\s+)?(.+?)\s+"+SEARCH+r"(?:\s+कर| करा| करो)?",
        SEARCH+r"\s+(.+)",
        r"(.+?)\s+(?:on google|गूगलवर|गुगलवर|गूगल वर|गूगल पर|गूगल पे)\s+"+SEARCH+r"(?:\s+कर| करा| करो)?",
        r"(.+?)\s+"+SEARCH+r"(?:\s+कर| करा| करो| kar| karo)?",
        r"google\s+(.+)",
    )
    for pattern in patterns:
        m = re.fullmatch(pattern, s)
        if m:
            q = re.sub(r"^(?:कर|करा|करो|kar|karo|for)\s+", "", m[1])
            q = re.sub(r"\s+(?:कर|करा|करो|kar|karo|please|प्लीज)$", "", q).strip()
            if q in ("कर", "करा", "करो", "kar", "karo"):
                return ""
            return q[:500]
    return None


# Google result categories. Use a fixed URL and the previous query, not screen coordinates.
CATEGORIES = {
    "images": ("image", "images", "इमेज", "इमेजेस", "इमेजिस", "फोटो", "चित्र", "तस्वीर"),
    "videos": ("video", "videos", "वीडियो", "व्हिडिओ", "विडिओ", "वीडियोज"),
    "news": ("news", "न्यूज", "न्यूज़", "बातम्या", "समाचार"),
    "shopping": ("shopping", "शॉपिंग"),
    "all": ("all", "all results", "ऑल", "सभी", "सर्व"),
}
FILTERS = {"images": "isch", "videos": "vid", "news": "nws", "shopping": "shop"}

def search_category(words):
    s = clean(words)
    for category, variants in CATEGORIES.items():
        target = "(?:" + "|".join(re.escape(v) for v in variants) + ")"
        tab = r"(?:tab|tabs|टॅब|टैब|टब|तब|टेब)"
        prefix = r"(?:go to|switch to|open|show|click|select|गो टू|गो टु|गो टु द|गो टू द|ओपन|शो|क्लिक|स्विच टू)"
        suffix = r"(?:open kar|ओपन कर|ओपन करो|उघड|उघडा|खोलो|खोल दो|दाखव|दिखाओ|वर जा|पर जाओ|में जाओ)"
        patterns = (
            prefix + r"\s+(?:the\s+)?" + target + r"(?:\s+" + tab + r")?",
            target + r"(?:\s+" + tab + r")?\s+" + suffix,
            target + r"\s+" + tab,
        )
        if any(re.fullmatch(pattern, s) for pattern in patterns):
            return category
    return None

def google_url(query, category="all"):
    from urllib.parse import urlencode
    params = {"q": query}
    if category in FILTERS:
        params["tbm"] = FILTERS[category]
    return "https://www.google.com/search?" + urlencode(params)
