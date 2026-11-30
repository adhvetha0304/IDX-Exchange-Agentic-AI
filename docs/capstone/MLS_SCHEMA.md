# MLS Schema Annotations

## Overview

The real estate assistant uses two MySQL tables:
rets_property for property listings and california_sold
for historical sales and comparable-property analysis.

The inspected schemas contain 126 and 46 columns respectively.

## 1. rets_property

| Field | Data type | Application usage |
|---|---|---|
| id | int | Internal listing identifier and embedding index reference |
| L_ListingID | varchar(255) | MLS listing identifier |
| L_DisplayId | varchar(255) | Listing display identifier |
| L_Address | varchar(100) | Property address |
| L_City | varchar(50) | City-based property filtering |
| L_State | varchar(50) | Reference metadata; not currently queried |
| L_Zip | varchar(20) | Postal code |
| L_Class | varchar(50) | Reference classification metadata |
| L_Type_ | varchar(50) | Property subtype filtering |
| L_Keyword2 | int | Bedroom count |
| LM_Dec_3 | decimal(4,1) | Bathroom count |
| LM_Int2_3 | int | Living area used in property searches |
| L_SystemPrice | int | Listing price and budget filtering |
| L_Remarks | mediumtext | Property descriptions and semantic embeddings |
| StandardStatus | varchar(32) | Active listing selection |
| DaysOnMarket | int | Listing market duration |
| PoolPrivateYN | varchar(50) | Private pool filtering |
| ViewYN | varchar(50) | Property view filtering |
| AssociationFee | int | HOA fee filtering |
| AssociationFeeFrequency | varchar(50) | Reference metadata; payment frequency not currently normalized |
| YearBuilt | int | Property age and semantic context |
| PhotoCount | int | Available property photo count |
| L_Photos | longtext | Photo information; attachment integration pending |
| ModificationTimestamp | datetime | Listing modification metadata |
| LivingAreaUnits | varchar(16) | Living area unit metadata |
| ArchitecturalStyle | varchar(128) | Additional descriptive metadata |
| PropertyCondition | varchar(64) | Additional property condition metadata |

## 2. california_sold

| Field | Data type | Application usage |
|---|---|---|
| ListingKey | bigint | Sold listing identifier |
| City | varchar(255) | Market and comparable-sale location |
| PostalCode | varchar(255) | ZIP-based market filtering |
| PropertyType | varchar(255) | Broad property classification |
| PropertySubType | varchar(255) | Comparable property subtype |
| UnparsedAddress | varchar(255) | Sold property address |
| ClosePrice | double | Median and average sold prices |
| ListPrice | double | List-to-close ratio calculation |
| OriginalListPrice | double | Original listing price reference |
| CloseDate | varchar(255) | Historical sales and reporting periods |
| LivingArea | double | Price per square foot and comparable selection |
| DaysOnMarket | bigint | Average market duration |
| BedroomsTotal | double | Comparable property characteristics |
| BathroomsTotalInteger | double | Comparable property characteristics |
| YearBuilt | double | Property construction year |
| StateOrProvince | varchar(255) | Reference metadata; not currently queried |
| PoolPrivateYN | varchar(255) | Additional comparable characteristics |
| ViewYN | varchar(255) | Additional comparable characteristics |
| AssociationFee | double | HOA information |

## 3. Agent field usage

### Property Search Agent

Uses location, listing status, property subtype, price,
bedrooms, bathrooms, living area and amenity filters.

### Market Statistics Agent

Uses closing prices, listing prices, living area,
days on market and closing dates from california_sold.

Active inventory is calculated from rets_property.

### Semantic Search Agent

Uses L_Remarks and structured listing characteristics
to construct property descriptions for local embeddings.

The internal id is used to associate embeddings with
individual listing records.

### Recommendation Agent

Combines semantic similarity with price, location,
bedroom count and living area.

Historical comparable sales provide an estimated
price assessment for recommended properties.

### RAG Agent

Uses indexed knowledge documents to retrieve real estate
definitions and supporting information.

The schema annotations describe application field usage
and are not a replacement for official Trestle metadata.

### Email and Communication

Use formatted property and market results returned by
the other agents. Direct database credentials are not
provided to the communication interface.

## 4. Market calculations

Median sale price:
Median of valid positive ClosePrice values.

Average price per square foot:
Mean of ClosePrice divided by LivingArea for valid
positive price and living-area values.

List-to-close ratio:
Mean of 100 multiplied by ClosePrice divided by ListPrice
for records with valid positive prices.

Days on market:
Mean of valid nonnegative DaysOnMarket values.

Comparable-sale assessment:
Uses residential sales from the same city within the
previous six months and within 20% of the listing's
living area. The mean sold price per square foot is
multiplied by the listing's living area to estimate
a reference property value. Exact property subtype
matching is not currently enforced.

## 5. Data quality observations

- The inspected tables do not report declared keys.
- The tested active listing snapshot contained 39,067 rows.
- Internal active listing identifiers were unique in that snapshot.
- Three duplicate MLS identifier groups were detected.
- Internal identifiers are therefore used for embedding storage.
- Most inspected fields permit NULL values.
- CloseDate is stored as text and requires date validation.
- Future-dated sales are excluded from historical reporting.
- Missing historical months are not interpreted as zero sales.
- Comparable-sale estimates are indicative, not formal appraisals.

## 6. Security

Database operations used by the assistant are intended
to be read-only and parameterized.

Credentials, raw MLS exports and local embedding indexes
are excluded from the repository.

Agent contact information is not needed for the core
search and analytics workflows and should not be exposed.

This document records schema metadata and application
field usage only. It contains no individual property records,
agent contact details or database credentials.

## 7. Field usage verification

The 46 annotated field entries were reviewed against the
property search, market statistics, semantic search and
recommendation source files.

Some fields are included for reference rather than active
application use. Textual references alone do not establish
that a field is used in every runtime query.

Official field definitions remain subject to verification
against the Trestle metadata documentation.
