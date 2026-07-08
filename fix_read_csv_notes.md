## Why `pd.read_csv("pharma_source_to_target_mapping.csv")` raises `ParserError`
The CSV contains SQL snippets like:
`TO_CHAR(src.LAB_TEST_DT, 'YYYY-MM-DD"T"HH24:MI')`
These include embedded quotes (e.g., `"`) and also single quotes. If pandas encounters malformed quoting, it can throw `pandas.errors.ParserError`.

## Recommended quick fix
Use python engine + explicit quoting rules:

```python
import pandas as pd

path = "pharma_source_to_target_mapping.csv"

df = pd.read_csv(
    path,
    engine="python",
    sep=",",
    quotechar='"',
    escapechar='\\',
    doublequote=True,
    on_bad_lines="skip"  # or 'warn'
)
```

## Better fix (robust)
Re-write the CSV using the generator (`generate_excel.py`) which uses `csv.DictWriter` (proper escaping) and then re-read.

```python
python generate_excel.py
# then read the regenerated CSV (if you add one) or read the xlsx.
```

## If you want me to patch the notebook/code
Point me to the exact cell in `pharma.ipynb` where you call `pd.read_csv`.
