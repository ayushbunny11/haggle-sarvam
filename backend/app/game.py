"""Price rules, turns, and win or lose. Never calls the AI."""

from dataclasses import dataclass, field

MAX_TURNS = 6
# Each is a share of the gap between the opening price and the floor.
BEST_DROP = 0.27
RUDE_RISE = 0.10
# Even perfect manners only earn this much of the drop in plain English.
ENGLISH_SHARE = 0.2
CEILING = 1.1
# Naming a fair price is a tactic in itself.
OFFER_TACTIC = 0.6
# Asking for help, or being misheard, costs no turn this many times a round.
FREE_LINES = 3
MOSTLY_ENGLISH = 0.35


@dataclass
class Rating:
    """How one spoken line did. Scores run from 0 to 1."""

    politeness: float = 0
    tactic: float = 0
    tamil: float = 0
    clear: bool = True
    rude: bool = False
    accepts: bool = False
    needs_help: bool = False


@dataclass
class Turn:
    """One line from the player and what it did."""

    line: str
    outcome: str
    change: int
    label: str
    offer: int | None = None
    free: bool = False
    english: bool = False
    # How the line is shown: Tamil script, English letters and meaning.
    shown: dict = field(default_factory=dict)
    reply: dict = field(default_factory=dict)
    # A Tamil line to try next, for someone who is stuck.
    teach: dict | None = None


@dataclass
class Round:
    item: dict
    price: int = 0
    status: str = "open"  # open, final_offer, deal or walked
    turns: list[Turn] = field(default_factory=list)
    greeting: dict = field(default_factory=dict)
    requests: int = 0  # how many cost credits

    def __post_init__(self):
        self.price = self.item["opening"]

    @property
    def turns_used(self):
        return sum(not turn.free for turn in self.turns)

    @property
    def over(self):
        return self.status in ("deal", "walked")

    @property
    def won(self):
        return self.status == "deal" and self.price <= self.item["target"]

    @property
    def saved(self):
        return self.item["opening"] - self.price if self.status == "deal" else 0

    def play(self, line, rating, offer=None):
        """Apply one line, with the price the player named if any."""
        if self.status != "open":
            raise ValueError("This round is not taking more lines.")
        before = self.price
        outcome = self._apply(line, rating, offer)
        turn = Turn(line, outcome, self.price - before, _label(outcome, rating), offer)
        turn.english = rating.tamil < MOSTLY_ENGLISH
        turn.free = outcome in ("help", "unclear") and sum(t.free for t in self.turns) < FREE_LINES
        self.turns.append(turn)
        if outcome == "deal":
            self.status = "deal"
        elif self.turns_used == MAX_TURNS:
            self.status = "final_offer"
        return turn

    def _apply(self, line, rating, offer):
        if rating.rude:
            self._move(RUDE_RISE)
            return "rude"
        if offer is not None:
            if offer >= self.price:
                return "deal"
            if offer < self.item["floor"]:
                return "lowball"
        elif rating.accepts and rating.clear:
            return "deal"
        if offer is None and rating.needs_help:
            return "help"
        if offer is None and not rating.clear:
            return "unclear"
        if _plain(line) in (_plain(turn.line) for turn in self.turns):
            return "repeated"

        before = self.price
        tactic = rating.tactic if offer is None else max(rating.tactic, OFFER_TACTIC)
        skill = (_score(rating.politeness) + _score(tactic)) / 2
        language = ENGLISH_SHARE + (1 - ENGLISH_SHARE) * _score(rating.tamil)
        self._move(-BEST_DROP * skill * language)
        if offer is not None and self.price <= offer:
            self.price = offer  # they meet at the player's price
            return "deal"
        if self.price < before:
            return "lower"
        return "lowest" if self.price == self.item["floor"] else "same"

    def accept(self):
        if self.over:
            raise ValueError("This round is over.")
        self.status = "deal"

    def walk_away(self):
        if self.over:
            raise ValueError("This round is over.")
        self.status = "walked"

    def _move(self, change):
        opening, floor, step = (self.item[k] for k in ("opening", "floor", "step"))
        price = self.price + change * (opening - floor)
        price = round(price / step) * step
        self.price = max(floor, min(price, round(opening * CEILING)))


def _label(outcome, rating):
    """Say why the price did what it did."""
    if outcome in LABELS:
        return LABELS[outcome]
    if rating.tamil < MOSTLY_ENGLISH:
        return "Try more Tamil"
    if rating.tactic >= 0.45:
        return "Good reason"
    return "Polite Tamil" if rating.politeness >= 0.65 else "Good Tamil"


LABELS = {
    "deal": "Deal",
    "lowball": "Lowball",
    "rude": "Rude",
    "repeated": "Said already",
    "unclear": "Not clear",
    "help": "Just asking",
    "lowest": "Lowest price",
}


def _score(value):
    return max(0.0, min(1.0, value))


def _plain(line):
    # Drops punctuation but keeps Tamil vowel signs, which isalnum() rejects.
    return " ".join("".join(c for c in line.casefold() if c not in ".,!?;:'\"").split())
