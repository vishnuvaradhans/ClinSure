"""Conservative lexical adapter. Only explicit, isolated statements are matched.
Unsupported wording, uncertainty and conflicting mentions stay UNKNOWN. No LLM/advice.
"""
import os
import re
import unicodedata
from app.models.voice import Candidate

ALIASES = {
    "pain": "pain|painful|dard", "worsening_pain": "worsening pain|pain getting worse",
    "swelling": "swelling|swollen|sujan", "redness": "redness|red|laal",
    "spreading_redness": "spreading redness|redness spreading",
    "fever": "fever|bukhar", "bleeding": "bleeding|khoon",
    "discharge": "discharge|pus|fluid coming out", "numbness": "numbness|numb|loss of feeling",
    "recent_injury": "recent injury|injury|got hurt|chot",
    "worsening_over_time": "symptoms getting worse|symptoms are getting worse|getting worse overall",
}
# Narrow Tamil/Tanglish vocabulary, not general language understanding.
TAMIL_ALIASES = {
    "pain": "வலி|vali",
    "worsening_pain": "வலி அதிகரிக்கிறது|vali adhigarikkiradhu",
    "swelling": "வீக்கம்|veekkam|veekam",
    "redness": "சிவப்பு|sivappu",
    "spreading_redness": "சிவப்பு பரவுகிறது|sivappu paravugiradhu",
    "fever": "காய்ச்சல்|kaaichal|kaichal|kaaychal|kaichchal",
    "bleeding": "இரத்தப்போக்கு|ரத்தப்போக்கு|raththa pokku|ratha pokku",
    "discharge": "சீழ்|seezh|seezh vadigiradhu",
    "numbness": "உணர்வின்மை|மரத்துப்போதல்|unarvinmai|maraththu pogiradhu",
    "recent_injury": "சமீபத்திய காயம்|sameebathiya kaayam",
    "worsening_over_time": "அறிகுறிகள் மோசமாகின்றன|arigurigal mosamagindrana",
}
HINDI = dict(pain="दर्द", swelling="सूजन", redness="लालिमा", fever="बुखार",
             bleeding="खून|खून बह रहा", discharge="मवाद", numbness="सुन्नपन",
             recent_injury="चोट", worsening_pain="दर्द बढ़ रहा", spreading_redness="लालिमा फैल रही",
             worsening_over_time="लक्षण बढ़ रहे")
for key, words in HINDI.items():
    ALIASES[key] += "|" + words
for _key, _aliases in TAMIL_ALIASES.items():
    ALIASES[_key] += "|" + _aliases
TAMIL_NUMBERS = {"ஒரு": 1, "இரண்டு": 2, "மூன்று": 3, "நான்கு": 4, "ஐந்து": 5,
                 "oru": 1, "rendu": 2, "irandu": 2, "moonu": 3, "moondru": 3, "naalu": 4, "ainthu": 5}

NUMBERS = dict(zip("one two three four five six seven eight nine ten".split(), range(1,11)))

def extract(transcript):
    if os.getenv("SYMPTOM_EXTRACTION_MODE", "rules") != "rules":
        raise ValueError("EXTRACTION_UNAVAILABLE")
    values = {}
    # Keep conjunctions intact: splitting "no fever and swelling" would invent positive swelling.
    # Ambiguous compound clauses stay unknown; isolated statements retain their meaning.
    clauses = re.split(r"[.,;।!\n]", unicodedata.normalize("NFC", transcript).lower())
    duration_pattern = r"(?:for|since|around) (\d+|one|two|three|four|five|six|seven|eight|nine|ten) days?(?: ago)?"
    durations = []
    for clause in clauses:
        found = re.fullmatch(duration_pattern, clause.strip())
        if found:
            value = found[1]
            durations.append(int(value) if value.isdigit() else NUMBERS[value])
    for clause in clauses:
        found = re.fullmatch(r"(\d+|" + "|".join(TAMIL_NUMBERS) + r") (?:நாள்|நாட்கள்|naal|naatkal|natkal|naal ah|naala)", clause.strip())
        if found:
            value = found[1]
            durations.append(int(value) if value.isdigit() else TAMIL_NUMBERS[value])
    for clause in clauses:
        match = re.fullmatch(r"(\d+) (?:दिन|din)(?: से| se)?", clause.strip())
        if match:
            durations.append(int(match[1]))
    for key, aliases in ALIASES.items():
        mentions = []
        for clause in clauses:
            clause = clause.strip()
            if not re.search(rf"(?<!\w)(?:{aliases})(?!\w)", clause):
                continue
            positive = rf"(?:(?:i have|i have a|i am experiencing|i feel|मुझे|mujhe|there is|there's|the area is|it is|my wound is|the wound is) )?(?:{aliases})(?: (?:present|hai|है|हैं))?"
            negative = rf"(?:(?:i have no|i do not have|i don't have|no) (?:{aliases})|(?:(?:मुझे|mujhe) )?(?:{aliases}) (?:नहीं है|is absent|nahi hai|nahin hai))"
            tamil_positive = rf"(?:(?:எனக்கு|enakku|enaku) )?(?:{aliases})(?: (?:இருக்கிறது|இருக்கு|உள்ளது|irukku|irukkiradhu))?"
            tamil_negative = rf"(?:(?:எனக்கு|enakku|enaku) )?(?:{aliases}) (?:இல்லை|இல்ல|illa|illai|illaiye)"
            if re.fullmatch(negative, clause) or re.fullmatch(tamil_negative, clause): mentions.append(False)
            elif re.fullmatch(positive, clause) or re.fullmatch(tamil_positive, clause): mentions.append(True)
            else: mentions.append(None)
        values[key] = mentions[0] if mentions and all(m is mentions[0] for m in mentions) else None
    values["duration_days"] = durations[0] if durations and len(set(durations)) == 1 and durations[0] <= 36500 else None
    # Duration clauses attached to a symptom are intentionally left for human correction.
    return Candidate.model_validate(values)
