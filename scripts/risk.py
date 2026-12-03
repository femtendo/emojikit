"""Heuristic flags for descriptions that deserve a human look first. No model calls.

flags(...) returns codes. Plain codes mean the description itself looks unreliable; codes that start
with "cat:" mean the mood tags or the source emoji's category do not fit what the description says.
These are hints for ordering a review, not verdicts: most flagged combos are fine.
"""
import re
from collections import Counter

VAGUE = {"something", "unclear", "abstract", "various", "thing", "object", "item", "image", "picture",
         "combination", "mix", "blend", "emoji", "unknown"}
HEDGE = {"possibly", "maybe", "appears", "seems", "perhaps", "probably", "might", "unclear"}
LETTERING = re.compile(r"\b(?:(?i:text|sign|letters?|word|label|badge|button))\b|\b[A-Z]{3,}\b")

FOOD = {"food", "fruit", "pizza", "burger", "cake", "bread", "cheese", "egg", "rice", "sushi", "noodle", "soup",
        "cookie", "candy", "coffee", "tea", "drink", "juice", "milk", "boba", "ice", "cream", "donut", "doughnut",
        "pie", "taco", "fry", "fries", "chocolate", "apple", "banana", "lemon", "cherry", "strawberry", "berry",
        "melon", "grape", "peach", "orange", "carrot", "corn", "pepper", "mushroom", "onion", "potato", "tomato",
        "bacon", "meat", "steak", "sandwich", "waffle", "pancake", "cupcake", "lollipop", "popcorn", "curry",
        "dumpling", "pasta", "salad", "honey", "wine", "beer", "cocktail", "bottle", "cup", "mug", "bowl", "plate",
        "fork", "spoon", "chopstick", "kitchen", "cook", "chef", "snack", "dessert", "sweet", "pudding", "jam",
        "avocado", "coconut", "pineapple", "mango", "garlic", "ginger", "pretzel", "bagel", "croissant", "ramen"}
TECH = {"computer", "laptop", "phone", "screen", "keyboard", "mouse", "robot", "circuit", "chip", "battery",
        "plug", "satellite", "antenna", "tv", "television", "camera", "video", "microscope", "telescope", "gear",
        "cog", "wrench", "tool", "radio", "speaker", "headphone", "disk", "floppy", "cd", "dvd", "data", "code",
        "terminal", "monitor", "printer", "cable", "usb", "bulb", "lightbulb", "magnet", "dna", "atom", "rocket",
        "ufo", "alien", "microphone", "joystick", "game", "console", "pager", "fax", "calculator", "wifi", "signal",
        "button", "machine", "device", "electric", "flask", "test", "tube", "science", "lab", "binary"}
LOVE = {"heart", "love", "kiss", "romantic", "cupid", "valentine", "hug", "wedding", "ring", "couple", "bouquet",
        "rose", "blush", "smitten", "affection", "adore", "crush"}
NATURE = {"plant", "flower", "tree", "leaf", "leaves", "sun", "moon", "star", "cloud", "rain", "snow", "wave",
          "ocean", "sea", "water", "mountain", "forest", "grass", "garden", "rainbow", "fire", "bloom", "blossom",
          "sprout", "seed", "cactus", "palm", "bush", "branch", "earth", "globe", "wind", "volcano", "lightning",
          "sky", "bird", "fish", "bug", "butterfly", "bee", "animal", "cat", "dog", "bear", "rabbit", "fox", "frog",
          "snail", "mushroom", "clover", "tulip", "daisy", "lotus", "wing", "feather", "paw", "nest", "egg", "shell"}
SPOOKY = {"skull", "ghost", "skeleton", "bat", "spider", "witch", "pumpkin", "devil", "vampire", "zombie", "alien",
          "coffin", "monster", "bone", "bones", "eye", "knife", "grave", "demon", "ghoul", "haunted", "imp", "ogre",
          "goblin", "scary", "fang", "fangs", "dagger", "web", "cobweb", "scorpion", "snake", "cauldron", "tomb",
          "dark", "evil", "horn", "horns", "blood", "bloody", "jack", "lantern", "crystal", "ball", "moon",
          "creepy", "melting", "dead", "death", "poison", "cross", "wizard", "mask", "clown", "dragon", "eerie"}
SPORTY = {"ball", "sport", "medal", "trophy", "race", "running", "runner", "bike", "bicycle", "swim", "swimmer",
          "ski", "skate", "soccer", "football", "basketball", "baseball", "tennis", "golf", "hockey", "boxing",
          "glove", "weight", "dumbbell", "gym", "goal", "net", "racket", "flag", "game", "puck", "bowling",
          "surf", "surfer", "climb", "fitness", "athlete", "stadium", "cup", "champion", "finish", "bat"}
MAGIC = {"magic", "wand", "wizard", "witch", "sparkle", "sparkles", "star", "stars", "crystal", "fairy", "spell",
         "potion", "unicorn", "genie", "glitter", "shine", "glow", "glowing", "wing", "wings", "cauldron", "hat",
         "rainbow", "comet", "moon", "orb", "enchanted", "mystical", "dust", "ball", "cosmic", "galaxy", "magical"}

