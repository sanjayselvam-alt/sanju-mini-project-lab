# CSV Sentinel — data-quality auditor

A read-only CSV inspection tool that reports missing required columns, blank cells, duplicate records, duplicate headers, and rows with the wrong number of columns.

## Requirements
- Python 3.10+
- Python standard library only

## Quick start
    python csv_sentinel.py sample.csv --required-column id --required-column email
    python csv_sentinel.py sample.csv --json

The tool never edits the source CSV. Exit code is 0 for a clean file, 1 when data-quality findings exist, and 2 for file/encoding/read errors. UTF-8 and UTF-8-BOM input are supported.

## Finding definitions
- Missing required columns: requested headers absent from the first row.
- Blank cells: a data row contains one or more empty/whitespace-only values.
- Duplicate rows: complete rows repeat after trimming and case-folding cell values.
- Malformed rows: a record has a different number of fields than the header, or CSV parsing fails.
- Duplicate headers: the header row contains a repeated non-empty name.

## Tests
    python -m unittest discover -s tests -v

## Author
Sanju · https://github.com/sanjayselvam-alt
