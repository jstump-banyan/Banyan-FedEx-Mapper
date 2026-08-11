"""
fedex_mapper.py
Auto-detects two FedEx invoice format families:

  STANDARD (Shipment Tracking Number column present):
    Service: text description in 'Service Description'

  EDI/LEGACY (Tracking Number column, no Shipment prefix):
    Service: FSMS numeric/alpha code in 'Svc' column
    Dates:   YYYYMMDD integers
    Country: 2-letter codes in Cntry1 / Cntry2
"""

from __future__ import annotations
import logging
import pandas as pd
from mappers.base_mapper import BaseMapper
from utils.constants import (
    FEDEX_SERVICE_MAP,
    FEDEX_SKIP_SERVICES,
    FEDEX_CODE_SKIP,
    FEDEX_CODE_SIMPLE,
    FEDEX_CODE_DUAL,
)

logger = logging.getLogger(__name__)

# Standard format columns
S_TRACKING      = "Shipment Tracking Number"
S_INVOICE       = "Invoice Number"
S_SHIP_DATE     = "Shipment Date (mm/dd/yyyy)"
S_SERVICE_DESC  = "Service Description"
S_RATED_WEIGHT  = "Shipment Rated Weight (Pounds)"
S_RATED_WEIGHT2 = "Shipment Rated Weight"
S_SHIPPER_CO    = "Shipper Company Name"
S_SHIPPER_ADDR  = "Shipper Address"
S_SHIPPER_CITY  = "Shipper City"
S_SHIPPER_STATE = "Shipper State/Province"
S_SHIPPER_ZIP   = "Shipper Postal Code"
S_SHIPPER_CNTRY = "Shipper Country/Territory"
S_CONSIG_CO     = "Recipient Company Name"
S_CONSIG_NAME   = "Recipient Name"
S_CONSIG_ADDR   = "Recipient Address"
S_CONSIG_CITY   = "Recipient City"
S_CONSIG_STATE  = "Recipient State/Province"
S_CONSIG_ZIP    = "Recipient Postal Code"
S_CONSIG_CNTRY  = "Recipient Country/Territory"
S_DIM_LENGTH    = "Dimmed Length (cm)"
S_DIM_LENGTH2   = "Dimmed Length"
S_DIM_WIDTH     = "Dimmed Width (cm)"
S_DIM_WIDTH2    = "Dimmed Width"
S_DIM_HEIGHT    = "Dimmed Height (cm)"
S_DIM_HEIGHT2   = "Dimmed Height"

# EDI format columns
E_TRACKING      = "Tracking Number"
E_INVOICE       = "Invoice Number"
E_SHIP_DATE     = "Ship Date"
E_SERVICE_CODE  = "Svc"
E_WEIGHT        = "Bill Wt"
E_SHIPPER_CO    = "Shipper Company"
E_SHIPPER_NAME  = "Shipper Name"
E_SHIPPER_ADDR  = "Shipper Address 1"
E_SHIPPER_CITY  = "Shipper City"
E_SHIPPER_STATE = "ST"
E_SHIPPER_ZIP   = "Postal"
E_SHIPPER_CNTRY = "Cntry1"
E_CONSIG_CO     = "Recipient Company"
E_CONSIG_NAME   = "Recipient Name"
E_CONSIG_ADDR   = "Recipient Address 1"
E_CONSIG_CITY   = "Recipient City"
E_CONSIG_STATE  = "ST2"
E_CONSIG_ZIP    = "Postal2"
E_CONSIG_CNTRY  = "Cntry2"
E_DIM_LENGTH    = "Length"
E_DIM_WIDTH     = "Width"
E_DIM_HEIGHT    = "Height"


