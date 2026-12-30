#!/usr/bin/env python3
"""menu_audit - catch the menu mistakes that cost orders on a QR ordering page.

On a QR menu nobody asks the waiter. The guest taps, sees a price that is wrong, an item
marked available that ran out, or a veg item without its mark, and either orders
something else or leaves. The restaurant finds out at the end of the month.

This reads a menu export and reports, per item, what would cost an order, then a
summary a manager can act on before service.

Usage:
    python3 menu_audit.py menu.json
    python3 menu_audit.py --selftest
"""
import argparse
import json
import sys

GST_SLABS = (0, 5, 12, 18)
MAX_REASONABLE_PRICE = 500000  # paise: 5000 rupees


def rupees(paise):
    return "%.2f" % (paise / 100.0)


def audit_item(item, seen_names):
    """Every problem with one item, in the order a guest would hit it."""
    problems = []
    name = (item.get("name") or "").strip()

    if not name:
        problems.append("no name shown to the guest")
    else:
        key = name.lower()
        if key in seen_names:
            problems.append("duplicate of %s, so the guest sees it twice" % seen_names[key])
        else:
            seen_names[key] = item.get("id") or name

    price = item.get("price_paise")
    if price is None:
        problems.append("no price")
    elif price <= 0:
        problems.append("price is zero or negative")
    elif price > MAX_REASONABLE_PRICE:
        problems.append("price %s looks like paise and rupees mixed up" % rupees(price))

    slab = item.get("gst_rate")
    if slab is None:
        problems.append("no GST rate, so the bill cannot be computed")
    elif slab not in GST_SLABS:
        problems.append("GST rate %s is not a slab" % slab)

    if "veg" not in item:
        problems.append("no veg or non-veg mark, which Indian menus must show")
    if item.get("available") is False and item.get("hidden") is not True:
        problems.append("out of stock but still visible, so it gets ordered")

    if not (item.get("description") or "").strip():
        problems.append("no description, so the guest has to guess")
    if item.get("allergens") is None:
        problems.append("allergens not declared")

    return problems


def audit(menu):
    """Findings per item, plus counts a manager can scan."""
    seen_names = {}
    items = menu.get("items") or []
    rows = []
    for item in items:
        problems = audit_item(item, seen_names)
        rows.append({"name": (item.get("name") or item.get("id") or "?"), "problems": problems})

    categories = {}
    for item in items:
        category = item.get("category") or "uncategorised"
        categories[category] = categories.get(category, 0) + 1

    clean = sum(1 for row in rows if not row["problems"])
    return {"rows": rows, "total": len(items), "clean": clean, "categories": categories}


def report(menu):
    result = audit(menu)
    lines = ["%d item(s), %d clean, %d with a problem."
             % (result["total"], result["clean"], result["total"] - result["clean"])]
    for row in result["rows"]:
        if row["problems"]:
            lines.append("  %-24s %s" % (row["name"][:24], "; ".join(row["problems"])))
    if result["categories"]:
        lines.append("")
        lines.append("categories: %s"
                     % ", ".join("%s %d" % kv for kv in sorted(result["categories"].items())))
    empty = [name for name, count in result["categories"].items() if count == 0]
    if empty:
        lines.append("empty categories: %s" % ", ".join(sorted(empty)))
    return "\n".join(lines)


GOOD = {
    "items": [
        {"id": "m1", "name": "Paneer Tikka", "category": "Starters", "price_paise": 32000,
         "gst_rate": 5, "veg": True, "available": True,
         "description": "Charred paneer with mint chutney", "allergens": ["milk"]},
        {"id": "m2", "name": "Chicken Biryani", "category": "Mains", "price_paise": 38000,
         "gst_rate": 5, "veg": False, "available": True,
         "description": "Hyderabadi style, served with raita", "allergens": ["milk"]},
    ]
}


def build(**overrides):
    item = dict(GOOD["items"][0])
    item.update(overrides)
    return {"items": [item]}


def selftest():
    result = audit(GOOD)
    assert result["total"] == 2 and result["clean"] == 2, result
    assert result["categories"] == {"Starters": 1, "Mains": 1}, result["categories"]

    cases = [
        ({"price_paise": 0}, "price is zero or negative"),
        ({"price_paise": 3200000}, "price 32000.00 looks like paise and rupees mixed up"),
        ({"gst_rate": 7}, "GST rate 7 is not a slab"),
        ({"available": False}, "out of stock but still visible, so it gets ordered"),
        ({"name": "  "}, "no name shown to the guest"),
        ({"description": ""}, "no description, so the guest has to guess"),
        ({"allergens": None}, "allergens not declared"),
    ]
    for overrides, expected in cases:
        problems = audit_item(dict(GOOD["items"][0], **overrides), {})
        assert expected in problems, (overrides, problems)

    no_veg = dict(GOOD["items"][0])
    del no_veg["veg"]
    assert "no veg or non-veg mark, which Indian menus must show" in audit_item(no_veg, {})

    # Hidden items are allowed to be unavailable; visible ones are not.
    hidden = audit_item(dict(GOOD["items"][0], available=False, hidden=True), {})
    assert "out of stock but still visible, so it gets ordered" not in hidden, hidden

    # A duplicate name is caught the second time, not the first.
    seen = {}
    audit_item(dict(GOOD["items"][0]), seen)
    second = audit_item(dict(GOOD["items"][0], id="m9"), seen)
    assert any(problem.startswith("duplicate of") for problem in second), second

    text = report({"items": GOOD["items"] + [{"id": "m3", "name": "Paneer Tikka",
                                              "category": "Starters", "price_paise": 32000,
                                              "gst_rate": 5, "veg": True,
                                              "description": "same", "allergens": []}]})
    assert text.startswith("3 item(s), 2 clean, 1 with a problem."), text
    assert "duplicate of m1" in text, text
    print("all checks passed")


def main(argv):
    if "--selftest" in argv:
        selftest()
        return 0
    parser = argparse.ArgumentParser(description="Audit a QR menu before service.")
    parser.add_argument("path")
    args = parser.parse_args(argv[1:])
    with open(args.path, encoding="utf-8") as handle:
        print(report(json.load(handle)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
