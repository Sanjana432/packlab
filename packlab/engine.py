"""Two-capacity carton assignment with an exact check on small manifests."""
import csv
from dataclasses import dataclass
from io import StringIO
import re


@dataclass(frozen=True)
class Item:
    name: str
    grams: int
    ml: int


@dataclass(frozen=True)
class Capacity:
    grams: int = 10000
    ml: int = 10000

    def validate(self):
        if any(type(value) is not int or not 1 <= value <= 1_000_000 for value in (self.grams, self.ml)):
            raise ValueError("Each carton capacity must be an integer from 1 to 1,000,000.")


DEMOS = {
    "kits": """item,grams,ml
Adapters,4000,3500
Cables,3500,4000
Toolkits,6000,6200
Phone stands,5800,5700
""",
    "mixed": """item,grams,ml
Water cartons,7000,1700
Shipping tubes,1100,6800
Books,6500,3000
Protective foam,700,5300
Desk mats,3000,4200
Cable reels,3400,3500
Label boxes,1900,2000
Packing tape,2700,1300
""",
}


def parse(raw, capacity):
    capacity.validate()
    if not isinstance(raw, str) or len(raw.encode("utf-8")) > 8192:
        raise ValueError("Enter CSV text under 8 KiB.")
    reader = csv.reader(StringIO(raw.removeprefix("\ufeff"), newline=""), strict=True)
    items = []
    seen = set()
    try:
        if next(reader, None) != ["item", "grams", "ml"]:
            raise ValueError("Use the header item,grams,ml.")
        for row in reader:
            if not row:
                continue
            if len(items) >= 100:
                raise ValueError("Use no more than 100 items.")
            if len(row) != 3:
                raise ValueError(f"Line {reader.line_num} needs an item, grams and ml.")
            name, grams, ml = (column.strip() for column in row)
            if not 1 <= len(name) <= 56 or not name.isprintable() or name in seen:
                raise ValueError(f"Line {reader.line_num} needs a unique, printable item name up to 56 characters.")
            if not all(re.fullmatch(r"[0-9]{1,7}", value) for value in (grams, ml)):
                raise ValueError(f"Line {reader.line_num} needs positive whole grams and ml.")
            grams, ml = int(grams), int(ml)
            if not 1 <= grams <= capacity.grams or not 1 <= ml <= capacity.ml:
                raise ValueError(f"Item {name} must fit an empty carton in both dimensions.")
            items.append(Item(name, grams, ml))
            seen.add(name)
    except csv.Error as exc:
        raise ValueError(f"Malformed CSV near line {reader.line_num}.") from exc
    if not items:
        raise ValueError("Enter at least one item.")
    return items


def fits(item, remaining):
    grams, ml = remaining
    return item.grams <= grams and item.ml <= ml


def subtract(remaining, item):
    return remaining[0] - item.grams, remaining[1] - item.ml


def first_fit(items, capacity):
    cartons, remaining = [], []
    for item in items:
        for group, limits in enumerate(remaining):
            if fits(item, limits):
                cartons[group].append(item)
                remaining[group] = subtract(limits, item)
                break
        else:
            cartons.append([item])
            remaining.append(subtract((capacity.grams, capacity.ml), item))
    return cartons


def priority(item, capacity):
    weight, volume = item.grams * capacity.ml, item.ml * capacity.grams
    return max(weight, volume), weight + volume


def ceil_div(numerator, denominator):
    return (numerator + denominator - 1) // denominator


def minimum(items, capacity, incumbent, bound, budget=150000):
    """Search for a strictly better packing while merging equivalent states."""
    best = [list(box) for box in incumbent]
    if len(best) == bound:
        return best, True, 0
    if len(items) > 12:
        return best, False, 0
    suffix = [(0, 0)] * (len(items) + 1)
    for i in range(len(items) - 1, -1, -1):
        suffix[i] = (suffix[i + 1][0] + items[i].grams, suffix[i + 1][1] + items[i].ml)
    groups, limits = [], []
    seen = set()
    visits = 0

    def search(i):
        nonlocal best, visits
        if len(best) == bound or visits >= budget:
            return
        if i == len(items):
            best = [list(group) for group in groups]
            return
        state = i, tuple(sorted(limits))
        if state in seen:
            return
        seen.add(state)
        visits += 1
        need_g = max(0, suffix[i][0] - sum(g for g, _ in limits))
        need_v = max(0, suffix[i][1] - sum(v for _, v in limits))
        extra = max(ceil_div(need_g, capacity.grams), ceil_div(need_v, capacity.ml))
        if len(groups) + extra >= len(best):
            return
        item = items[i]
        equivalent = set()
        for j, free in enumerate(limits):
            if free in equivalent or not fits(item, free):
                continue
            equivalent.add(free)
            limits[j] = subtract(free, item)
            groups[j].append(item)
            search(i + 1)
            groups[j].pop()
            limits[j] = free
        if len(groups) + 1 < len(best):
            groups.append([item])
            limits.append(subtract((capacity.grams, capacity.ml), item))
            search(i + 1)
            groups.pop()
            limits.pop()

    search(0)
    return best, len(best) == bound or visits < budget, visits


def summarize(boxes):
    return [{"grams": sum(item.grams for item in box), "ml": sum(item.ml for item in box),
             "items": [item.name for item in box]} for box in boxes]


def compare(raw, grams=10000, ml=10000):
    capacity = Capacity(grams, ml)
    items = parse(raw, capacity)
    ordered = sorted(items, key=lambda item: priority(item, capacity), reverse=True)
    manual = first_fit(items, capacity)
    heuristic = first_fit(ordered, capacity)
    bound = max(ceil_div(sum(item.grams for item in items), grams), ceil_div(sum(item.ml for item in items), ml))
    best, proven, visited = minimum(ordered, capacity, min((manual, heuristic), key=len), bound)
    return {"items": len(items), "capacity": {"grams": grams, "ml": ml}, "lower_bound": bound,
            "baseline": summarize(manual), "largest_first": summarize(heuristic), "best": summarize(best),
            "proven": proven, "states": visited}
