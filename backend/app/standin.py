"""Stand-in for Sarvam so the game can be played without a key.

It only spots keywords. Its replies are also the fallback when the model's fail.
"""

import re

from .game import Rating

TAMIL_SCRIPT = re.compile(r"[\u0b80-\u0bff]")
POLITE = {"anna", "akka", "please", "nandri", "vanakkam", "kudunga", "sollunga", "அண்ணா", "அக்கா", "நன்றி", "வணக்கம்", "குடுங்க", "சொல்லுங்க"}
TACTIC = {"adhigam", "kammiya", "korachu", "rendu", "adikkadi", "kadaisi", "expensive", "cheaper", "discount", "two", "often", "last", "vera", "kammi", "அதிகம்", "கம்மியா", "கொறச்சு", "குறைச்சு", "வேற", "கம்மி", "ரெண்டு", "அடிக்கடி", "கடைசி"}
TAMIL = {"anna", "akka", "nandri", "vanakkam", "konjam", "korachu", "kudunga", "vilai", "romba", "adhigam", "pakkathu", "kadaila", "kammiya", "irukku", "rendu", "vaanguren", "nalla", "sollunga", "naan", "adikkadi", "varuven", "kadaisi", "vera", "paakuren", "evlo", "kammi", "pannuveenga", "ruba", "nooru", "sari", "eduthukkuren"}
RUDE = {"stupid", "idiot", "cheat", "thief", "shut", "muttal", "முட்டாள்"}
HELP = re.compile(r"how much( is|\b.*\banna|\?|$)|no tamil|tamil illa|don't (know|understand|speak)|english", re.IGNORECASE)
ACCEPT = {"eduthukkuren", "எடுத்துக்குறேன்", "deal"}

REPLIES = {
    "greeting": ("வாங்க வாங்க! நல்ல சரக்கு, {price} ரூபா!", "Vaanga vaanga! Nalla sarakku, {price} ruba!", "Come, come! Good stuff, {price} rupees!"),
    "lowball": ("என்னங்க இது? முடியாதுங்க! {price} ரூபா.", "Ennanga idhu? Mudiyadhunga! {price} ruba.", "What is this? Impossible! {price} rupees."),
    "lower": ("ஹ்ம்ம், சரி, உங்களுக்காக {price} ரூபா.", "Hmm, sari, ungalukkaaga {price} ruba.", "Hmm, all right, for you {price} rupees."),
    "same": ("இல்ல இல்ல, {price} ரூபா தான்.", "Illa illa, {price} ruba dhaan.", "No no, it is {price} rupees."),
    "lowest": ("ஐயோ, {price} ரூபா தான் கடைசி விலை!", "Ayyo, {price} ruba dhaan kadaisi vilai!", "Oh no, {price} rupees is the last price!"),
    "repeated": ("அதையே சொல்றீங்க! {price} ரூபா தான்.", "Adhaiye solreenga! {price} ruba dhaan.", "You are saying the same thing! It is {price} rupees."),
    "unclear": ("என்ன? புரியல. {price} ரூபா.", "Enna? Puriyala. {price} ruba.", "What? I did not understand. {price} rupees."),
    "help": ("கவலை வேண்டாம்ங்க! {price} ரூபா. தமிழ்ல பேசுங்க!", "Kavalai vendaamnga! {price} ruba. Tamizhla pesunga!", "Don't worry! {price} rupees. Try it in Tamil!"),
    "rude": ("ஐயோ! இப்படியா பேசுவீங்க? {price} ரூபா!", "Ayyo! Ippadiya pesuveenga? {price} ruba!", "Oh! Is that how you talk? {price} rupees!"),
    "deal": ("சரிங்க, முடிஞ்சது! {price} ரூபா. நன்றி!", "Saringa, mudinjadhu! {price} ruba. Nandri!", "All right, deal! {price} rupees. Thank you!"),
}


def judge(line, game):
    offer = re.search(r"\d+", line)
    return rate(line), offer and int(offer.group()), {"tamil": "", "say": line, "meaning": ""}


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
        needs_help=bool(HELP.search(line)),
    )


def reply(game, market):
    outcome = game.turns[-1].outcome if game.turns else "greeting"
    return dict(zip(("tamil", "say", "meaning"), (text.format(price=game.price) for text in REPLIES[outcome])))


def speak(text, market):
    return None
