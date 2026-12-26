# Features

## Calculations
Difference, percentage change, sum, average, minimum, maximum and closest value, computed with decimal arithmetic.

- Named values such as `v=1 and v=4`, taken from table rows or text written like `v = 1 ... -14.2 dB`.
- Whole-column aggregates over one table with no missing middle rows; total rows are skipped.
- Different units or conflicting values cause an abstention.

Not supported: evaluating formulas printed in a document, filtered subsets, and values phrased in other ways. Such questions go to Gemini, whose arithmetic is not checked by code. A table missing its last rows cannot be detected.

## Sections
Overview, Document Library, Research Workspace, AI Research (two or more documents), Analytics, Settings.
