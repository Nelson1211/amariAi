# Data Engineering Take-Home Project: Async Producer-Consumer Pipeline

## Overview

Build an asynchronous data ingestion pipeline using Python's `asyncio` library that implements a **producer-consumer pattern** to process US Harmonized Tariff Schedule (HTS) records.

The pipeline should:
- **Producer**: Read a JSON file and push records onto an `asyncio.Queue`
- **Consumers**: Multiple concurrent workers that pull records, transform them, and load into SQLite
- **Coordination**: Graceful shutdown when complete, with basic statistics (records processed, failed, elapsed time)

**Time Expectation:** 90 minutes

---

## Understanding the Data

The provided `hts_data_2025.json` contains approximately 30,000 records from the US Harmonized Tariff Schedule—the classification system US Customs uses to determine import duties.

### Sample Record

```json
{
  "htsno": "0101.30.00.00",
  "indent": "1",
  "description": "Asses",
  "superior": null,
  "units": ["No."],
  "general": "6.8%",
  "special": "Free (A+,AU,BH,CL,CO,D,E,IL,JO,KR,MA,OM,P,PA,PE,S,SG)",
  "other": "15%",
  "footnotes": [{"columns": ["general"], "value": "See 9903.88.15", "type": "endnote"}],
  "quotaQuantity": null,
  "additionalDuties": null
}
```

### Hierarchical Structure

The data forms a tree based on the `indent` field. Lower indent values are parents of higher indent values that follow them:

```
indent=0  "0101" Live horses, asses, mules and hinnies     ← Chapter
indent=1    ""   Horses:                                    ← Heading (superior=true)
indent=2      "0101.21.00" Purebred breeding animals        ← Subheading
indent=3        "0101.21.00.10" Males                       ← Statistical line
indent=3        "0101.21.00.20" Females                     ← Statistical line
indent=2      "0101.29.00" Other                            ← Subheading
indent=1    "0101.30.00.00" Asses                           ← Heading
indent=1    "0101.90" Other:                                ← Heading
indent=2      "0101.90.30.00" Imported for immediate slaughter
```

Records with `superior: "true"` are category headers (they group children but have no HTS code). Records with empty `htsno` are also grouping rows.

### Key Fields for Transformation

**Duty Rates** (`general` field) — appear in multiple formats:
- Percentage: `"6.8%"`, `"20%"`
- Specific: `"5.2¢/kg"`, `"$1.50/doz"`
- Free: `"Free"`
- Reference: `"See 9903.88.15"`

**Trade Programs** (`special` field) — contains duty rates for trade agreements:
- `"Free (A+,AU,BH,CL,CO,D,E,IL,JO,KR,MA,OM,P,PA,PE,S,SG)"`
- The codes in parentheses represent trade agreements (AU=Australia FTA, KR=Korea FTA, etc.)

### Data Quality Notes

- Some records have empty `htsno` (category headers)
- The field `addiitionalDuties` is a typo of `additionalDuties` (both may appear)
- `footnotes` can be `null` or an array
- Empty strings and `null` are used inconsistently for missing values