"""Stand-in for Sarvam so the game can be played without a key.

It only spots keywords. Its replies are also the fallback when the model's fail.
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
    "lower": ("ஹ்ம்ம், சரி, உங்களுக்காக {price} rupees.", "Hmm, sari, ungalukkaaga {price} rupees.", "Hmm, all right, for you {price} rupees."),
    "same": ("இல்ல இல்ல, {price} rupees தான்.", "Illa illa, {price} rupees dhaan.", "No no, it is {price} rupees."),
    "lowest": ("ஐயோ, {price} rupees தான் கடைசி விலை!", "Ayyo, {price} rupees dhaan kadaisi vilai!", "Oh no, {price} rupees is the last price!"),
    "repeated": ("அதையே சொல்றீங்க! {price} rupees தான்.", "Adhaiye solreenga! {price} rupees dhaan.", "You are saying the same thing! It is {price} rupees."),
    "unclear": ("என்ன? புரியல. {price} rupees.", "Enna? Puriyala. {price} rupees.", "What? I did not understand. {price} rupees."),
    "rude": ("ஐயோ! இப்படியா பேசுவீங்க? {price} rupees!", "Ayyo! Ippadiya pesuveenga? {price} rupees!", "Oh! Is that how you talk? {price} rupees!"),
    "deal": ("சரி, deal! {price} rupees. நன்றி!", "Sari, deal! {price} rupees. Nandri!", "All right, deal! {price} rupees. Thank you!"),
}
OPENING = ("வாங்க வாங்க! {price} rupees. Best quality!", "Vaanga vaanga! {price} rupees. Best quality!", "Come, come! {price} rupees. Best quality!")


def rate(line, game=None):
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


def reply(outcome, game, market=None):
    return fill(REPLIES[outcome], game.price)


def fill(line, price):
    return dict(zip(("tamil", "say", "meaning"), (text.format(price=price) for text in line)))


def finish(reply, market):
    return {**reply, "audio": None}
