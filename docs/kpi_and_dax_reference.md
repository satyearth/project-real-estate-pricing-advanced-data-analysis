# Business KPIs and DAX Measures Reference

Concise catalog of residential real estate KPIs used in this analysis, alongside equivalent Power BI DAX measures for reporting reuse.

## 1. Core KPIs and Definitions

| KPI | Formula | Interpretation | Business Relevance |
|---|---|---|---|
| **Average Property Price** | $\frac{1}{n}\sum_{i=1}^{n} \text{Price}_i$ | Arithmetic mean asking price (PLN) | Sensitive to luxury tail; compare against median |
| **Median Property Price** | $Q_2(\text{Price})$ | Typical listing total price (PLN) | Primary affordability benchmark for buyers |
| **Average Price / m²** | $\frac{1}{n}\sum_{i=1}^{n} \frac{\text{Price}_i}{\text{Area}_i}$ | Simple mean unit price (PLN/m²) | Treats each listing equally |
| **Area-Weighted Price / m²** | $\frac{\sum \text{Price}_i}{\sum \text{Area}_i}$ | Market-value per total listed square meter | Reduces small-studio distortion |
| **District Price Premium (%)** | $\frac{\text{Median(psqm)}_d - \text{Median(psqm)}_{\text{city}}}{\text{Median(psqm)}_{\text{city}}} \times 100$ | Percentage premium (+) or discount (−) vs Kraków median | Identifies prime vs value sub-markets |
| **Price Variation (IQR & CV%)** | $\text{IQR} = Q_3 - Q_1$; $\text{CV} = \frac{s}{\bar{x}} \times 100$ | Dispersion of unit prices within a district/segment | Measures pricing heterogeneity and valuation risk |
| **Listing Distribution Share (%)** | $\frac{n_g}{N} \times 100$ | Share of active/unique inventory in district or size band | Highlights supply concentration |
| **Affordable vs Premium Share (%)** | `% ≤ P25` vs `% ≥ P75` of citywide `price_per_sqm` | Segment mix relative to Kraków quartiles | Supports targeting by buyer budget |
| **Amenity Price Difference** | $\text{Median(psqm)}_{\text{yes}} - \text{Median(psqm)}_{\text{no}}$ | Unadjusted unit-price gap associated with amenity | Initial screening only; control for age & location before pricing |
| **Estimated Gross Rental Yield (%)** | $\frac{\text{Median Rent/m²/mo} \times 12}{\text{Median Sale Price/m²}} \times 100$ | Annualized gross yield proxy (before costs, vacancy, tax) | Ranks districts for buy-to-let investors |
| **Price-to-Annual-Rent Ratio** | $\frac{\text{Median Sale Price/m²}}{\text{Median Rent/m²/mo} \times 12}$ | Implied payback years (gross) | Flags stretched vs balanced sub-markets |
| **Price Revision Rate (%)** | $\frac{\text{Listings with } P_{\text{last}} < P_{\text{first}}}{N} \times 100$ | Share of unique listings cutting asking price while active | Signals seller flexibility and market cooling |

## 2. Concise DAX Reference Measures

Assumes a star-schema model with `FactSaleListings` (unique non-relisted sales), `FactRentListings` (unique non-relisted rents), and `DimDistrict` (18 Kraków districts).

```dax
// --- Inventory ---
Unique Listings :=
DISTINCTCOUNT ( FactSaleListings[listing_id] )

Listing Share % :=
DIVIDE (
    [Unique Listings],
    CALCULATE ( [Unique Listings], ALL ( DimDistrict ) )
)

// --- Price Levels ---
Avg Property Price (PLN) :=
AVERAGE ( FactSaleListings[price_pln] )

Median Property Price (PLN) :=
MEDIAN ( FactSaleListings[price_pln] )

Avg Price per Sqm :=
AVERAGE ( FactSaleListings[price_per_sqm] )

Median Price per Sqm :=
MEDIAN ( FactSaleListings[price_per_sqm] )

Weighted Avg Price per Sqm :=
DIVIDE (
    SUM ( FactSaleListings[price_pln] ),
    SUM ( FactSaleListings[square_meters] )
)

// --- District Benchmarking ---
City Median Price per Sqm :=
CALCULATE (
    MEDIAN ( FactSaleListings[price_per_sqm] ),
    ALL ( DimDistrict )
)

District Price Premium % :=
DIVIDE (
    [Median Price per Sqm] - [City Median Price per Sqm],
    [City Median Price per Sqm]
)

Price per Sqm IQR :=
PERCENTILEX.INC ( FactSaleListings, FactSaleListings[price_per_sqm], 0.75 )
    - PERCENTILEX.INC ( FactSaleListings, FactSaleListings[price_per_sqm], 0.25 )

Price per Sqm CV % :=
DIVIDE (
    STDEVX.S ( FactSaleListings, FactSaleListings[price_per_sqm] ),
    [Avg Price per Sqm]
)

// --- Segmentation & Amenities ---
Affordable Segment Share % :=
DIVIDE (
    CALCULATE (
        [Unique Listings],
        LEFT ( FactSaleListings[price_segment], 10 ) = "Affordable"
    ),
    [Unique Listings]
)

Premium Segment Share % :=
DIVIDE (
    CALCULATE (
        [Unique Listings],
        LEFT ( FactSaleListings[price_segment], 7 ) = "Premium"
    ),
    [Unique Listings]
)

Parking Unit Price Diff :=
CALCULATE ( [Median Price per Sqm], FactSaleListings[has_parking_space] = TRUE () )
    - CALCULATE ( [Median Price per Sqm], FactSaleListings[has_parking_space] = FALSE () )

// --- Rental Yield (overlapping 2023-11 to 2024-06 window) ---
Median Monthly Rent per Sqm :=
CALCULATE (
    MEDIAN ( FactRentListings[price_per_sqm] ),
    FactRentListings[last_seen_month] >= "2023-11"
)

Est Gross Rental Yield % :=
VAR SalePsQM =
    CALCULATE (
        MEDIAN ( FactSaleListings[price_per_sqm] ),
        FactSaleListings[last_seen_month] >= "2023-11"
    )
RETURN
    DIVIDE ( [Median Monthly Rent per Sqm] * 12, SalePsQM )

Price to Annual Rent (Yrs) :=
DIVIDE ( 1, [Est Gross Rental Yield %] )

// --- Price Revisions ---
Price Drop Rate % :=
DIVIDE (
    CALCULATE ( [Unique Listings], FactSaleListings[had_price_drop] = TRUE () ),
    [Unique Listings]
)
```
