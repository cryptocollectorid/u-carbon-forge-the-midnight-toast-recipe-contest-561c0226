#!/usr/bin/env python3
"""The Midnight Toast — brown-butter, miso-honey & jammy-egg toast.

A recipe-contest entry for make.fun's "The Midnight Toast Recipe Contest".
Run it with no arguments to print the full recipe, or:

    python3 main.py                  # full recipe, 2 servings
    python3 main.py --servings 4     # scale to 4 servings
    python3 main.py --shopping-list  # grouped shopping list
    python3 main.py --steps           # condensed method only
    python3 main.py --variation spicy   # or: classic, vegan, dessert

Standard library only, no network, fully deterministic.
"""

import argparse
import sys

BASE_SERVINGS = 2

# Quantities are per BASE_SERVINGS; (amount, unit, name, group, scales?).
# "pinch" ingredients do not scale — a pinch is a pinch at any serving size.
# Names are singular; the printer pluralises them when the amount is not 1.
INGREDIENTS = [
    (2, "thick slice", "sourdough or brioche, about 2 cm thick", "bread", True),
    (2, "", "large egg, fridge-cold", "eggs", True),
    (30, "g", "unsalted butter", "pantry", True),
    (1, "tbsp", "white miso paste", "pantry", True),
    (1, "tbsp", "runny honey", "pantry", True),
    (1, "tsp", "soy sauce", "pantry", True),
    (0.5, "tsp", "chilli flakes", "pantry", True),
    (2, "tbsp", "mayonnaise (Kewpie if you have it)", "pantry", True),
    (2, "", "spring onion, finely sliced", "fresh", True),
    (1, "tsp", "toasted sesame seeds", "pantry", True),
    (1, "pinch", "flaky sea salt", "pantry", False),
    (1, "pinch", "black pepper, freshly cracked", "pantry", False),
]

# Approximate nutrition per serving (one slice with half an egg's worth of
# toppings scaled per slice — in practice one slice + one egg). Estimates,
# not lab values: bread ~120 kcal, egg ~70, butter ~100, glaze + mayo ~90.
NUTRITION_PER_SERVING = {"kcal": 380, "protein_g": 11, "carbs_g": 32, "fat_g": 22}

PAIRING = ("Drink with it: cold milk, iced barley tea, or — if you are "
           "feeling fancy at 3 a.m. — a small glass of cold brew.")

STEPS = [
    ("Boil the eggs (0:00)", "Put the eggs in a small pan, cover with cold water, "
     "bring to a rolling boil, then start a timer for 6 minutes 30 seconds. "
     "That is the jammy yolk — set, golden, still flowing in the middle."),
    ("Make the miso-honey glaze (0:02)", "While the eggs boil, whisk the miso, honey, "
     "soy sauce and chilli flakes in a small bowl until smooth. It should pour "
     "like thin caramel. Taste it: salty first, sweet second, a little heat last."),
    ("Brown the butter (0:07)", "Melt the butter in a wide frying pan over medium heat. "
     "Swirl it until it foams, then turns amber and smells like toasted hazelnuts "
     "— about 2 minutes. Take it off the heat the second it smells nutty; "
     "brown butter becomes burnt butter in about ten seconds."),
    ("Toast the bread (0:09)", "Lay the bread in the brown butter and fry 2 minutes "
     "a side, pressing gently, until the edges are deep gold and crisp and the "
     "middle is still soft. Spoon a little of the butter over the top as it fries."),
    ("Glaze and build (0:13)", "Brush the hot toast generously with the miso-honey glaze — "
     "it will sizzle and sink in. Spread with mayonnaise, then halve the peeled "
     "jammy eggs and sit one half on each slice, yolk up."),
    ("Finish (0:15)", "Drizzle the remaining glaze over the eggs, scatter spring "
     "onions and sesame seeds, and finish with flaky salt and black pepper. "
     "Eat immediately, standing in the kitchen, preferably at 3 a.m."),
]

TIPS = [
    "Cold eggs straight from the fridge, into cold water: that is what makes "
    "the 6:30 timing reliable. Warm eggs need 30 seconds less.",
    "Shock the boiled eggs in cold water for 30 seconds so the shells slip off cleanly.",
    "Brioche leans sweet and dessert-like; sourdough leans savoury and stands up "
    "to the miso. Both work — pick by mood, not by rule.",
    "If the glaze seizes in a cold bowl, whisk in a teaspoon of the hot egg water.",
    "No miso? Use a teaspoon of Marmite or Vegemite plus an extra teaspoon of honey.",
]

VARIATIONS = {
    "classic": "The original: miso-honey glaze, jammy egg, spring onion, sesame.",
    "spicy": "Stir 1 tsp gochujang into the glaze and swap the chilli flakes for "
             "a drizzle of chilli crisp over the finished toast.",
    "vegan": "Swap the eggs for silken tofu, pan-fried 2 minutes a side in the "
             "brown-butter step (use a plant butter), and the mayo for vegan mayo.",
    "dessert": "Skip the egg, miso and soy. Glaze the toast with honey + brown butter, "
               "top with sliced banana and a pinch of cinnamon, and eat it like a "
               "midnight pudding on toast.",
}

TIMING = "15 minutes total  ·  5 minutes hands-on prep  ·  10 minutes cooking"


FRACTIONS = {0.25: "1/4", 0.5: "1/2", 0.75: "3/4"}


