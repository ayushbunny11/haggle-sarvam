"""Stand-in for Sarvam so the game can be played without a key.

It only spots keywords. sarvam.py will replace rate() and reply().
"""

import re

from .game import Rating

TAMIL_SCRIPT = re.compile(r"[\u0b80-\u0bff]")
POLITE = {"anna", "akka", "please", "nandri", "vanakkam", "kudunga", "sollunga", "அண்ணா", "அக்கா", "நன்றி", "வணக்கம்", "குடுங்க", "சொல்லுங்க"}
TACTIC = {"adhigam", "kammiya", "korachu", "rendu", "adikkadi", "kadaisi", "expensive", "cheaper", "discount", "two", "often", "last", "அதிகம்", "கம்மியா", "குறைச்சு", "ரெண்டு", "அடிக்கடி", "கடைசி"}
TAMIL = {"anna", "akka", "nandri", "vanakkam", "konjam", "korachu", "kudunga", "vilai", "romba", "adhigam", "pakkathu", "kadaila", "kammiya", "irukku", "rendu", "vaanguren", "nalla", "sollunga", "naan", "adikkadi", "varuven", "kadaisi", "sari", "eduthukkuren"}
RUDE = {"stupid", "idiot", "cheat", "thief", "shut", "muttal", "முட்டாள்"}
ACCEPT = {"eduthukkuren", "எடுத்துக்குறேன்", "deal"}

REPLIES = {
    "lower": "Hmm, nalla pesureenga! Sari, ungalukkaaga {price} rupees.",
    "same": "Illa illa, {price} rupees dhaan. Try some Tamil, my friend!",
    "lowest": "Ayyo, {price} rupees is my last price! I cannot go lower.",
    "repeated": "You said that already! Still {price} rupees.",
    "unclear": "Enna? I did not follow. Now it is {price} rupees.",
    "rude": "Ayyo! Is that how you talk? {price} rupees now!",
    "deal": "Sari, deal! {price} rupees. Nandri!",
}


def rate(line):
    words = re.findall(r"[a-z]+|[\u0b80-\u0bff]+", line.casefold())
    found = set(words)
    tamil = sum(w in TAMIL or bool(TAMIL_SCRIPT.search(w)) for w in words)
    return Rating(
        politeness=1 if found & POLITE else 0.3,
        tactic=1 if found & TACTIC else 0.3,
        tamil=tamil / len(words) if words else 0,
        clear=len(words) >= 2 or bool(found & ACCEPT),
        rude=bool(found & RUDE),
        accepts=bool(found & ACCEPT),
    )


def reply(outcome, price):
    return REPLIES[outcome].format(price=price)