# tag -> (source group that vouches for it, words that vouch for it)
TAG_RULES = {"food": ("food", FOOD), "techy": ("tech", TECH), "love": ("heart", LOVE),
             "nature": ("animal", NATURE), "spooky": (None, SPOOKY), "sporty": (None, SPORTY), "magic": (None, MAGIC)}

MAX_WORDS = 16
DUPLICATE_AT = 3
# How much each plain flag says "check this one". Set from hand review: among 133 reviewed combos about 11%
# were wrong overall, but ~40% of those with a copied description and ~28% of those missing a source emoji.
# Vague, hedged and long descriptions were wrong about as often as the average, so they only add a little.
WEIGHTS = {"disagree": 3, "duplicate": 4, "unrelated": 4, "missing": 3, "hedged": 1, "long": 1, "vague": 1}
HIGH_AT = 3
DISAGREE_BELOW = 0.2  # word overlap between the first and second pass under this = they describe different things


def score(flag_codes):
    """Review priority of one combo: the summed weights of its plain flags (category flags don't count)."""
    return sum(WEIGHTS.get(f, 0) for f in flag_codes)


def stem(w):
    return w[:-1] if len(w) > 3 and w.endswith("s") else w


def words(text):
    return {stem(w) for w in re.findall(r"[a-z0-9]+", text.lower())}


def overlap(a, b):
    """True when the sets share a word, or a word of one starts with a 5+ letter word of the other
    (clapper / clapperboard)."""
    return bool(a & b) or any(len(x) >= 5 and y.startswith(x) or len(y) >= 5 and x.startswith(y) for x in a for y in b)


def sides(names):
    """'fried_egg-fondue' -> [{'fried','egg'}, {'fondue'}]; one set per source emoji."""
    return [words(p.replace("_", " ")) for p in names.split("-")]


STOP = {"a", "an", "the", "with", "of", "and", "on", "in", "its", "to", "at", "by", "for", "from", "into", "as"}


def signatures(pairs, share=0.35, min_combos=8, max_global=0.08):
    """What each source emoji usually looks like in the descriptions, learned from the data itself.
    pairs: (names, description). Returns {source name: words used in at least `share` of its combos}.
    This bridges short codes to the words a describer uses (hankey -> poop, joy -> laughing)."""
    seen, docs, glob = Counter(), {}, Counter()
    pairs = list(pairs)
    for names, desc in pairs:
        dw = words(desc) - {stem(w) for w in STOP}
        glob.update(dw)
        for part in set(names.split("-")):
            seen[part] += 1
            docs.setdefault(part, Counter()).update(dw)
    total = max(1, len(pairs))
    return {part: {w for w, c in cnt.items() if c / seen[part] >= share and glob[w] / total <= max_global}
            for part, cnt in docs.items() if seen[part] >= min_combos}


def missing_sources(names, dw, sigs):
    """Source emoji (by name) that the description does not seem to show: none of its usual words and
    none of its name words appear. Sources with no learned signature are skipped."""
    out = []
    for part in names.split("-"):
        sig = sigs.get(part)
        if sig and not (sig & dw) and not overlap(words(part.replace("_", " ")), dw):
            out.append(part)
    return out


def agreement(first, second):
    """0..1 overlap of the content words of two descriptions of the same picture (1 = same words).
    Two passes by the same model that differ a lot mean at least one of them is guessing."""
    a, b = words(first) - {stem(w) for w in STOP}, words(second) - {stem(w) for w in STOP}
    return len(a & b) / len(a | b) if a | b else 1.0


def flags(names, desc, tags, groups=(), duplicates=0, sigs=None, second=None):
    """Codes for one combo. `duplicates` = how many combos share this exact description."""
    out = []
    dw = words(desc)
    count = len(re.findall(r"[A-Za-z0-9']+", desc))
    if count < 4 or dw & {stem(v) for v in VAGUE} or count > MAX_WORDS:
        out.append("vague" if count <= MAX_WORDS else "long")
    if dw & HEDGE:
        out.append("hedged")
    if second is not None and agreement(desc, second) < DISAGREE_BELOW:
        out.append("disagree")
    if duplicates >= DUPLICATE_AT:
        out.append("duplicate")
    if sigs is not None:
        gone = missing_sources(names, dw, sigs)
        if gone:
            out.append("unrelated" if len(gone) == len(set(names.split("-"))) else "missing")
    elif not any(overlap(s, dw) for s in sides(names)):
        out.append("unrelated")  # shares no word with either source emoji's name
    evidence = dw | words(names.replace("-", " ").replace("_", " "))
    for tag in tags[:1]:  # only the first tag: the rest are often filler to reach three
        rule = TAG_RULES.get(tag)
        if rule and rule[0] not in groups and not (evidence & {stem(v) for v in rule[1]}):
            out.append("cat:" + tag)
    return out


def duplicate_counts(descriptions):
    return Counter(d.lower().strip(" .") for d in descriptions)