class FedExMapper(BaseMapper):
    CARRIER = "FEDEX"

    @staticmethod
    def _is_edi(df: pd.DataFrame) -> bool:
        return E_TRACKING in df.columns and S_TRACKING not in df.columns

    # ------------------------------------------------------------------
    # Service code resolution (EDI format)
    # ------------------------------------------------------------------

    @staticmethod
    def resolve_edi_service(code: str, shipper_country: str, consignee_country: str) -> str | None:
        """
        Resolve an FSMS code to a ProShip service name.
        Returns None  → skip this row entirely.
        Returns ""    → unknown code, include row but leave service blank + warn.
        Returns str   → valid ProShip service name.

        Both countries should be already-normalised full names (e.g. 'United States').

        Dual-meaning code logic:
          Code 20 — Express Saver only if intra-US (US→US), Ground for everything else
          Codes 01, 03, 06 — domestic service if shipper == consignee country,
                              international service if they differ
        """
        if code in FEDEX_CODE_SKIP:
            return None
        if code in FEDEX_CODE_SIMPLE:
            return FEDEX_CODE_SIMPLE[code]
        if code in FEDEX_CODE_DUAL:
            domestic_val, intl_val = FEDEX_CODE_DUAL[code]
            if code == "20":
                # Express Saver only for intra-US; everything else is Ground
                is_intra_us = (shipper_country == "United States"
                               and consignee_country == "United States")
                return domestic_val if is_intra_us else intl_val
            else:
                # Domestic if same country, international if countries differ
                is_domestic = shipper_country == consignee_country
                return domestic_val if is_domestic else intl_val
        return ""  # unknown

    # ------------------------------------------------------------------
    # Filter
    # ------------------------------------------------------------------

    def _filter(self, df: pd.DataFrame) -> pd.DataFrame:
        if self._is_edi(df):
            return self._filter_edi(df)
        return self._filter_standard(df)

    def _filter_standard(self, df: pd.DataFrame) -> pd.DataFrame:
        service = self._safe_col(df, S_SERVICE_DESC)
        skip_mask = service.isin(FEDEX_SKIP_SERVICES)
        if skip_mask.any():
            logger.info("Skipped %d rows with excluded service types: %s",
                        skip_mask.sum(), list(service[skip_mask].unique()))
        df = df[~skip_mask].reset_index(drop=True)
        return self._drop_missing_address(df,
            [S_SHIPPER_ADDR, S_SHIPPER_CITY, S_SHIPPER_ZIP, S_SHIPPER_CNTRY,
             S_CONSIG_ADDR,  S_CONSIG_CITY,  S_CONSIG_ZIP,  S_CONSIG_CNTRY])

    def _filter_edi(self, df: pd.DataFrame) -> pd.DataFrame:
        # Normalise code: strip decimal suffix ("20.0" → "20"), uppercase
        raw = self._safe_col(df, E_SERVICE_CODE)
        normalised = raw.map(self._normalise_code)

        skip_mask = normalised.isin(FEDEX_CODE_SKIP)
        if skip_mask.any():
            logger.info("Skipped %d EDI rows with excluded service codes: %s",
                        skip_mask.sum(), list(normalised[skip_mask].unique()))
        df = df[~skip_mask].reset_index(drop=True)
        return self._drop_missing_address(df,
            [E_SHIPPER_ADDR, E_SHIPPER_CITY, E_SHIPPER_ZIP, E_SHIPPER_CNTRY,
             E_CONSIG_ADDR,  E_CONSIG_CITY,  E_CONSIG_ZIP,  E_CONSIG_CNTRY])

    def _drop_missing_address(self, df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
        drop_mask = pd.Series(False, index=df.index)
        for c in cols:
            drop_mask |= self._safe_col(df, c).eq("")
        if drop_mask.any():
            tracking_col = E_TRACKING if E_TRACKING in df.columns else S_TRACKING
            dropped = self._safe_col(df, tracking_col)[drop_mask].tolist()
            logger.warning("Dropped %d rows with missing required address fields. "
                           "Tracking numbers: %s", drop_mask.sum(), dropped)
        return df[~drop_mask].reset_index(drop=True)

    # ------------------------------------------------------------------
    # Transform
    # ------------------------------------------------------------------

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        if self._is_edi(df):
            logger.info("Detected EDI/legacy invoice format")
            return self._transform_edi(df)
        logger.info("Detected standard invoice format")
        return self._transform_standard(df)

    def _transform_standard(self, df: pd.DataFrame) -> pd.DataFrame:
        def col(n): return self._safe_col(df, n)
        out = pd.DataFrame(index=df.index)

        tracking = col(S_TRACKING)
        out["Load #"]             = tracking
        out["Tracking Number(s)"] = tracking
        out["Invoice ID#"]        = col(S_INVOICE)
        out = self._apply_hardcoded(out)

        shipper_co = col(S_SHIPPER_CO).where(col(S_SHIPPER_CO).ne(""), "Shipper")
        out["Shipper Name"]          = shipper_co
        out["Shipper Location Name"] = shipper_co
        out["Shipper Address 1"]     = col(S_SHIPPER_ADDR)
        out["Shipper City"]          = col(S_SHIPPER_CITY)
        out["Shipper State"]         = col(S_SHIPPER_STATE)
        out["Shipper Zip"]           = col(S_SHIPPER_ZIP)
        out["Shipper Country"]       = col(S_SHIPPER_CNTRY).map(self._fmt_country)

        consig_co   = col(S_CONSIG_CO)
        consig_name = col(S_CONSIG_NAME)
        consig = consig_co.where(consig_co.ne(""), consig_name).where(
            consig_co.ne("") | consig_name.ne(""), "Consignee")
        out["Consignee Name"]          = consig
        out["Consignee Location Name"] = consig
        out["Consignee Address 1"]     = col(S_CONSIG_ADDR)
        out["Consignee City"]          = col(S_CONSIG_CITY)
        out["Consignee State"]         = col(S_CONSIG_STATE)
        out["Consignee Zip"]           = col(S_CONSIG_ZIP)
        out["Consignee Country"]       = col(S_CONSIG_CNTRY).map(self._fmt_country)
        out = self._default_intl_state(out)

        out["Pick Up Date"] = col(S_SHIP_DATE).map(self._fmt_date)

        weight_raw = col(S_RATED_WEIGHT)
        if weight_raw.eq("").all():
            weight_raw = col(S_RATED_WEIGHT2)
        weight = pd.to_numeric(weight_raw, errors="coerce").fillna(0)
        out["Product Weight"] = weight.where(weight > 0, 1).astype(str)

        out["Length"] = col(S_DIM_LENGTH) if col(S_DIM_LENGTH).ne("").any() else col(S_DIM_LENGTH2)
        out["Width"]  = col(S_DIM_WIDTH)  if col(S_DIM_WIDTH).ne("").any()  else col(S_DIM_WIDTH2)
        out["Height"] = col(S_DIM_HEIGHT) if col(S_DIM_HEIGHT).ne("").any() else col(S_DIM_HEIGHT2)

        raw_service = col(S_SERVICE_DESC)
        out["Awarded Carrier Service"] = raw_service.map(
            lambda v: FEDEX_SERVICE_MAP.get(v, ""))
        unmapped = raw_service[raw_service.ne("") & ~raw_service.isin(FEDEX_SERVICE_MAP)].unique()
        if len(unmapped):
            logger.warning("Unmapped service descriptions (service left blank): %s", list(unmapped))

        return out

    def _transform_edi(self, df: pd.DataFrame) -> pd.DataFrame:
        def col(n): return self._safe_col(df, n)
        out = pd.DataFrame(index=df.index)

        tracking = col(E_TRACKING)
        out["Load #"]             = tracking
        out["Tracking Number(s)"] = tracking
        out["Invoice ID#"]        = col(E_INVOICE)
        out = self._apply_hardcoded(out)

        shipper_co   = col(E_SHIPPER_CO)
        shipper_name = col(E_SHIPPER_NAME)
        shipper = shipper_co.where(shipper_co.ne(""), shipper_name).where(
            shipper_co.ne("") | shipper_name.ne(""), "Shipper")
        out["Shipper Name"]          = shipper
        out["Shipper Location Name"] = shipper
        out["Shipper Address 1"]     = col(E_SHIPPER_ADDR)
        out["Shipper City"]          = col(E_SHIPPER_CITY)
        out["Shipper State"]         = col(E_SHIPPER_STATE)
        out["Shipper Zip"]           = col(E_SHIPPER_ZIP)
        out["Shipper Country"]       = col(E_SHIPPER_CNTRY).map(self._fmt_country)

        consig_co   = col(E_CONSIG_CO)
        consig_name = col(E_CONSIG_NAME)
        consig = consig_co.where(consig_co.ne(""), consig_name).where(
            consig_co.ne("") | consig_name.ne(""), "Consignee")
        out["Consignee Name"]          = consig
        out["Consignee Location Name"] = consig
        out["Consignee Address 1"]     = col(E_CONSIG_ADDR)
        out["Consignee City"]          = col(E_CONSIG_CITY)
        out["Consignee State"]         = col(E_CONSIG_STATE)
        out["Consignee Zip"]           = col(E_CONSIG_ZIP)
        out["Consignee Country"]       = col(E_CONSIG_CNTRY).map(self._fmt_country)
        out = self._default_intl_state(out)

        out["Pick Up Date"] = col(E_SHIP_DATE).map(self._fmt_date_yyyymmdd)

        weight = pd.to_numeric(col(E_WEIGHT), errors="coerce").fillna(0)
        out["Product Weight"] = weight.where(weight > 0, 1).astype(str)

        out["Length"] = col(E_DIM_LENGTH)
        out["Width"]  = col(E_DIM_WIDTH)
        out["Height"] = col(E_DIM_HEIGHT)

        # Service resolution with origin/destination country pair
        raw_code      = col(E_SERVICE_CODE).map(self._normalise_code)
        shipper_cntry  = out["Shipper Country"]    # already normalised above
        consig_cntry   = out["Consignee Country"]  # already normalised above

        services  = []
        unknown   = []
        for code, ship_c, consig_c in zip(raw_code, shipper_cntry, consig_cntry):
            result = self.resolve_edi_service(code, ship_c, consig_c)
            if result is None:
                services.append("")
            elif result == "":
                services.append("")
                unknown.append(code)
            else:
                services.append(result)

        out["Awarded Carrier Service"] = services
        if unknown:
            logger.warning("Unrecognised EDI service codes (service left blank): %s",
                           list(set(unknown)))

        return out

    # ------------------------------------------------------------------
    # Shared helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _normalise_code(value: str) -> str:
        """Strip decimal suffix and uppercase: '20.0' → '20', 'ec' → 'EC'."""
        v = str(value).strip().upper()
        if "." in v:
            try:
                v = str(int(float(v)))
            except ValueError:
                pass
        return v

    @staticmethod
    def _apply_hardcoded(out: pd.DataFrame) -> pd.DataFrame:
        out["I Am The (Shipper, Consignee, or ThirdParty)"] = "Shipper"
        out["Pay Type (Collect or Prepaid)"]                = "Prepaid"
        out["Account Number"]       = "PRSP"
        out["Awarded Carrier SCAC"] = "PRSP"
        out["Dispatch Y/N"]         = "N"
        out["Class"]                = "50"
        out["Product Qty"]          = "1"
        out["Shipping Qty"]         = "1"
        out["Product Package Type"] = "Boxes"
        out["Shipping PackageType"] = "Boxes"
        out["Shipping Mode"]        = "PARCEL"
        out["Equipment Type"]       = "Van-standard trailer"
        out["Raw Charge"]           = "0.01"
        out["Carrier Charge"]       = "0.01"
        out["Customer Charge"]      = "0.01"
        return out

    @staticmethod
    def _default_intl_state(out: pd.DataFrame) -> pd.DataFrame:
        domestic = {"United States", "Canada"}
        for state_f, country_f in [("Shipper State", "Shipper Country"),
                                    ("Consignee State", "Consignee Country")]:
            is_intl  = ~out[country_f].isin(domestic)
            is_blank = out[state_f].eq("")
            out[state_f] = out[state_f].where(~(is_intl & is_blank), "AA")
        return out

    @staticmethod
    def _fmt_date_yyyymmdd(value: str) -> str:
        if not value or str(value).strip() in ("", "nan", "NaT", "None"):
            return ""
        s = str(value).strip()
        if "." in s:
            s = s.split(".")[0]
        if len(s) == 8:
            try:
                from datetime import datetime
                return datetime.strptime(s, "%Y%m%d").strftime("%m/%d/%Y")
            except ValueError:
                pass
        from mappers.base_mapper import BaseMapper
        return BaseMapper._fmt_date(value)