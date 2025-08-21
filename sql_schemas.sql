-- Create a schema(databases)
CREATE DATABASE IF NOT EXISTS food_waste 
	DEFAULT CHARACTER SET utf8mb4
    DEFAULT COLLATE utf8mb4_0900_ai_ci;
USE food_waste;

-- Drop old table if re-running (optional)
DROP TABLE IF EXISTS claims;
DROP TABLE IF EXISTS food_listings;
DROP TABLE IF EXISTS receivers;
DROP TABLE IF EXISTS providers;

-- CREATE table
CREATE TABLE providers (
	Provider_ID INT PRIMARY KEY,
    Name        VARCHAR(200) NOT NULL,
    Type        VARCHAR(100),
    Address 	VARCHAR(255),
    City		VARCHAR(120),
    Contact		VARCHAR(120)
    );

USE food_waste;

DROP TABLE IF EXISTS providers_stg;
-- CREATE TABLE providers_stg (
--   Provider_ID   TEXT,
--   Name          TEXT,
--   Type          TEXT,
--   Address       TEXT,
--   City          TEXT,
--   Contact       TEXT
-- );

CREATE TABLE receivers (
	Receiver_ID	INT PRIMARY KEY,
    Name		VARCHAR(200) NOT NULL,
    Type		VARCHAR(100),
    City		VARCHAR(120),
    Contact		VARCHAR(120)
	);
    
CREATE TABLE food_listings (
	Food_ID			INT PRIMARY KEY,
    Food_Name		VARCHAR(200) NOT NULL,
    Quantity		INT NOT NULL DEFAULT 0,
    Expiry_Date 	DATE,
    Provider_ID 	INT NOT NULL,
    Provider_Type 	VARCHAR(100),
    Location		VARCHAR(120),
    Food_Type		VARCHAR(80),
    Meal_Type		VARCHAR(50),
    CONSTRAINT fk_food_provider
		FOREIGN KEY (Provider_ID)
        REFERENCES providers(Provider_ID)
        ON UPDATE CASCADE ON DELETE CASCADE
	);
    
CREATE TABLE claims (
	Claim_ID	INT PRIMARY KEY,
    Food_ID		INT NOT NULL,
    Receiver_ID	INT NOT NULL,
	Status		VARCHAR(50),
    Timestamp DATETIME,
    CONSTRAINT fk_claims_food
		FOREIGN KEY (FOOD_ID)
		REFERENCES food_listings(Food_ID)
		ON UPDATE CASCADE ON DELETE CASCADE,
    CONSTRAINT fk_claims_receiver
		FOREIGN KEY (RECEIVER_ID)
        REFERENCES receivers(Receiver_ID)
        ON UPDATE CASCADE ON DELETE CASCADE
	);
    
-- Helpful indexes for faster filters/joins
CREATE INDEX idx_provider_city		ON providers (City);
CREATE INDEX idx_receiver_city 		ON receivers (City);
CREATE INDEX idx_food_provider		ON food_listings (Provider_ID);
CREATE INDEX idx_food_location		ON food_listings (Location);
CREATE INDEX idx_food_mealtype		ON food_listings (Meal_Type);
CREATE INDEX idx_claims_food		ON claims (Food_ID);
CREATE INDEX idx_claims_receiver	ON claims (Receiver_ID);
CREATE INDEX idx_claims_status		ON claims (Status);
CREATE INDEX idx_food_type ON food_listings (Food_Type);
CREATE INDEX idx_food_expiry ON food_listings (Expiry_Date);
CREATE INDEX idx_claims_ts ON claims (Timestamp);
-- Listings page often filters by Location + Meal_Type together
CREATE INDEX idx_food_loc_meal ON food_listings (Location, Meal_Type);

-- If you list upcoming items per provider sorted by expiry
CREATE INDEX idx_food_provider_exp ON food_listings (Provider_ID, Expiry_Date);

-- If you query claims by Receiver and Status
CREATE INDEX idx_claims_recv_status ON claims (Receiver_ID, Status);
    
    -- DROP INDEX idx_receprovidersiver_city ON receivers;

SHOW TABLES;

SELECT COUNT(*) AS providers_rows FROM providers_stg;

-- If needed:
SHOW GLOBAL VARIABLES LIKE 'local_infile';
SHOW VARIABLES LIKE 'local_infile';

SET GLOBAL local_infile = 1;  -- may require admin, then reconnect with "Allow LOCAL INFILE"

LOAD DATA INFILE 'C:/ProgramData/MySQL/MySQL Server 8.0/Uploads/providers_clean_data.csv'
INTO TABLE providers
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' ESCAPED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(Provider_ID, Name, Type, Address, City, Contact);

SHOW VARIABLES LIKE 'secure_file_priv';

SELECT ROW_COUNT() AS imported_rows;
SELECT * FROM providers LIMIT 10;

SELECT * FROM receivers LIMIT 10;