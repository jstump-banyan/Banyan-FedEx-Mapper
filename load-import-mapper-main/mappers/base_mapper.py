"""
base_mapper.py
--------------
Abstract base class for all carrier invoice → load import mappers.
Add new carriers by subclassing this and implementing transform().
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path

import pandas as pd

from utils.constants import LOAD_IMPORT_COLUMNS

logger = logging.getLogger(__name__)


class BaseMapper(ABC):
    """
    Subclass per carrier. Only transform() is mandatory.

    Usage:
        mapper = FedExMapper("invoice.xlsx")
        output_path = mapper.run("output/")
    """

    CARRIER: str = "UNKNOWN"

    def __init__(self, input_path: str | Path) -> None:
        self.input_path = Path(input_path)

    # ------------------------------------------------------------------
    # Public
    # ------------------------------------------------------------------

    def run(self, output_dir: str | Path = "output") -> Path:
        """Load → filter → transform → write CSV. Returns output path."""
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        raw = self._load()
        logger.info("Loaded %d rows from %s", len(raw), self.input_path.name)

        filtered = self._filter(raw)
        logger.info("%d rows after filtering", len(filtered))

        result = self.transform(filtered)

        # Ensure all 121 columns present, in correct order, blanks for anything missing
        for col in LOAD_IMPORT_COLUMNS:
            if col not in result.columns:
                result[col] = ""
        result = result[LOAD_IMPORT_COLUMNS]

        out_path = output_dir / f"{self.input_path.stem}_{self.CARRIER}_load_import.csv"
        result.to_csv(out_path, index=False)
        logger.info("Written: %s (%d rows)", out_path, len(result))
        return out_path

    # ------------------------------------------------------------------
    # Hooks — override in subclasses as needed
    # ------------------------------------------------------------------

    def _load(self) -> pd.DataFrame:
        """Read invoice file into a DataFrame. All values read as strings."""
        suffix = self.input_path.suffix.lower()
        if suffix in (".xlsx", ".xlsm"):
            return pd.read_excel(self.input_path, dtype=str)
        if suffix == ".xls":
            return pd.read_excel(self.input_path, engine="xlrd", dtype=str)
        if suffix == ".csv":
            return pd.read_csv(self.input_path, dtype=str)
        raise ValueError(f"Unsupported file type: {suffix}")

    def _filter(self, df: pd.DataFrame) -> pd.DataFrame:
        """Row-level filtering. Base is a no-op; subclasses override."""
        return df

    @abstractmethod
    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """Map raw invoice columns → load import columns."""
        ...

    # ------------------------------------------------------------------
    # Shared utilities
    # ------------------------------------------------------------------

    @staticmethod
    def _fmt_country(value: str) -> str:
        """Normalise ISO country codes to full names expected by ProShip."""
        mapping = {
            "US":  "United States",
            "USA": "United States",
            "CA":  "Canada",
            "CAN": "Canada",
            "AR":  "Argentina",
            "AU":  "Australia",
            "AT":  "Austria",
            "BS":  "Bahamas",
            "BE":  "Belgium",
            "BR":  "Brazil",
            "KY":  "Cayman Islands",
            "CL":  "Chile",
            "CN":  "China",
            "CO":  "Colombia",
            "CR":  "Costa Rica",
            "CY":  "Cyprus",
            "DK":  "Denmark",
            "DO":  "Dominican Republic",
            "EC":  "Ecuador",
            "EG":  "Egypt",
            "SV":  "El Salvador",
            "FI":  "Finland",
            "FR":  "France",
            "DE":  "Germany",
            "GR":  "Greece",
            "GU":  "Guam",
            "GT":  "Guatemala",
            "HN":  "Honduras",
            "HK":  "Hong Kong",
            "IN":  "India",
            "IL":  "Israel",
            "IT":  "Italy",
            "JP":  "Japan",
            "KW":  "Kuwait",
            "LB":  "Lebanon",
            "MY":  "Malaysia",
            "MX":  "Mexico",
            "NL":  "Netherlands",
            "NZ":  "New Zealand",
            "PE":  "Peru",
            "PA":  "Panama",
            "PH":  "Phillipines",
            "PL":  "Poland",
            "PT":  "Portugal",
            "PR":  "Puerto Rico",
            "SA":  "Saudi Arabia",
            "SG":  "Singapore",
            "ZA":  "South Africa",
            "KR":  "South Korea",
            "ES":  "Spain",
            "SE":  "Sweden",
            "CH":  "Switzerland",
            "PF":  "Tahiti French Polynesia",
            "TW":  "Taiwan",
            "TN":  "Tunisia",
            "AE":  "United Arab Emirates",
            "GB":  "United Kingdom",
            "UY":  "Uruguay",
            "VE":  "Venezuela",
            "VI":  "Virgin Islands",
            "HU":  "Hungary",
            "KZ":  "Kazakhstan",
            "RU":  "Russia",
            "BB":  "Barbados",
            "VN":  "Vietnam",
            "IE":  "Ireland",
            "TH":  "Thailand",
            "TR":  "Turkey",
        }
        v = str(value).strip().upper()
        return mapping.get(v, value)  # pass through if not in map

    @staticmethod
    def _fmt_date(value: str) -> str:
        """
        Normalise any recognisable date string or datetime to MM/DD/YYYY.
        Returns the original string unchanged if it cannot be parsed,
        rather than silently dropping data.
        """
        if not value or str(value).strip() in ("", "nan", "NaT", "None"):
            return ""
        # Already a datetime object (openpyxl may return these)
        if hasattr(value, "strftime"):
            return value.strftime("%m/%d/%Y")
        s = str(value).strip()
        for fmt in ("%m/%d/%Y", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%m-%d-%Y"):
            try:
                return datetime.strptime(s, fmt).strftime("%m/%d/%Y")
            except ValueError:
                continue
        logger.warning("Could not parse date value: %r — passing through as-is", value)
        return s

    @staticmethod
    def _safe_col(df: pd.DataFrame, col_name: str) -> pd.Series:
        """
        Return a column by name as a clean string Series.
        Returns a blank Series if the column does not exist in this file variant.

        Handles the dtype=str loading quirk where pandas converts actual blank/NaN
        cells to the literal string "nan" — we normalise those back to empty string.
        """
        if col_name in df.columns:
            result = df[col_name].fillna("").astype(str).str.strip()
            return result.where(result.ne("nan"), "")
        return pd.Series([""] * len(df), index=df.index)