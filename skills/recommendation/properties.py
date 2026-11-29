from contextlib import closing
from indexer import iter_active_listings


def get_target_listing(connection, listing_id):
    if isinstance(listing_id, bool) or not isinstance(listing_id, int) or listing_id <= 0:
        raise ValueError("A positive internal listing ID is required.")

    with closing(connection.cursor(dictionary=True)) as cursor:
        cursor.execute("""
            SELECT id, L_ListingID, L_DisplayId, L_Address,
                   L_Type_, L_City, L_Keyword2, LM_Dec_3,
                   LM_Int2_3, YearBuilt, L_SystemPrice, L_Remarks
            FROM rets_property
            WHERE id = %s AND StandardStatus = %s
            LIMIT 1
        """, (listing_id, "Active"))

        return cursor.fetchone()


def iter_candidates(connection, target):
    target_id = target["id"]
    target_mls = target.get("L_ListingID")

    for row in iter_active_listings(connection, batch_size=50):
        if row["id"] == target_id:
            continue

        if target_mls and row.get("L_ListingID") == target_mls:
            continue

        yield row
