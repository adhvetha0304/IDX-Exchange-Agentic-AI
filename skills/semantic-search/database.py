import os
import mysql.connector


def connect_database():
    required = ["IDX_DB_HOST", "IDX_DB_USER", "IDX_DB_PASSWORD", "IDX_DB_NAME"]
    if any(not os.environ.get(key) for key in required):
        raise RuntimeError("Required IDX database configuration is missing.")

    host = os.environ["IDX_DB_HOST"]

    if host not in ("127.0.0.1", "localhost", "::1"):
        raise RuntimeError("Only the local IDX database is permitted.")

    return mysql.connector.connect(
        host=host,
        port=int(os.environ.get("IDX_DB_PORT", "3307")),
        user=os.environ["IDX_DB_USER"],
        password=os.environ["IDX_DB_PASSWORD"],
        database=os.environ["IDX_DB_NAME"],
        connection_timeout=10
    )


def fetch_active_listings(connection, after_id=0, batch_size=500):
    if type(after_id) is not int or after_id < 0:
        raise ValueError("Invalid pagination ID.")

    if type(batch_size) is not int or not 1 <= batch_size <= 1000:
        raise ValueError("Invalid batch size.")

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT id, L_ListingID, L_DisplayId, L_Address,
                   L_Type_, L_City, L_Keyword2, LM_Dec_3,
                   LM_Int2_3, YearBuilt, L_SystemPrice, L_Remarks
            FROM rets_property
            WHERE StandardStatus = %s AND id > %s
            ORDER BY id
            LIMIT %s
        """, ("Active", after_id, batch_size))

        return cursor.fetchall()
    finally:
        cursor.close()
