# menu_audit

Catch the menu mistakes that cost orders on a QR ordering page, before service.

On a QR menu nobody asks the waiter. The guest taps, sees a price that is wrong, an item
marked available that ran out, or a dish without its veg mark, and either orders
something else or leaves. The restaurant finds out at the end of the month.

## Run it

```bash
python3 menu_audit.py menu.json
python3 menu_audit.py --selftest
```

Input shape:

```json
{"items": [{"id": "m1", "name": "Paneer Tikka", "category": "Starters",
            "price_paise": 32000, "gst_rate": 5, "veg": true, "available": true,
            "description": "Charred paneer with mint chutney", "allergens": ["milk"]}]}
```

## What it flags

- no price, a price of zero, or a price that looks like paise and rupees mixed up
- a GST rate that is not a slab (0, 5, 12, 18), so the bill cannot be computed
- no veg or non-veg mark, which an Indian menu has to show
- an item out of stock but still visible, which a guest will order and then lose
- a duplicate name, so the guest sees the same dish twice at two prices
- no description, so the guest guesses
- allergens not declared
- category counts, so an empty category shows up before it shows up on the phone

Amounts are integer paise throughout, so no rounding drifts into a bill.

## Limits

It checks the data, not the photograph or the price list's commercial sense. It reads a
JSON export rather than a PDF, because a PDF menu has no reliable structure to check.

Python 3 standard library only.

Deepak Adhikari - https://deepak-ai369.github.io
