-- Gig Ledger database schema
-- Run with:  mysql -u root -p < schema.sql

CREATE DATABASE IF NOT EXISTS gig_ledger
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE gig_ledger;

CREATE TABLE IF NOT EXISTS gigs (
  id           VARCHAR(30)     PRIMARY KEY,
  sport        VARCHAR(20)     NOT NULL,       -- 'Track' or 'Baseball'
  event_date   DATE,
  event        VARCHAR(255),
  level        VARCHAR(100),
  location     VARCHAR(255),
  roles        JSON,                            -- e.g. ["Starter","Shot Put"]
  paid         BOOLEAN         NOT NULL DEFAULT FALSE,
  amount       DECIMAL(10,2)   DEFAULT 0,
  mileage      DECIMAL(10,1)   DEFAULT 0,
  tolls        BOOLEAN         DEFAULT FALSE,
  toll_amount  DECIMAL(10,2)   DEFAULT 0,
  check_no     VARCHAR(50),
  date_paid    DATE,
  innings      DECIMAL(4,1),
  separate_mileage BOOLEAN     NOT NULL DEFAULT FALSE,  -- true = mileage/tolls for this gig are tracked leg-by-leg in travel_legs instead
  notes        TEXT,
  created_at   TIMESTAMP       DEFAULT CURRENT_TIMESTAMP,
  updated_at   TIMESTAMP       DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

  INDEX idx_date (event_date),
  INDEX idx_sport (sport),
  INDEX idx_level (level),
  INDEX idx_paid (paid)
);

-- Saved locations per sport, used to auto-fill mileage/tolls when adding a gig
CREATE TABLE IF NOT EXISTS locations (
  id           INT AUTO_INCREMENT PRIMARY KEY,
  sport        VARCHAR(20)     NOT NULL,       -- 'Track' or 'Baseball'
  name         VARCHAR(255)    NOT NULL,
  mileage      DECIMAL(6,1)    DEFAULT 0,
  tolls        BOOLEAN         DEFAULT FALSE,
  toll_amount  DECIMAL(10,2)   DEFAULT 0,

  UNIQUE KEY uniq_sport_name (sport, name),
  INDEX idx_loc_sport (sport)
);

-- One-time expenses: gear, dues, food, lodging, one-off travel charges
CREATE TABLE IF NOT EXISTS expenses (
  id            VARCHAR(30)     PRIMARY KEY,
  expense_date  DATE,
  description   VARCHAR(255),
  amount        DECIMAL(10,2)   DEFAULT 0,
  category      VARCHAR(50),                    -- Travel, Gear, Food, Lodging, Dues, etc.
  seller        VARCHAR(255),
  event         VARCHAR(255),
  year          INT,
  notes         TEXT,

  INDEX idx_exp_year (year),
  INDEX idx_exp_category (category)
);

-- Leg-by-leg mileage for multi-day travel (e.g. drive to airport, hotel to venue, etc.)
CREATE TABLE IF NOT EXISTS travel_legs (
  id             VARCHAR(30)     PRIMARY KEY,
  leg_date       DATE,
  from_location  VARCHAR(255),
  to_location    VARCHAR(255),
  miles          DECIMAL(6,1)    DEFAULT 0,
  event          VARCHAR(255),
  year           INT,
  toll_amount    DECIMAL(10,2)   DEFAULT 0,

  INDEX idx_leg_year (year)
);
