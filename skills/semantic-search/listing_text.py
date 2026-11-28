def build_listing_text(row):
    def value(key):
        item = row.get(key)
        return str(item).strip() if item is not None else ""

    parts = [
        f"Property type: {value('L_Type_')}",
        f"City: {value('L_City')}, California",
        f"Bedrooms: {value('L_Keyword2')}",
        f"Bathrooms: {value('LM_Dec_3')}",
        f"Living area: {value('LM_Int2_3')} square feet",
        f"Year built: {value('YearBuilt')}",
        f"Listing price: {value('L_SystemPrice')} USD",
        f"Description: {value('L_Remarks')}"
    ]

    return "\n".join(parts).strip()[:8000]
