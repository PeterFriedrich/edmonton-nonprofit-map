"""Download the CRA List of Charities files this project uses.

    python src/download_cra.py

The 2024 list in full, and the Identification file of every earlier yearly
list back to 1990: the first list a charity is on stands in for its
registration year, which CRA's open data does not carry (data/DATA.md).

The Directors/Officers file holds personal names and is never downloaded
(docs/SPEC_map.md §6). Columns and quirks: data/DATA.md.
"""

import csv
import re
import sys
from pathlib import Path

from ckan_download import FileSpec, IngestError, run

API = "https://open.canada.ca/data/api/3/action/"
# One dataset per year; this is the 2024 list.
DATASET_ID = "80c00cdb-1358-415c-bb8b-0de7f12675b8"
LIST_YEAR = 2024
SOURCE = f"cra_charities_{LIST_YEAR}"

# The earlier yearly lists, each its own dataset. 1990 is the first CRA publishes.
HISTORY = {
    1990: "7c393ca2-c275-4c65-9b5a-083aec5bcfad",
    1991: "fa737c91-7fe4-4d0a-97cd-702ac2bffa45",
    1992: "c424c408-c446-4037-b881-4309a057922b",
    1993: "95f29cee-3530-4a47-aba6-1711dc12e76e",
    1994: "a378c7b6-cffa-420c-9a23-c57a292fb1cb",
    1995: "0d984e09-9d29-4427-aaea-10932ea644a8",
    1996: "7e6e075e-d850-4e33-bc74-2bedb4247083",
    1997: "7ddc811f-aa0e-41b2-acd9-ff1dcc86d807",
    1998: "51c68b86-33f0-46fe-9b51-0a786d0088f5",
    1999: "4ee0c993-2fb6-43ac-90c7-146cd4e64b86",
    2000: "a6f5a5f7-0a53-4319-9f03-e076e5f86c00",
    2001: "9bdf4776-61f2-48f3-9ce9-5efeb2669343",
    2002: "9a34aa10-3adc-4c23-a7c5-e57cb0a7cb9a",
    2003: "2fd1ba9b-ef22-4454-b652-c3b8b522dfc3",
    2004: "9f494834-fcec-48b7-b097-09ad4594a27b",
    2005: "fa621ca6-a66f-47a3-989d-f8aa5365905d",
    2006: "bfa37832-7dee-483d-8ef0-3f8f49e1f70a",
    2007: "4e703f3c-f319-446e-b8cc-85fd7f5b4461",
    2008: "44c8c671-7ff8-4f2e-911e-995a01eab2c7",
    2009: "bd2c9156-2bbe-43c9-b5fe-513e28b7af4e",
    2010: "76564bbf-4391-488a-8ea2-fe5025ee7f2d",
    2011: "8e4fbdda-f73e-4c49-b0f3-79b86d4a81fb",
    2012: "66217614-917b-4df9-a5c0-19760f318e23",
    2013: "49cb599c-03f6-4191-b8d3-fb5b8e35b218",
    2014: "0bb1fb56-74d0-47f4-b4b3-2b574229416d",
    2015: "73602f89-08fc-435b-880b-691bfbe96123",
    2016: "8940f53e-74e5-486c-b5ed-458a935d98aa",
    2017: "38a2cce2-3639-43f9-ab59-8097b202e57e",
    2018: "206f5517-12c3-40e0-9494-c75d2e410c64",
    2019: "21118663-1847-48ce-81ce-1ac7cff674c0",
    2020: "5577f7aa-7a96-4c59-bc01-47ad54203930",
    2021: "3e8a4d9f-9a12-4498-9a0b-a5c81d3281b4",
    2022: "b2acb3be-c720-4329-a8c0-d4d36c8db61e",
    2023: "05b3abd0-e70f-4b3b-a9c5-acc436bd15b6",
}
HISTORY_SOURCE = "cra_charities_{year}"

REFUSE = re.compile(r"director", re.I)

IDENT_COLUMNS = ["BN", "Category", "Sub Category", "Designation", "Legal Name", "Account Name",
                 "Address Line 1", "Address Line 2", "City", "Province", "Postal Code", "Country"]


def csv_check(required: list[str], unique: str | None = None, encoding: str = "utf-8"):
    """Row count of a CSV in this encoding that has the required columns."""
    def check(path: Path) -> int:
        seen: set[str] = set()
        rows = 0
        try:
            with open(path, encoding=encoding, newline="") as f:
                reader = csv.DictReader(f)
                missing = [c for c in required if c not in (reader.fieldnames or [])]
                if missing:
                    raise IngestError(f"{path.name}: missing columns {missing}")
                for row in reader:
                    rows += 1
                    if unique:
                        value = row[unique]
                        if not value:
                            raise IngestError(f"{path.name}: row {rows} has no {unique}")
                        if value in seen:
                            raise IngestError(f"{path.name}: {unique} {value} appears twice")
                        seen.add(value)
        except UnicodeDecodeError as err:
            raise IngestError(f"{path.name}: not {encoding} ({err})") from err
        return rows
    return check


FILES = {
    "ident.csv": FileSpec(r"^ident_\d{4}", csv_check(IDENT_COLUMNS, unique="BN")),
    "programs.csv": FileSpec(r"^new_ongoing_programs_\d{4}",
                             csv_check(["BN", "FPE", "Program Type", "Description"])),
    "general_info.csv": FileSpec(r"^financial_section_a_b_and_c_\d{4}", csv_check(["BN", "FPE"])),
    "financial.csv": FileSpec(r"^financial_d_and_schedule_6_\d{4}", csv_check(["BN", "FPE"])),
    "compensation.csv": FileSpec(r"^schedule_3_compensation_\d{4}", csv_check(["BN", "FPE"])),
    "weburl.csv": FileSpec(r"^weburl_\d{4}", csv_check(["BN/NE", "Contact URL"])),
    # Anchored so it can't match non_qualified_donees_<year>.
    "qualified_donees.csv": FileSpec(r"^qualified_donees_\d{4}",
                                     csv_check(["BN", "FPE", "Donee BN", "Total Gifts"])),
}

# Older lists have fewer columns (1990 has no Sub Category), and some are not
# UTF-8 (2009 has a Latin-1 byte). Only the ASCII BN column is read, so they are
# read as Latin-1, which decodes any byte.
HISTORY_ENCODING = "latin-1"
HISTORY_FILES = {"ident.csv": FileSpec(r"^ident_", csv_check(["BN"], unique="BN", encoding=HISTORY_ENCODING))}

JOBS = [(SOURCE, DATASET_ID, FILES)] + [
    (HISTORY_SOURCE.format(year=year), dataset_id, HISTORY_FILES)
    for year, dataset_id in sorted(HISTORY.items())]

if __name__ == "__main__":
    sys.exit(run(JOBS, API, __doc__.splitlines()[0], refuse=REFUSE))