def fmt_amount(amount):
    """Round a scaled amount to a kitchen-friendly number.

    Uses round-half-up to quarters so a small amount never rounds to 0
    (0.5 tsp of chilli flakes halved is 1/4 tsp, not 0 tsp).
    """
    whole = int(amount)
    frac = amount - whole
    # Round the fraction to the nearest quarter, halves rounding up.
    quarters = int(frac * 4 + 0.5)
    if quarters == 4:
        return str(whole + 1)
    if whole == 0:
        return FRACTIONS.get(quarters / 4, str(amount))
    if quarters == 0:
        return str(whole)
    return f"{whole} {FRACTIONS[quarters / 4]}"


def pluralise(name, amount):
    """Pluralise a singular ingredient name when the amount is not 1.

    Only the noun is pluralised: "large egg, fridge-cold" becomes
    "large eggs, fridge-cold", never "fridge-colds".
    """
    if amount == 1:
        return name
    head, sep, tail = name.partition(",")
    words = head.split()
    noun = words[-1]
    if noun.endswith("y"):
        noun = noun[:-1] + "ies"
    elif noun.endswith(("s", "x", "ch", "sh")):
        noun = noun + "es"
    else:
        noun = noun + "s"
    words[-1] = noun
    return " ".join(words) + (sep + tail if sep else "")


def scale(servings):
    factor = servings / BASE_SERVINGS
    out = []
    for amt, unit, name, group, scales in INGREDIENTS:
        out.append((amt * factor if scales else amt, unit, name, group))
    return out


def format_ingredient(amt, unit, name):
    # Kitchen units (g, tbsp, tsp, pinch) never pluralise; only the
    # countable unit "thick slice" does.
    line = f"  - {fmt_amount(amt)}"
    if unit:
        line += f" {pluralise(unit, amt) if unit == 'thick slice' else unit}"
    return f"{line}  {pluralise(name, amt) if not unit else name}"


def print_recipe(servings=BASE_SERVINGS, variation="classic"):
    print("THE MIDNIGHT TOAST")
    print("Brown-butter, miso-honey & jammy-egg toast")
    print("=" * 52)
    print()
    print(f"Servings: {servings}  ·  {TIMING}")
    print("Variation:", VARIATIONS[variation])
    print()
    print("WHY IT WORKS AT MIDNIGHT")
    print("  Sweet, salty, buttery and a little bit spicy — the four flavours a")
    print("  3 a.m. craving actually wants — on toast, in one pan, in 15 minutes.")
    print("  The jammy egg is the sauce; the brown butter is the perfume; the")
    print("  miso-honey glaze is the reason you will make it again tomorrow night.")
    print()
    print("INGREDIENTS")
    for amt, unit, name, _group in scale(servings):
        print(format_ingredient(amt, unit, name))
    n = NUTRITION_PER_SERVING
    print(f"\n  Approx. per serving: {n['kcal']} kcal · {n['protein_g']} g protein · "
          f"{n['carbs_g']} g carbs · {n['fat_g']} g fat (estimate).")
    print(f"  {PAIRING}")
    print()
    print("METHOD")
    for i, (title, body) in enumerate(STEPS, 1):
        print(f"  {i}. {title}")
        print(f"     {body}")
    print()
    print("TIPS FROM THE MIDNIGHT KITCHEN")
    for tip in TIPS:
        print(f"  * {tip}")
    print()
    print("Eat it hot, in the dark, with the fridge light as your lamp.")
    print("That is the whole point of the Midnight Toast.")


def print_steps_only():
    print("METHOD — The Midnight Toast (condensed)")
    for i, (title, body) in enumerate(STEPS, 1):
        print(f"  {i}. {title}: {body}")


def print_shopping_list(servings=BASE_SERVINGS):
    print(f"SHOPPING LIST — The Midnight Toast ({servings} servings)")
    print("=" * 52)
    groups = {}
    for amt, unit, name, group in scale(servings):
        groups.setdefault(group, []).append((amt, unit, name))
    for group in ("bread", "eggs", "fresh", "pantry"):
        items = groups.get(group, [])
        if not items:
            continue
        print(f"\n{group.upper()}")
        for amt, unit, name in items:
            print(format_ingredient(amt, unit, name).replace("  - ", "  [ ] ", 1))
    print("\nPantry check first — you probably already have the miso, honey,")
    print("soy sauce and sesame seeds. The only real shop is bread and eggs.")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="The Midnight Toast — print the recipe, scale it, or list the shopping.")
    parser.add_argument("--servings", type=int, default=BASE_SERVINGS,
                        help="number of servings (default: 2)")
    parser.add_argument("--variation", choices=sorted(VARIATIONS), default="classic",
                        help="variation to print (default: classic)")
    parser.add_argument("--shopping-list", action="store_true",
                        help="print a grouped shopping list instead of the recipe")
    parser.add_argument("--steps", action="store_true",
                        help="print only the condensed method steps")
    args = parser.parse_args(argv)

    if args.servings < 1 or args.servings > 12:
        print("Servings must be between 1 and 12 (midnight is not a banquet).",
              file=sys.stderr)
        return 2
    if args.steps:
        print_steps_only()
    elif args.shopping_list:
        print_shopping_list(args.servings)
    else:
        print_recipe(args.servings, args.variation)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
