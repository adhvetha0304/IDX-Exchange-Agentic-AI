from scoring import numeric


def validate_with_comps(connection, city, sqft, price):
    if not isinstance(city, str) or not city.strip():
        raise ValueError("A valid city is required.")

    sqft = numeric(sqft)
    price = numeric(price)

    if sqft is None or sqft <= 0 or price is None or price <= 0:
        raise ValueError("Positive square footage and price are required.")

    sql = """
        SELECT
            AVG(ClosePrice / NULLIF(LivingArea, 0)) AS avg_ppsf,
            COUNT(*) AS comp_count
        FROM california_sold
        WHERE City = %s
          AND PropertyType = %s
          AND LivingArea BETWEEN %s AND %s
          AND ClosePrice > 0
          AND LivingArea > 0
          AND CloseDate REGEXP '^[0-9]{4}-[0-9]{2}-[0-9]{2}$'
          AND CloseDate >= DATE_FORMAT(
              DATE_SUB(CURDATE(), INTERVAL 6 MONTH), '%Y-%m-%d'
          )
          AND CloseDate <= DATE_FORMAT(CURDATE(), '%Y-%m-%d')
    """

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(sql, (
            city.strip(), "Residential", sqft * 0.8, sqft * 1.2
        ))
        row = cursor.fetchone()
    finally:
        cursor.close()

    count = int(row["comp_count"])
    avg_ppsf = numeric(row["avg_ppsf"])

    if count == 0 or avg_ppsf is None or avg_ppsf <= 0:
        return {
            "status": "insufficient_comps",
            "comp_price": None,
            "list_price": price,
            "comp_count": count,
            "delta_pct": None,
            "avg_ppsf": None
        }

    comp_price = avg_ppsf * sqft

    return {
        "status": "ready",
        "comp_price": round(comp_price),
        "list_price": price,
        "comp_count": count,
        "delta_pct": round((price - comp_price) / comp_price * 100, 1),
        "avg_ppsf": round(avg_ppsf, 2)
    }
