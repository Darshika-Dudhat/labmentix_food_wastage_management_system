USE food_waste;

-- 1) Providers and Receivers per city
SELECT 'Providers' AS role, City, COUNT(*) AS cnt FROM providers GROUP BY City
UNION ALL
SELECT 'Receivers', City, COUNT(*) FROM receivers GROUP BY City
ORDER BY role, cnt DESC; 

-- 2) Provider type that contributes the most(by # of listings)
SELECT Provider_Type, COUNT(*) AS total_listings
FROM food_listings
GROUP BY Provider_Type
ORDER BY total_listings DESC;

-- 3) Contact info of the providers in a specific city (change the city)
SELECT Name, Type, Address, City, Contact
FROm providers
WHERE City = 'New Jessica'
ORDER BY Name;

-- 4) Receivers with most claims
SELECT r.Receiver_ID, r.Name, r.Type, r.City, COUNT(*) AS claims_count
FROM claims c
JOIN receivers r ON r.Receiver_ID = c.Receiver_ID
GROUP BY r.Receiver_ID, r.Name, r.Type, r.City
ORDER BY claims_count DESC;

-- 5) Total quantity available from all providers
SELECT SUM(Quantity) AS total_quantity_available
FROM food_listings;

-- 6) City with the most listings
SELECT Location AS City, COUNT(*) AS listings
FROM food_listings
GROUP BY Location
ORDER BY listings DESC;

-- 7) Most common food types
SELECT Food_Type, COUNT(*) AS cnt
FROM food_listings
GROUP BY Food_Type
ORDER BY cnt DESC;

-- 8) Claims per food item
SELECT f.Food_ID, f.Food_Name, COUNT(c.Claim_ID) AS claims_count
FROM food_listings f
LEFT JOIN claims c ON c.Food_ID = f.Food_ID
GROUP BY f.Food_ID, f.Food_Name
ORDER BY claims_count DESC, f.Food_ID;

-- 9) Provider with highest of successful (Completed) claims
SELECT p.Provider_ID, p.Name, COUNT(*) AS completed_claims
FROM claims c
JOIN food_listings f ON f.Food_ID = c.Food_ID
JOIN providers p ON p.Provider_ID = f.Provider_ID
WHERE c.Status = 'Completed'
GROUP BY p.Provider_ID, p.Name
ORDER BY completed_claims DESC;

-- 10) % of claims by status
SELECT Status,
		COUNT(*) AS cnt,
		ROUND(100* COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct
FROM claims
GROUP BY Status
ORDER BY cnt DESC;

-- 11) Avg quantity claimed per receiver
-- (Assuming 1 claim = 1 Unit;)
SELECT r.Receiver_ID, r.Name,
	AVG(x.claims_per_food) AS avg_claims_per_food
FROM (
	SELECT Receiver_ID, Food_ID, COUNT(*) AS claims_per_food
    FROM claims
    GROUP BY Receiver_ID, Food_ID
    ) x
    JOIN receivers r ON r.Receiver_ID = x.Receiver_ID
    GROUP BY r.Receiver_ID, r.Name
    ORDER BY avg_claims_per_food DESC;
    
    -- 12) Most claimed meal type
    SELECT f.Meal_Type, COUNT(*) AS claims_count
    FROM claims c
    JOIN food_listings f ON f.Food_ID = c.Food_ID
    GROUP BY f.Meal_Type
    ORDER BY claims_count DESC;
    
    -- 13) Total quantity donated by each provider (sum of listed quantity)
    SELECT p.Provider_ID, p.Name, COALESCE(SUM(f.Quantity),0) AS total_quantity_listed
    FROM providers p
    LEFT JOIN food_listings f ON f.Provider_ID = p.Provider_ID
    GROUP BY p.Provider_ID, p.Name
    ORDER BY total_quantity_listed DESC;
    
    -- 14) Expired vs non-expired food (relative to today)
    SELECT 
		SUM(CASE WHEN Expiry_Date IS NOT NULL AND Expiry_Date < CURDATE() THEN 1 ELSE 0 END) AS expired_rows,
        SUM(CASE WHEN Expiry_Date IS NULL OR Expiry_Date >= CURDATE() THEN 1 ELSE 0 END) AS non_expired_rows
	FROM food_listings;
    
-- 15) Claims rend by month
SELECT DATE_FORMAT(Timestamp, '%Y-%m') AS ym, COUNT(*) AS claims_count
FROM claims
GROUP BY ym
ORDER BY ym;
