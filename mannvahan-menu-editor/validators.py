"""Code-based (non-AI) cleanup rules applied after Claude extraction."""

MARKET_PRICE_TOKENS = {"ASMP", "A.S.M.P", "AS PER MARKET PRICE"}


def apply_rules(menu: dict) -> dict:
    """Normalise prices in place and return the menu.

    - "ASMP" / "A.S.M.P" / "AS PER MARKET PRICE" -> "Market price"
    - "240/280" (all digit parts) -> price_variants ["240", "280"], price "240"
    """
    for section in menu.get("sections", []):
        for item in section.get("items", []):
            price = str(item.get("price") or "").strip()

            if price.upper() in MARKET_PRICE_TOKENS:
                price = "Market price"
            elif "/" in price:
                parts = [p.strip() for p in price.split("/")]
                if len(parts) > 1 and all(p.isdigit() for p in parts):
                    item["price_variants"] = parts
                    price = parts[0]

            item["price"] = price
    return menu
