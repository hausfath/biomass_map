#!/usr/bin/env python3
"""
Shared BiCRS recommendation core — pathway constants, the decision tree, KPI scoring,
CDR-potential math, ranking, rationale/caveat text, and geometry helpers.

Imported by both the global engine (scripts/build_recommendations.py) and the US
county engine (scripts/us/build_us_recommendations.py) so the two never diverge and
docs/RECOMMENDATION_LOGIC.md stays accurate for both. The *inputs* differ (each engine
computes storage_access / density its own way); the logic that turns those inputs into a
recommendation lives here.
"""

import json
import math
import os

_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "data", "processed")

# --------------------------------------------------------------------------
# Pathway constants (thesis sec 2.1 / ENGINE_SPEC.md)
# --------------------------------------------------------------------------
ODT_TO_CO2 = 1.47  # tCO2 per oven-dry-ton of biomass carbon basis

# AD + CCS efficiencies, derived (not asserted) on the engine's feed basis: the fraction of the
# feed's dry-matter carbon (manure/biosolids odt x ODT_TO_CO2) that ends up captured and stored.
# Representative dairy slurry: FNR 17 Nm3 CH4 per t fresh matter at ~9% dry matter (range 8-10%),
# biogas 57% CH4 (55-60%). Slurry converts only ~45% of its carbon to biogas (much is lignin that
# stays in the digestate), so:
#   RNG variant   (upgrade to biomethane, sell it, capture the upgrading-vent CO2):  ~0.18
#   all-carbon    (combust the biogas on site / fuel cell, capture all its carbon):   ~0.40
# Frontier's POV table gives ~30% (traditional, RNG) and ~44% (fuel cell) with no feedstock
# basis; 30% matches crop feedstock (maize converts far more of its carbon), not slurry. The POV
# values are run as a sensitivity test (docs/METHODOLOGY.md). Methane slip is a debit on top
# (~12% of captured CO2 per 1% CH4 lost, GWP100) and is surfaced in cons, not in the coefficient.
AD_SLURRY_CH4_NM3_PER_T_FM = 17.0
AD_SLURRY_DM_FRAC = 0.09
AD_BIOGAS_CH4_FRAC = 0.57
AD_CO2_KG_PER_NM3 = 1.977
AD_CAPTURE_VENT = 0.95     # upgrading-vent CO2 is near-pure; capture/compression losses only
AD_CAPTURE_FLUE = 0.90     # post-combustion / fuel-cell capture of all biogas carbon
_ad_ch4 = AD_SLURRY_CH4_NM3_PER_T_FM / AD_SLURRY_DM_FRAC                  # Nm3 CH4 per odt
_ad_co2 = _ad_ch4 * (1 - AD_BIOGAS_CH4_FRAC) / AD_BIOGAS_CH4_FRAC        # Nm3 CO2 per odt
AD_EFF_RNG = round(_ad_co2 * AD_CO2_KG_PER_NM3 / 1000 / ODT_TO_CO2 * AD_CAPTURE_VENT, 2)
AD_EFF_ALLC = round((_ad_ch4 + _ad_co2) * AD_CO2_KG_PER_NM3 / 1000 / ODT_TO_CO2
                    * AD_CAPTURE_FLUE, 2)
# Carbon left in the digestate = feed carbon not converted to biogas (same derivation, so the
# biogas + digestate split always sums to the feed): ~0.55 of slurry feed C.
AD_BIOGAS_C_SHARE = (_ad_ch4 + _ad_co2) * AD_CO2_KG_PER_NM3 / 1000 / ODT_TO_CO2
DIGESTATE_C_SHARE = 1 - AD_BIOGAS_C_SHARE
# Digestate injection transport: on the same as-injected solids basis the engine assumes for raw
# manure slurry (transport_common.SLURRY_MASS_BY_FEEDSTOCK), mass per tCO2 scales with carbon per
# unit dry matter. Digestion removes ~45% of the carbon (as VS) but none of the ash, so digestate
# DM carries less carbon than raw slurry DM. Assumes slurry DM 20% ash.
AD_SLURRY_ASH_FRAC_DM = 0.20
_raw_c_per_dm = 1.0                                         # normalised raw-slurry C per DM
_dig_c_per_dm = DIGESTATE_C_SHARE / (AD_SLURRY_ASH_FRAC_DM
                                     + (1 - AD_SLURRY_ASH_FRAC_DM) * DIGESTATE_C_SHARE)
DIGESTATE_SLURRY_MASS_RATIO = round(_raw_c_per_dm / _dig_c_per_dm, 2)   # ~1.16x raw slurry

# --- Counterfactual debits for pathways that take manure/biosolids carbon off the land -------
# (docs/ad_research/digestate_injection_soil_carbon.md; METHODOLOGY "Soil-carbon and fertilizer
# debits"). Expressed, like cdr_efficiency, as a fraction of the feed carbon (feed CO2 basis).
# SOC forgone: share of applied DIGESTATE carbon still in soil after H years, Yasso07 (Tampio et
# al. 2024: 48-50% at 5 yr, 20-27% at 25 yr, 3-4% at 100 yr; interpolated 15 yr 34%, 50 yr 13%).
SOC_RETENTION_DIGESTATE = {15: 0.34, 50: 0.13, 100: 0.035}
SOC_HORIZON_YR = 50          # central (Isometric feedstock-module fallback); 15 / 100 sensitivity
# Raw slurry vs digestate retention per unit FEED carbon: Tampio 2024 stable-C shares, 26% (raw
# manure + straw) vs 21-23% (digested) -> 1.18 (Thomsen 2013 ~1.0; Karki 2013 Daisy up to ~2).
RAW_TO_DIGESTATE_SOC_RATIO = 1.18
# Fertilizer replacement: manure N per feed C (C/N ~8.6), mineral-fertilizer equivalence (MFE),
# fertilizer PRODUCTION emissions only (field N2O excluded: IPCC applies the same EF to manure and
# synthetic N). N EF: Hoxha & Christensen 2019 (IFS 805) ammonium nitrate, EU avg 3.32, N America
# 6.71 kg CO2e/kg N (non-European regions use 6.71). P2O5 = 0.4 x N mass at ~1.2 kg CO2e/kg
# (unverified). Zero in nutrient-surplus regions (no replacement needed; Isometric module 8.2).
FERT_N_PER_FEED_C = 0.116
FERT_MFE = {"raw": 0.45, "digestate": 0.60}
FERT_N_EF = {"europe": 3.32, "other": 6.71}
FERT_P2O5_PER_N = 0.4
FERT_P2O5_EF = 1.2
C_TO_CO2 = 44.0 / 12.0
EUROPE_ISO3 = {
    "AUT", "BEL", "BGR", "HRV", "CYP", "CZE", "DNK", "EST", "FIN", "FRA", "DEU", "GRC", "HUN",
    "IRL", "ITA", "LVA", "LTU", "LUX", "MLT", "NLD", "POL", "PRT", "ROU", "SVK", "SVN", "ESP",
    "SWE", "GBR", "NOR", "CHE", "ISL",
}

PATHWAYS = {
    "beccs": {
        "label": "BECCS (heat/electricity)",
        "cdr_efficiency": 0.80,
        "cost_band": "$200-225",
        "co_product": "energy",
        "needs_geologic_storage": True,
    },
    "beccs_pp": {
        "label": "BECCS pulp & paper",
        "cdr_efficiency": 0.80,
        "cost_band": "$200-225",
        "co_product": "energy/none",
        "needs_geologic_storage": True,
    },
    "wte_ccs": {
        "label": "WtE + CCS",
        "cdr_efficiency": 0.55,
        "cost_band": "~$100-200",
        "co_product": "energy",
        "needs_geologic_storage": True,
    },
    "lfg_ccs": {
        # Combust collected landfill gas (or its tail gas) and capture the ~100%-biogenic CO2.
        # Efficiency is expressed as the share of the COLLECTED-gas biogenic carbon captured &
        # stored; uncollected fugitive methane (collection ~75%) is outside it and is the big
        # asterisk on the removal claim. Methane avoidance is a co-benefit, NOT counted as CDR.
        "label": "Landfill gas + CCS",
        # Conservative: capture of the collected gas is high (~90%), but only a fraction of the
        # landfill's lifetime biogenic carbon is ever collected (collection ~75%, and much carbon
        # never becomes gas) and additionality vs flaring is a question — so we credit ~0.52 of the
        # collected-gas CO2 as durable removal. This keeps it BELOW WtE+CCS (0.55, which combusts the
        # whole waste stream), so a WtE retrofit leads where one exists; LFG+CCS leads the (common)
        # no-WtE-but-large-landfill case.
        "cdr_efficiency": 0.52,
        "cost_band": "$100-200",
        "co_product": "energy",
        "needs_geologic_storage": True,
    },
    "lfg_rng_ccs": {
        # Upgrade landfill gas to pipeline RNG and capture the near-pure CO2 the upgrading already
        # vents (cheap capture). Only that separated CO2 is removal; the RNG carbon is combusted
        # downstream (avoidance), so the CDR share is capped — like AD+CCS.
        "label": "Landfill-gas RNG + CCS",
        "cdr_efficiency": 0.33,
        "cost_band": "$80-180",
        "co_product": "low-C fuel",
        "needs_geologic_storage": True,
    },
    "injection": {
        "label": "Biomass waste injection",
        "cdr_efficiency": 0.90,
        "cost_band": "$125-285",
        "co_product": "PFAS destruction",
        "needs_geologic_storage": True,
    },
    "bio_oil": {
        "label": "Bio-oil (pyrolysis)",
        "cdr_efficiency": 0.65,   # 2026 update per Charm feedback (was 0.45): improved pyrolysis
                                  # bio-oil carbon yield to durable sequestration.
        "cost_band": "$140-360",
        "co_product": "biochar/nutrients",
        "needs_geologic_storage": False,
    },
    "bio_oil_htl": {
        # Hydrothermal liquefaction — for WET biomass (manure/biosolids). Handles wet feedstock
        # without drying; densifies it into a stable bio-crude that is injected into a well.
        "label": "Bio-oil (hydrothermal liquefaction)",
        "cdr_efficiency": 0.50,
        "cost_band": "$200-400",
        "co_product": "nutrients",
        "needs_geologic_storage": False,
    },
    "burial": {
        "label": "Biomass burial",
        "cdr_efficiency": 0.90,
        "cost_band": "<$100-150",
        "co_product": "none",
        "needs_geologic_storage": False,
    },
    "ad_ccs": {
        # Digest, then combust the biogas on site (CHP engine / fuel cell) and capture ALL its
        # carbon (the Reverion-style fuel-cell case in the POV). Retrofits a CHP digester.
        "label": "AD + CCS (all biogas carbon)",
        "cdr_efficiency": AD_EFF_ALLC,
        "cost_band": "$145-300",         # POV (fuel-cell AD+CCS row)
        "co_product": "energy",
        "needs_geologic_storage": True,
    },
    "ad_rng_ccs": {
        # Digest, upgrade to biomethane (RNG, sold) and capture the near-pure CO2 the upgrading
        # already vents. Only that separated CO2 is removal; the RNG carbon is combusted
        # downstream (avoidance, not CDR). Retrofits an upgrading (biomethane) plant.
        "label": "AD RNG + CCS (upgrading CO₂)",
        "cdr_efficiency": AD_EFF_RNG,
        "cost_band": "$80-180",          # not costed in the POV; by analogy to LFG-RNG+CCS
                                         # (same upgrading-vent capture)
        "co_product": "low-C fuel",
        "needs_geologic_storage": True,
    },
    # AD + CCS + digestate injection: as the parent AD variant, but the digestate (~55% of the feed
    # carbon) is injected into geologic storage (biomass-injection site) instead of being spread.
    # Gross efficiency = parent capture + digestate C x the injection process factor; the cost band
    # and transport are carbon-weighted blends of the parent and injection (filled in below).
    "ad_rng_ccs_inj": {
        "label": "AD RNG + CCS + digestate injection",
        "co_product": "low-C fuel",
        "needs_geologic_storage": True,
    },
    "ad_ccs_inj": {
        "label": "AD + CCS (all carbon) + digestate injection",
        "co_product": "energy",
        "needs_geologic_storage": True,
    },
    "biochar": {
        "label": "Biochar",
        "cdr_efficiency": 0.30,
        "cost_band": "~$100-200",
        "co_product": "nutrients",
        "needs_geologic_storage": False,
    },
}

# Composite AD + digestate-injection pathways: parent AD variant + injected digestate.
AD_INJ_PARENT = {"ad_rng_ccs_inj": "ad_rng_ccs", "ad_ccs_inj": "ad_ccs"}
AD_INJ_OF = {v: k for k, v in AD_INJ_PARENT.items()}


def _band(cost_band):
    import re
    nums = [float(x) for x in re.findall(r"\d+", cost_band.split("(")[0])]
    return nums[0], nums[-1]


def _ad_inj_split(key):
    """(parent-capture share, injected-digestate share) of the feed carbon stored, gross."""
    parent = PATHWAYS[AD_INJ_PARENT[key]]["cdr_efficiency"]
    dig = DIGESTATE_C_SHARE * PATHWAYS["injection"]["cdr_efficiency"]
    return parent, dig


for _k, _par in AD_INJ_PARENT.items():
    _v, _d = _ad_inj_split(_k)
    PATHWAYS[_k]["cdr_efficiency"] = round(_v + _d, 2)
    (_pl, _ph), (_il, _ih) = _band(PATHWAYS[_par]["cost_band"]), _band(PATHWAYS["injection"]["cost_band"])
    PATHWAYS[_k]["cost_band"] = (f"${round((_v * _pl + _d * _il) / (_v + _d))}-"
                                 f"{round((_v * _ph + _d * _ih) / (_v + _d))}")

# Pathways whose counterfactual debits apply (manure / biosolids carbon leaves the land), and the
# land-application counterfactual each displaces: raw slurry spreading for raw injection / HTL,
# digestate spreading at the existing digester for the AD retrofits that inject the digestate.
# Plain AD+CCS keeps spreading the digestate -> no debit. Dry-residue pathways: no debit (the
# residue supply already carries a ~40% sustainable-removal cap for soil carbon).
DEBIT_BASIS = {"injection": "raw", "bio_oil_htl": "raw",
               "ad_rng_ccs_inj": "digestate", "ad_ccs_inj": "digestate"}


def _is_europe(region):
    c = (region.get("country") if isinstance(region.get("country"), str)
         and len(region.get("country")) == 3 else None) or region_country(region)
    return c in EUROPE_ISO3


def pathway_debits(pathway, region, horizon=None):
    """{"gross","soc","fert","net"} as fractions of feed carbon. Debits apply only to the
    DEBIT_BASIS pathways in wet-manure/biosolids regions; otherwise net == gross."""
    gross = PATHWAYS[pathway]["cdr_efficiency"]
    basis = DEBIT_BASIS.get(pathway)
    if region is None or basis is None or region.get("dominant_feedstock") != "manure_wet":
        return {"gross": gross, "soc": 0.0, "fert": 0.0, "net": gross}
    r = SOC_RETENTION_DIGESTATE[horizon or SOC_HORIZON_YR]
    soc_dig = DIGESTATE_C_SHARE * r
    soc = soc_dig * RAW_TO_DIGESTATE_SOC_RATIO if basis == "raw" else soc_dig
    if region.get("nutrient_status") == "excess":
        fert = 0.0
    else:
        ef = FERT_N_EF["europe" if _is_europe(region) else "other"]
        n = FERT_N_PER_FEED_C
        fert = (n * FERT_MFE[basis] * ef + n * FERT_P2O5_PER_N * FERT_P2O5_EF) / C_TO_CO2
    return {"gross": gross, "soc": round(soc, 3), "fert": round(fert, 3),
            "net": round(gross - soc - fert, 2)}


def net_efficiency(pathway, region=None):
    return pathway_debits(pathway, region)["net"]


# Static advantages / disadvantages per pathway (region-specific ones appended later).
PATHWAY_PROFILE = {
    "beccs": {
        "pros": ["High CDR efficiency (~80%)",
                 "Energy co-product (heat/electricity) displaces fossil emissions",
                 "Low durability risk; Frontier's most-preferred pathway"],
        "cons": ["Capital-intensive; works best at large scale",
                 "Not very modular — hard to deploy in distributed settings"],
    },
    "beccs_pp": {
        "pros": ["Retrofits an existing pulp & paper mill — low execution risk, near-term",
                 "High CDR efficiency (~80%) from concentrated recovery-boiler flue gas",
                 "Leverages existing biomass logistics + grid connection"],
        "cons": ["Requires an existing mill to retrofit",
                 "Capture capex on flue gas"],
    },
    "wte_ccs": {
        "pros": ["Captures biogenic CO2 from municipal waste already being combusted",
                 "Energy co-product; handles MSW at urban scale"],
        "cons": ["Only ~50-60% of flue-gas CO2 is biogenic (CDR efficiency ~55%)",
                 "Urban siting and public-acceptance hurdles"],
    },
    "lfg_ccs": {
        "pros": ["Retrofits an existing landfill gas-collection system — near-term, low execution risk",
                 "Captures concentrated, ~100%-biogenic CO2 from combusted landfill gas",
                 "Energy co-product (electricity) and avoids fugitive methane (co-benefit)"],
        "cons": ["Only the captured biogenic CO2 counts as removal — uncollected fugitive methane "
                 "(gas collection ~75%) is a large asterisk on the claim",
                 "Dilute, variable gas stream; capture capex on a modest flue volume"],
    },
    "lfg_rng_ccs": {
        "pros": ["Captures the near-pure CO2 already vented by landfill-gas-to-RNG upgrading — cheap capture",
                 "RNG co-product displaces fossil pipeline gas; retrofits an existing/planned RNG project",
                 "Avoids fugitive landfill methane (co-benefit)"],
        "cons": ["Only the separated CO2 is removal; the RNG carbon is combusted downstream "
                 "(avoidance, not CDR) — caps CDR efficiency",
                 "Depends on a gas-upgrading / RNG project being present or viable"],
    },
    "injection": {
        "pros": ["Very high CDR efficiency (>90%)",
                 "Cheaper on balance than bio-oil where wells are near",
                 "PFAS destruction; disposes problematic wet wastes"],
        "cons": ["No emissions-avoiding co-product",
                 "Hauling bulky, less-carbon-dense biomass is costly if wells are far"],
    },
    "bio_oil": {
        "pros": ["Modular and distributed (Charm-style roving model)",
                 "Pyrolysis densifies the carbon, so it is cheap to haul to distant wells",
                 "Returns biochar and nutrients to fields",
                 "Low durability risk"],
        "cons": ["Lower CDR efficiency than direct injection (~65% vs >90%)",
                 "Needs dry/solid biomass — not for wet feedstocks",
                 "Higher $/t than injection where storage is proximate"],
    },
    "bio_oil_htl": {
        "pros": ["Handles WET biomass (manure/biosolids) directly — no drying needed",
                 "Hydrothermal liquefaction densifies the carbon into a stable bio-crude, cheap to haul to distant wells",
                 "Viable where wet-slurry injection/AD would need nearby geologic storage"],
        "cons": ["Higher cost and earlier-stage than pyrolysis or direct injection",
                 "Lower CDR efficiency than slurry injection (~50% vs >90%)"],
    },
    "burial": {
        "pros": ["Very high CDR efficiency (>90%)",
                 "Simple and low-cost; needs no geologic CO2 storage",
                 "Works for distributed biomass"],
        "cons": ["Durability still being validated (Frontier prepurchase, not offtake)",
                 "No emissions-avoiding co-product; nutrient-export risk with ag residues"],
    },
    "ad_ccs": {
        "pros": ["Suits wet feedstock; mature digestion technology",
                 "Captures all the biogas carbon (combusted on site), not just the upgrading CO2",
                 "Energy co-product (electricity/heat); digestate returns nutrients to fields"],
        "cons": [f"Only ~{round(AD_EFF_ALLC * 100)}% of manure carbon is captured — much of it "
                 "stays in the digestate",
                 "Dilute flue-gas (or fuel-cell) capture at small plant scale is costly"],
    },
    "ad_rng_ccs": {
        "pros": ["Captures the near-pure CO2 already vented by biogas upgrading — cheap capture",
                 "RNG co-product displaces fossil gas; retrofits an existing biomethane plant",
                 "Digestate returns nutrients to fields"],
        "cons": [f"Low CDR efficiency (~{round(AD_EFF_RNG * 100)}% of manure carbon): the RNG "
                 "carbon is combusted downstream (avoidance, not CDR)",
                 "Methane slip from digestion/upgrading erodes the removal (~12% of captured CO2 "
                 "per 1% CH4 lost)"],
    },
    "ad_rng_ccs_inj": {
        "pros": ["Stores the digestate carbon too, not just the upgrading CO2 — several times the "
                 "CDR of AD RNG+CCS alone",
                 "RNG co-product displaces fossil gas; retrofits an existing biomethane plant",
                 "Captures the near-pure upgrading-vent CO2 cheaply"],
        "cons": ["Digestate is mostly water — costly to haul to an injection site",
                 "No digestate-injection project or crediting precedent yet (raw slurry/biosolids only)"],
    },
    "ad_ccs_inj": {
        "pros": ["Highest-CDR AD option: all biogas carbon captured and the digestate carbon injected",
                 "Energy co-product (electricity/heat); retrofits an existing CHP digester"],
        "cons": ["Digestate is mostly water — costly to haul to an injection site",
                 "Dilute flue-gas (or fuel-cell) capture at small plant scale is costly",
                 "No digestate-injection project or crediting precedent yet (raw slurry/biosolids only)"],
    },
    "biochar": {
        "pros": ["Returns nutrients to soils, improving yields",
                 "Distributed and storage-independent; simple and near-term"],
        "cons": ["Low CDR efficiency (~30%)",
                 "Durability and verification questions; Frontier's lower-preference pathway"],
    },
}

# Caveats / flags text (spec)
BURIAL_CAVEAT = (
    "Durability still being validated (Isometric 2024 protocol projects 1,000-yr); "
    "Frontier pursuing via prepurchase not offtake."
)

# --------------------------------------------------------------------------
# AD maturity (data-driven; replaces the former hardcoded HIGH_AD_PENETRATION binary).
# ad_maturity in [0,1] = the fraction of a region's organic/manure AD potential already
# realized as biogas/biomethane ("utilization", IEA framing). Where it is high, a large
# existing AD industry exists to retrofit, so AD+CCS leads over injection for wet manure;
# where low, on-farm/industrial AD is too sparse and Vaulted-style injection leads.
# Built by scripts/build_ad_maturity.py -> data/processed/ad_maturity.json (country scores
# from IEA Outlook 2025 / FAOSTAT / IRENA / EBA; sub-national from AgSTAR (US), Canadian
# Biogas Association (CA), and AD-facility density vs ENSPRESO manure potential (EU)).
AD_MATURITY_THRESHOLD = 0.15   # score >= this => AD+CCS leads over injection (tunable)
AD_MATURITY_DEFAULT = 0.05     # nascent-AD economies with no compiled score
_AD_MATURITY = None


def _load_ad_maturity():
    global _AD_MATURITY
    if _AD_MATURITY is None:
        try:
            with open(os.path.join(_DATA_DIR, "ad_maturity.json")) as f:
                _AD_MATURITY = json.load(f)
        except (FileNotFoundError, ValueError):
            _AD_MATURITY = {"_meta": {}, "countries": {}, "regions": {}}
    return _AD_MATURITY


def ad_maturity_score(region):
    """Continuous AD-maturity [0,1] for a region: a sub-national override if one exists
    (by region id, or by US state / Canada province), else the country score, else default."""
    d = _load_ad_maturity()
    regions = d.get("regions", {})
    rid = region.get("id")
    if rid in regions:                                   # EU NUTS-2 (and any exact override)
        return regions[rid]
    st = region.get("state")
    if st and ("US-" + st) in regions:                   # US county inherits its state score
        return regions["US-" + st]
    pv = region.get("prov")
    if pv and ("CA-" + pv) in regions:                   # Canada CD inherits its province score
        return regions["CA-" + pv]
    return d.get("countries", {}).get(region_country(region), AD_MATURITY_DEFAULT)

# Large, internally heterogeneous countries: a single national recommendation is a
# rollup and masks strong sub-national variation in feedstock, storage, and nutrients.
LARGE_HETEROGENEOUS = {"USA", "CHN", "IND", "RUS", "BRA", "CAN", "AUS"}
# Subset for which we actually map subnational cells (so the caveat can point users there).
HAS_SUBNATIONAL = {"USA", "CAN", "IND", "CHN"}

# --------------------------------------------------------------------------
# Retrofit-only pathways. BECCS pulp&paper, WtE+CCS, and AD+CCS only make sense as
# retrofits of existing facilities today, so they are recommendable (and only appear in
# the ranked options) where the region is within the typical feedstock-procurement radius
# of an existing facility of the matching type. Plain BECCS (heat/electricity) is NOT gated
# — it can be greenfield. Radii are scope inputs; the scope engines compute the per-region
# availability flags `avail = {"pp","wte","ad"}` and pass them to decide()/build_ranked().
#   pulp_paper ~150 km (pulpwood haul ~80-93 mi); wte ~50 km (local/regional MSW catchment);
#   biogas_ad ~15 km (wet-manure haul is short) for discrete digesters — regional AD clusters
#   carry their own coverage radius reflecting the area of dense capacity they aggregate.
#   landfill ~40 km: a large gas-collecting landfill within the MSW catchment anchors LFG+CCS.
PROC_RADIUS_KM = {"pulp_paper": 150.0, "wte": 50.0, "biogas_ad": 15.0, "landfill": 40.0}
AD_MIN_CAP_MTPA = 0.01   # cumulative AD biogenic-CO2 capacity within reach to enable AD+CCS
LFG_MIN_CO2_MTPA = 0.05  # collected-gas biogenic CO2 (full-combustion basis) to qualify a landfill
# pathway key -> avail flag it is gated on
RETROFIT_GATE = {"beccs_pp": "pp", "wte_ccs": "wte", "ad_ccs": "ad", "ad_rng_ccs": "ad_rng",
                 "ad_ccs_inj": "ad", "ad_rng_ccs_inj": "ad_rng",
                 "lfg_ccs": "lf", "lfg_rng_ccs": "lf"}

# --------------------------------------------------------------------------
# Cost-based storage access (to_do item 4, Phase C). Where a multimodal transport cost is
# available (currently the US scope; transport_us.json), storage access is derived from the
# carbon-density-weighted DELIVERED COST ($/tCO₂) to the nearest operating well instead of from
# great-circle distance, and storage-dependent pathways are disqualified above a max cost.
#   low  $0–33  -> good        medium $33–66 ┐
#   high $66–100 -> moderate (viable, costly) ┘ (both map to "moderate": storage reachable)
#   over $100   -> poor (storage not viable) -> falls back to burial / biochar (no transport)
# The delivered cost depends on WHAT is moved, so each pathway is gated on its own payload:
#   capture pathways move CO₂ (~1.0 t/tCO₂); bio-oil ~0.45; wet slurry (injection) ~2.0;
#   burial/biochar move nothing (stored locally) -> never gated.
TRANSPORT_BANDS = (33.0, 66.0, 100.0)   # $/tCO₂ thresholds: low | medium | high | over
TRANSPORT_MAX_USD = 100.0               # storage-dependent pathway disqualified above this
TRANSPORT_KPI_PENALTY = {"low": 0, "medium": 4, "high": 8, "over": 0}  # soft KPI nudge by band

# pathway -> transport payload class (None = storage-independent, no transport-to-well cost).
# bio_oil (pyrolysis) and bio_oil_htl (HTL bio-crude) have different carbon densities, so distinct.
PATHWAY_PAYLOAD = {
    "beccs": "co2", "beccs_pp": "co2", "wte_ccs": "co2", "ad_ccs": "co2", "ad_rng_ccs": "co2",
    "lfg_ccs": "co2", "lfg_rng_ccs": "co2",
    # composite: CO2 to a CO2-eligible store + digestate slurry to an injection site
    "ad_rng_ccs_inj": "ad_rng_ccs_inj", "ad_ccs_inj": "ad_ccs_inj",
    "bio_oil": "bio_oil", "bio_oil_htl": "bio_oil_htl", "injection": "slurry",
}


def transport_band(usd):
    """4-band label for a delivered $/tCO₂ (low / medium / high / over $100)."""
    if usd is None:
        return None
    if usd < TRANSPORT_BANDS[0]:
        return "low"
    if usd < TRANSPORT_BANDS[1]:
        return "medium"
    if usd <= TRANSPORT_BANDS[2]:
        return "high"
    return "over"


# Well statuses treated as FIRM storage (operational or issued Class VI): high odds of being
# operational in time for a project starting today, so they can earn full "good" storage access.
# Draft / pending permits are lower-confidence and capped at "moderate" no matter how cheap.
FIRM_STORAGE_STATUS = {"operational", "issued"}


def permitted_storage_caveat(dest_status, dest_well):
    """Lower-confidence caveat text for a draft/pending storage destination (None if firm)."""
    if dest_status == "draft":
        return (f"Nearest affordable storage is a draft-permit well ({dest_well}) at the "
                f"public-comment stage (~55-70% reach injection) — storage access capped at "
                f"'moderate' (lower confidence).")
    if dest_status == "pending":
        return (f"Nearest affordable storage is a pending Class VI application ({dest_well}), "
                f"speculative (~30-50% reach injection, multi-year) — counted only as a fallback; "
                f"storage access capped at 'moderate'.")
    return None


def storage_access_from_cost(co2_usd, dest_status="operational"):
    """Map the CO₂ delivered cost to the engine's storage_access tiers:
      good     ≤ $66/tCO₂  (clearly cheap — prefer geologic pathways: BECCS / injection)
      moderate ≤ $100      (viable but marginal — bio-oil competitive)
      poor     > $100      (CO₂ cannot be moved to a well affordably → storage-independent)
    Tiered by well-permit confidence: a FIRM destination (operational or issued Class VI) can earn
    "good"; a DRAFT or PENDING permit is capped at "moderate" however cheap (storage not yet assured).
    The finer 4-band label (low/medium/high/over at 33/66/100) is kept separately for display +
    soft KPI penalty."""
    if co2_usd is None:
        return None
    if co2_usd > TRANSPORT_MAX_USD:        # > $100
        return "poor"
    if co2_usd <= TRANSPORT_BANDS[1] and dest_status in FIRM_STORAGE_STATUS:   # ≤ $66 to a firm well
        return "good"
    return "moderate"                      # ≤ $100, or any draft/pending destination


def transport_cost_for(pathway, tcost):
    """Delivered $/tCO₂ for a pathway's payload (None for storage-independent / no data)."""
    pay = PATHWAY_PAYLOAD.get(pathway)
    if pay is None or not tcost:
        return None
    if pathway in AD_INJ_PARENT:
        # Carbon-weighted blend of the CO2 leg and the digestate-slurry leg; both must be reachable.
        c_co2, c_slurry = tcost.get("co2"), tcost.get("slurry")
        if c_co2 is None or c_slurry is None:
            return None
        v, d = _ad_inj_split(pathway)
        return round((v * c_co2 + d * c_slurry * DIGESTATE_SLURRY_MASS_RATIO) / (v + d), 1)
    return tcost.get(pay)


def composite_legs_ok(pathway, tcost):
    """Composite AD+injection pathways must deliver BOTH payloads: each leg's own $/tCO2 (for the
    carbon it carries) must clear the cap — a cheap digestate leg cannot subsidise an over-cap CO2
    leg (or vice versa). Non-composite pathways: always True."""
    if pathway not in AD_INJ_PARENT or not tcost:
        return True
    c_co2, c_slurry = tcost.get("co2"), tcost.get("slurry")
    if c_co2 is None or c_slurry is None:
        return False
    return (c_co2 <= TRANSPORT_MAX_USD
            and c_slurry * DIGESTATE_SLURRY_MASS_RATIO <= TRANSPORT_MAX_USD)


def augment_payload_costs(tcost):
    """Per-payload $/tCO2 dict plus the composite AD+injection entries (for records / frontend)."""
    if not tcost:
        return tcost
    out = dict(tcost)
    for k in AD_INJ_PARENT:
        out[k] = transport_cost_for(k, tcost)
    return out


def apply_transport_cap(rec, runner, dom, region, tcost, avail=None):
    """Carbon-density-correct >$100 cutoff. If the recommended storage-dependent pathway's payload
    delivered cost exceeds TRANSPORT_MAX_USD, fall back to the cheapest still-affordable option.
    The fallback differs by feedstock: WET manure has no solid-biomass options (no biochar/burial),
    so it falls to HTL bio-oil / injection / AD+CCS (whichever is reachable), else no viable pathway;
    DRY biomass falls to densified bio-oil, else a storage-independent pathway (burial in
    excess-nutrient regions, else biochar). `avail` (retrofit-availability flags) is optional: when
    given, AD+CCS is only offered as a wet fallback where AD capacity actually exists to retrofit
    (av['ad']); when None (US/CA/global callers), behaviour is unchanged. Returns (rec, runner, capped)."""
    if not tcost:
        return rec, runner, False
    strict = avail is not None   # explicit avail (EU) => AD-gate the wet fallback + allow "none"
    av = _avail(avail)
    nutrient = region.get("nutrient_status")
    wet = (dom == "manure_wet")
    if wet:                                # wet manure: HTL bio-oil is the densified fallback
        indep, indep_alt = "bio_oil_htl", "injection"
    else:
        indep = "burial" if nutrient == "excess" else "biochar"
        indep_alt = "biochar" if indep == "burial" else "burial"

    def affordable(p):
        # Storage-independent pathways (burial/biochar — no payload) need no transport-to-well.
        if PATHWAY_PAYLOAD.get(p) is None:
            return True
        # A storage-dependent pathway must be able to DELIVER its payload: a known cost ≤ cap. A
        # None cost means no eligible well is reachable (e.g. gaseous CO₂ with no CO₂-eligible well
        # in range, item 7) → not viable here.
        c = transport_cost_for(p, tcost)
        return c is not None and c <= TRANSPORT_MAX_USD and composite_legs_ok(p, tcost)

    if affordable(rec):
        if not affordable(runner):
            runner = indep if indep != rec else indep_alt   # never duplicate the recommendation
        return rec, runner, False
    # recommended pathway can't deliver its payload affordably -> fall back by feedstock type
    if rec in AD_INJ_PARENT and affordable(AD_INJ_PARENT[rec]):
        # digestate can't reach an injection site affordably: keep the AD retrofit, spread the
        # digestate (plain AD+CCS). Runner = the next affordable wet option.
        par = AD_INJ_PARENT[rec]
        nxt = next((c for c in ("injection", "bio_oil_htl") if affordable(c)), None)
        return par, (nxt or ("bio_oil_htl" if par != "bio_oil_htl" else "injection")), True
    if wet:
        # Wet biomass has NO storage-independent option (can't biochar/bury wet feedstock). Its only
        # pathways all need a reachable store: HTL bio-oil / slurry injection (an injection SITE),
        # or AD+CCS (a CO₂ store). Fall to the first AFFORDABLE one; if none is reachable (e.g. no
        # salt-cavern injection site AND no affordable AD), there is genuinely no viable pathway.
        for cand in ("bio_oil_htl", "injection", "ad_rng_ccs", "ad_ccs"):
            if cand == rec or not affordable(cand):
                continue
            if cand in RETROFIT_GATE and strict and not av[RETROFIT_GATE[cand]]:
                continue                       # AD+CCS needs existing digesters to retrofit (EU)
            return cand, rec, True
        # No affordable wet option. With explicit avail (EU) this is a genuine no-option region;
        # for callers that don't pass avail (US/CA/global) preserve the prior behaviour (return the
        # densified HTL bio-oil even if costly — least-bad) so their outputs are unchanged.
        return ("none", None, True) if strict else ("bio_oil_htl", "injection", True)
    if dom == "msw":
        return "burial", "biochar", True
    if affordable("bio_oil"):              # dry biomass: densify and haul
        return "bio_oil", indep, True
    return indep, indep_alt, True          # dry biomass always has biochar/burial (storage-independent)


def _avail(avail):
    """Normalize the per-region retrofit-availability flags. pp/wte/ad default available (the global
    scope passes None and assumes facilities may exist); `lf` (landfill LFG+CCS) defaults OFF — it is
    opt-in for scopes that actually compute a gas-collecting-landfill gate (currently US only), so
    scopes without landfill data never recommend the LFG pathways.
    `ad` = any digester in reach (gates the all-carbon AD+CCS); `ad_rng` = an UPGRADING (biomethane)
    digester in reach (gates AD RNG+CCS). Scopes whose AD data carry no output type (EU clusters,
    CA, global) do not set `ad_rng`, and it falls back to `ad` — an INTERIM default until the
    plant-level inventory (docs/ad_research/PLAN.md) supplies upgrading vs CHP."""
    if avail is None:
        return {"pp": True, "wte": True, "ad": True, "ad_rng": True, "lf": False}
    ad = bool(avail.get("ad"))
    return {"pp": bool(avail.get("pp")), "wte": bool(avail.get("wte")), "ad": ad,
            "ad_rng": bool(avail.get("ad_rng", ad)), "lf": bool(avail.get("lf"))}


def _ad_lead(av):
    """Which AD+CCS variant to lead with, retrofitting what is there (mirrors _lfg_lead): an
    upgrading plant in reach -> AD RNG+CCS (capture the vent CO2, what operating projects do);
    only CHP digesters -> all-carbon AD+CCS. None if no digester is in reach."""
    if av["ad_rng"]:
        return "ad_rng_ccs"
    if av["ad"]:
        return "ad_ccs"
    return None


def manure_ad_preferred(region):
    """True where realized AD maturity is high enough that AD+CCS leads over injection."""
    thr = _load_ad_maturity().get("_meta", {}).get("threshold", AD_MATURITY_THRESHOLD)
    return ad_maturity_score(region) >= thr


# --------------------------------------------------------------------------
# Generic helpers
# --------------------------------------------------------------------------
def haversine_km(lon1, lat1, lon2, lat2):
    """Great-circle distance in km between two (lon, lat) points."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))


def num(field, default=0.0):
    """Safely pull a numeric .value from a {value, low, high, ...} estimate block."""
    if not isinstance(field, dict):
        return default
    v = field.get("value")
    if v is None:
        return default
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def region_country(region):
    """ISO3 country used to match facilities. US states carry parent='USA'."""
    if region.get("level") == "country":
        return region.get("id")
    return region.get("parent") or region.get("id")


# --------------------------------------------------------------------------
# Point-in-polygon (ray casting) — used to assign facilities to states/counties,
# and (US engine) to test county centroids against storage-basin polygons.
# --------------------------------------------------------------------------
def _point_in_ring(x, y, ring):
    inside = False
    n = len(ring)
    j = n - 1
    for i in range(n):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-300) + xi):
            inside = not inside
        j = i
    return inside


def _point_in_polygon(x, y, rings):
    """rings = [exterior, hole1, ...]; inside exterior and outside all holes."""
    if not rings or not _point_in_ring(x, y, rings[0]):
        return False
    for hole in rings[1:]:
        if _point_in_ring(x, y, hole):
            return False
    return True


def _point_in_geometry(x, y, geom):
    t = geom.get("type")
    if t == "Polygon":
        return _point_in_polygon(x, y, geom["coordinates"])
    if t == "MultiPolygon":
        return any(_point_in_polygon(x, y, poly) for poly in geom["coordinates"])
    return False


# --------------------------------------------------------------------------
# Decision tree (first match wins)
# --------------------------------------------------------------------------
# ---- Stream carbon for CDR potential (2026-12-08; aligned with the CDR potential atlas) -------------
# These factors set how much biogenic CO2 each feedstock stream can deliver. They are used ONLY by
# the potential math (cdr_potential_mtpa, feedstock_potentials). The decision tree, dominant
# feedstock and secondary-feedstock thresholds still use feedstock_groups() on the raw records, so
# recommendations do not move.
FOREST_TCO2_PER_ODT = 0.5 * 44.0 / 12.0   # 1.833: woody residues ~50% C dry (to_do item 13)
WTE_BIOGENIC_CAPTURE = 0.85               # capture on the biogenic-carbon basis. PATHWAYS["wte_ccs"]
#   cdr_efficiency (0.55) is the biogenic share of captured flue CO2 and stays the KPI/display value;
#   applying it to the already-biogenic MSW stream double-applied the biogenic share (~35% low).
MSW_C_HIGH_INCOME = 0.96   # tCO2 per wet t of biogenic MSW, residual high-income mix (IPCC 2006 V5 Ch2 T2.4)
MSW_C_OTHER = 0.75         # food-dominated mix
MSW_HIC = set("ARE AUS AUT BEL CAN CHE CHL CYP CZE DEU DNK ESP EST FIN FRA GBR GRC HRV HUN IRL ISR ITA JPN "
              "KOR LTU LUX LVA MLT NLD NOR NZL POL PRT ROU RUS SAU SVK SVN SWE URY USA".split())
_POT_FACTORS = None


def _pot_factors():
    """data/processed/potential_factors.json (scripts/build_potential_factors.py)."""
    global _POT_FACTORS
    if _POT_FACTORS is None:
        with open(os.path.join(_DATA_DIR, "potential_factors.json")) as f:
            _POT_FACTORS = json.load(f)
    return _POT_FACTORS


def manure_managed_share(region):
    """Share of a record's manure that is managed (collectable). Whole-herd excretion records are
    scaled to the FAOSTAT managed share; confined/managed-only records (the USA and MEX country
    records) keep 1. US state and county records are whole-herd (Census of Agriculture inventory)."""
    pf = _pot_factors()
    iso = region_country(region)
    if iso == "USA" and region.get("level") != "country":
        return pf["manure_share_us_subnational"]
    return pf["manure_share"].get(iso, 1.0)


def msw_residual_biogenic_co2(region):
    """Biogenic CO2 (Mt/yr) in residual MSW: total x (1 - recycled/composted) x biogenic fraction x
    carbon factor. Sub-national records without treatment shares take their country's; US state and
    county MSW is rescaled to the EPA national total."""
    pf = _pot_factors()
    iso = region_country(region)
    msw = num(region.get("msw_total_mt"))
    if iso == "USA" and region.get("level") != "country":
        msw *= pf["us_subnational_msw_scale"]
    rc = (region.get("msw_treatment") or {}).get("recycle_compost_pct")
    if rc is None:
        rc = pf["msw_recycle_pct"].get(iso, 0.0)
    cf = MSW_C_HIGH_INCOME if iso in MSW_HIC else MSW_C_OTHER
    return msw * (1.0 - float(rc) / 100.0) * num(region.get("msw_biogenic_frac"), default=0.5) * cf


def stream_co2(region):
    """Deliverable biogenic CO2 (Mt/yr) per feedstock stream, before pathway efficiency."""
    return {"ag": num(region.get("ag_residues_odt_mt")) * ODT_TO_CO2,
            "forestry": num(region.get("forestry_residues_odt_mt")) * FOREST_TCO2_PER_ODT,
            "manure": num(region.get("animal_manure_odt_mt")) * manure_managed_share(region) * ODT_TO_CO2,
            "wwtp": num(region.get("human_wwtp_odt_mt")) * ODT_TO_CO2,
            "msw": msw_residual_biogenic_co2(region)}


STREAM_GROUP = {"ag": "dry", "forestry": "dry", "manure": "wet", "wwtp": "wet", "msw": "msw"}


# A non-MSW feedstock counts as "significant" (worth re-routing an MSW region to) if its CDR-
# relevant CO2 potential is at least this fraction of the region's biogenic-MSW potential, OR
# clears an absolute floor. The absolute floor matters for big cities: e.g. Los Angeles' MSW
# dwarfs its human biosolids relatively (~5%), but ~0.3 Mt CO2/yr of biosolids is an ample
# injection feedstock in absolute terms (this is exactly what Vaulted Deep injects in LA).
SECONDARY_FRAC = 0.25
SECONDARY_ABS_MTPA = 0.05   # CO2/yr — a feedstock this large is worth a pathway on its own


def _secondary_dom(region):
    """For an MSW-dominant region with no WtE to retrofit: the next-significant feedstock to
    recommend on (wet biosolids/manure or dry residues), or None if MSW overwhelmingly
    dominates AND no non-MSW stream clears the absolute floor -> no good BiCRS option."""
    ag = num(region.get("ag_residues_odt_mt"))
    forestry = num(region.get("forestry_residues_odt_mt"))
    dry = (ag + forestry) * ODT_TO_CO2
    wet = (num(region.get("animal_manure_odt_mt")) + num(region.get("human_wwtp_odt_mt"))) * ODT_TO_CO2
    msw = num(region.get("msw_total_mt")) * num(region.get("msw_biogenic_frac"), 0.5)
    best = max(dry, wet)
    if best <= 0 or (best < SECONDARY_FRAC * msw and best < SECONDARY_ABS_MTPA):
        return None
    if dry >= wet:
        return "forestry_woody" if forestry > ag else "ag_dry"
    return "manure_wet"


# ---- Multi-feedstock ranked options (2026-10-19) -------------------------------------------
# The ranked list is no longer limited to the dominant feedstock: any other feedstock GROUP with a
# meaningful potential (same rule as _secondary_dom: >= SECONDARY_FRAC of the largest stream's CO2
# OR >= SECONDARY_ABS_MTPA) adds its applicable pathways, each tagged with its feedstock and its own
# CDR potential. The headline recommendation, runner-up and region totals stay on the dominant one.
FEEDSTOCK_GROUP_LABEL = {"dry": "crop + forestry residues", "wet": "manure + biosolids",
                         "msw": "biogenic MSW"}
MSW_CAPTURE_PATHWAYS = ("wte_ccs", "lfg_ccs", "lfg_rng_ccs")


def feedstock_group(dom):
    return "wet" if dom == "manure_wet" else ("msw" if dom == "msw" else "dry")


def feedstock_groups(region):
    """Embodied biogenic CO2 (Mt/yr) per feedstock group."""
    ag = num(region.get("ag_residues_odt_mt"))
    forestry = num(region.get("forestry_residues_odt_mt"))
    return {"dry": (ag + forestry) * ODT_TO_CO2,
            "wet": (num(region.get("animal_manure_odt_mt"))
                    + num(region.get("human_wwtp_odt_mt"))) * ODT_TO_CO2,
            "msw": num(region.get("msw_total_mt")) * num(region.get("msw_biogenic_frac"), 0.5)}


def _dom_for_group(group, region):
    if group == "wet":
        return "manure_wet"
    if group == "msw":
        return "msw"
    return ("forestry_woody" if num(region.get("forestry_residues_odt_mt"))
            > num(region.get("ag_residues_odt_mt")) else "ag_dry")


def _base_dom(region):
    """Dominant feedstock by the CO2-argmax rule (what the transport model's slurry cost assumed)."""
    co2 = feedstock_groups(region)
    return _dom_for_group(max(co2, key=co2.get), region)


def secondary_feedstocks(region, primary_dom, avail=None):
    """Dominant-feedstock keys of the OTHER groups worth listing options for. Secondary MSW counts
    only where a capture anchor (WtE plant / gas-collecting landfill) is in reach — landfilled MSW
    without one is not a removal feedstock (as in the MSW no-option logic)."""
    av = _avail(avail)
    co2 = feedstock_groups(region)
    top = max(co2.values()) if co2 else 0.0
    prim = feedstock_group(primary_dom)
    out = []
    for g in ("dry", "wet", "msw"):
        v = co2[g]
        if g == prim or v <= 0:
            continue
        if not (v >= SECONDARY_FRAC * top or v >= SECONDARY_ABS_MTPA):
            continue
        if g == "msw" and not (av["wte"] or av["lf"]):
            continue
        out.append(_dom_for_group(g, region))
    return out


def tcost_for_dom(tcost, from_dom, to_dom):
    """Rescale the slurry payload cost (feedstock-specific carbon density) from the feedstock the
    transport model assumed to another feedstock; other payloads are feedstock-independent."""
    if not tcost or tcost.get("slurry") is None or from_dom == to_dom:
        return tcost
    from transport_common import SLURRY_MASS_BY_FEEDSTOCK as m   # lazy: avoids circular import
    a, b = m.get(from_dom), m.get(to_dom)
    if not a or not b:
        return tcost
    out = dict(tcost)
    out["slurry"] = round(tcost["slurry"] * b / a, 1)
    for k in AD_INJ_PARENT:
        if k in out:
            out[k] = transport_cost_for(k, out)
    return out


def _lfg_lead(region):
    """The landfill-gas pathway to lead on, set by the anchor landfill's existing infrastructure
    (retrofit what is there): a landfill that already produces RNG -> LFG-RNG+CCS (capture the
    near-pure CO2 the gas-upgrading step already vents); otherwise the collected gas is combusted
    -> LFG combustion + CCS."""
    return "lfg_rng_ccs" if region.get("_lfg_pref") == "rng" else "lfg_ccs"


def _decide_msw_capture(region, storage_access, av):
    """MSW with storage near and at least one retrofittable capture anchor (a WtE plant and/or a
    qualifying gas-collecting landfill). Returns (rec, runner). Candidates are WtE+CCS (where a WtE
    plant exists) and the landfill-gas pathway matching the anchor landfill's existing infrastructure
    (RNG+CCS where it already produces RNG, else combustion+CCS — see _lfg_lead), ordered by KPI so a
    WtE retrofit leads where present (it combusts the whole MSW stream). With only a landfill, the
    landfill pathway leads and the *other* LFG variant is the runner-up."""
    opts = []
    if av["wte"]:
        opts.append("wte_ccs")
    lfg_var = None
    if av["lf"]:
        lfg_var = _lfg_lead(region)
        opts.append(lfg_var)
    opts.sort(key=lambda p: -kpi_score(p, storage_access))
    rec = opts[0]
    if len(opts) > 1:
        runner = opts[1]
    elif av["lf"]:
        runner = "lfg_ccs" if lfg_var == "lfg_rng_ccs" else "lfg_rng_ccs"   # the other LFG variant
    else:
        runner = "burial"
    return rec, runner


def decide(region, storage_access, has_retrofit, avail=None):
    """Returns (recommended, runner_up, effective_dom). `effective_dom` is the feedstock the
    decision was actually made on; it differs from the region's dominant feedstock when an
    MSW region with no WtE is re-routed to its next-significant feedstock (e.g. urban biosolids
    -> injection). Downstream CDR/rationale/ranked should use effective_dom."""
    dom = region.get("dominant_feedstock")
    av = _avail(avail)
    near = storage_access in ("good", "moderate")

    # MSW: capture the biogenic CO2 from waste already being managed. Near storage, this means a
    # WtE+CCS retrofit OR — where there is a large gas-collecting landfill — LFG+CCS / LFG-RNG+CCS
    # (ordered by KPI). With neither capture anchor in range (or no storage), municipal waste is
    # merely landfilled here, not a standalone removal feedstock: re-evaluate on the region's
    # next-significant feedstock; if there is no other significant biomass, there is no good
    # BiCRS option ("none").
    if dom == "msw":
        if near and (av["wte"] or av["lf"]):
            rec, runner = _decide_msw_capture(region, storage_access, av)
            return rec, runner, "msw"
        alt = _secondary_dom(region)
        if alt is None:
            return "none", None, "msw"
        dom = alt  # decide on the secondary feedstock instead

    rec, runner = _decide_for(region, storage_access, has_retrofit, av, dom)
    return rec, runner, dom


def _decide_for(region, storage_access, has_retrofit, av, dom):
    density = region.get("feedstock_density")
    nutrient = region.get("nutrient_status")
    near = storage_access in ("good", "moderate")

    # Preferred distributed-removal pathway for DRY biomass, set by storage proximity.
    # Frontier is bullish on Vaulted-style slurry injection: it handles the same dry
    # residues as bio-oil, has higher CDR efficiency (>90% vs ~65%), and is cheaper on
    # balance -- so where geologic storage (injection wells) is PROXIMATE it beats bio-oil.
    # Bio-oil's edge is only at distance: pyrolysis densifies the carbon, making the
    # less-carbon-dense raw biomass cheaper to haul to far-off wells. So:
    #   good storage (proximate) -> injection ;  moderate/poor (distant) -> bio-oil.
    dry_removal = "injection" if storage_access == "good" else "bio_oil"

    # 1. wet manure. Wet biomass has NO solid-feedstock options — biochar and burial both need
    #    dry/solid biomass, so they are never used here. The wet pathways are: AD+CCS and
    #    Vaulted-style slurry injection (both place CO2/slurry into geologic storage, so — like
    #    BECCS/WtE+CCS — both require storage proximity; AD+CCS also needs AD capacity to retrofit),
    #    and HTL bio-oil (hydrothermal liquefaction densifies the wet feedstock so it can be hauled).
    #    Bio-oil is pricier / less preferred than direct injection, so it leads only where storage is
    #    poor or injection transport is too costly (the transport cap handles the latter downstream).
    if dom == "manure_wet":
        if near:
            # Storage proximate. In mature-AD regions with AD capacity nearby, AD+CCS retrofits
            # existing digesters and leads; otherwise direct injection leads (US-style: on-farm AD rare).
            ad = _ad_lead(av)
            if ad and manure_ad_preferred(region):
                # retrofit the existing digesters and inject their digestate; the transport cap
                # falls back to the plain AD variant if no injection site is affordably in reach
                return AD_INJ_OF[ad], ad
            return "injection", (ad or "bio_oil_htl")
        # Storage poor: injection / AD+CCS cannot place their carbon here -> HTL bio-oil (densified,
        # haulable). Never biochar/burial (wet feedstock).
        return "bio_oil_htl", (_ad_lead(av) or "injection")

    # 2. MSW. Only reached when an existing WtE plant is within reach (else re-routed above).
    if dom == "msw":
        return "wte_ccs", "burial"

    # 3. forestry_woody OR (ag_dry & concentrated)
    if dom == "forestry_woody" or (dom == "ag_dry" and density == "concentrated"):
        if storage_access in ("good", "moderate"):
            # BECCS leads; the pulp&paper RETROFIT leads over greenfield BECCS wherever an existing
            # mill is within reach (av["pp"]) — both need the same geologic storage, but the retrofit
            # leverages existing biomass logistics + lower execution risk, so it is preferred at good
            # AND moderate storage alike. Runner-up: injection where storage is proximate (good),
            # else bio-oil (densified carbon hauls cheaper when wells are farther).
            runner = dry_removal if storage_access == "good" else "bio_oil"
            if av["pp"]:
                return "beccs_pp", runner
            return "beccs", runner
        else:  # poor
            if nutrient == "excess":
                return "burial", "bio_oil"
            return "bio_oil", "biochar"

    # 4. ag_dry & diffuse
    if dom == "ag_dry" and density != "concentrated":
        if storage_access == "good":
            # Diffuse crop residues with proximate wells -> injection over bio-oil.
            return dry_removal, "bio_oil"
        elif nutrient == "excess" and storage_access == "poor":
            return "burial", "bio_oil"
        return "bio_oil", "biochar"

    # 5. mixed / fallback
    if storage_access == "good" and has_retrofit:
        return "beccs", "injection"
    elif storage_access == "poor":
        return "burial", "bio_oil"
    return "beccs", "bio_oil"


# --------------------------------------------------------------------------
# KPI score
# --------------------------------------------------------------------------
def kpi_score(pathway_key, storage_access, region=None):
    """`region` (optional) nets the soil-carbon / fertilizer debits into the CDR term."""
    p = PATHWAYS[pathway_key]
    eff = net_efficiency(pathway_key, region)
    co = p["co_product"]

    # co-product term
    if co == "energy" or co == "energy/none":
        co_term = 1.0
    elif co in ("low-C fuel",):
        co_term = 0.5
    else:
        co_term = 0.0

    # co-benefit term: PFAS / nutrients / methane-avoidance present
    co_benefit = 0
    if co in ("PFAS destruction", "biochar/nutrients", "nutrients", "low-C fuel"):
        co_benefit = 1

    score = 60 * eff + 25 * co_term + 15 * co_benefit

    if p["needs_geologic_storage"] and storage_access == "poor":
        score -= 10

    return round(score)


# --------------------------------------------------------------------------
# CDR potential (Mtpa)
# --------------------------------------------------------------------------
def cdr_potential_mtpa(region, pathway_key, digits=None):
    """CDR potential (Mt CO2/yr). `digits` overrides the default rounding (1 decimal; 2 for the
    landfill pathways) — ranked-list entries use 3 so small secondary streams don't show as 0."""
    eff = net_efficiency(pathway_key, region)
    rnd = (lambda v, d: round(v, d if digits is None else digits))
    dom = region.get("dominant_feedstock")

    # Landfill-gas pathways draw on the ANCHOR LANDFILL's collected-gas biogenic CO2 (full-
    # combustion basis, set by the scope builder as region["_lfg_co2_mtpa"]), not the region's
    # whole MSW stream — the removal is bounded by the gas the landfill actually collects.
    if pathway_key in ("lfg_ccs", "lfg_rng_ccs"):
        return rnd((region.get("_lfg_co2_mtpa") or 0.0) * eff, 2)

    # Feedstock basis is set by the region's dominant feedstock, not the pathway:
    # injection now serves dry crop residues too, so it must draw on ag+forestry there
    # (not manure). WtE always operates on the biogenic MSW stream. Stream carbon comes from
    # stream_co2(): wood at 1.833 tCO2/odt, manure at its managed share, residual MSW only.
    co2 = stream_co2(region)
    if pathway_key == "wte_ccs":
        return rnd(co2["msw"] * WTE_BIOGENIC_CAPTURE, 1)
    if dom == "msw":
        return rnd(co2["msw"] * eff, 1)

    if dom == "manure_wet":
        return rnd((co2["manure"] + co2["wwtp"]) * eff, 1)

    # dry biomass regions (ag / forestry / mixed) -> ag+forestry residues
    return rnd((co2["ag"] + co2["forestry"]) * eff, 1)


def feedstock_potentials(region, rec_key, eff_dom, storage_access, has_retrofit, avail=None,
                         tcost=None, strict_cap=False, digits=3):
    """CDR potential of EVERY feedstock stream, each at the pathway the decision tree picks for it
    (2026-12-08). Returns (rows, total): rows = [{"fs", "pathway", "eff", "mtpa"}] for ag, forestry,
    manure, wwtp and msw with a non-zero stream; total = their sum.

    - The group the headline recommendation was made on (eff_dom) keeps the recommended pathway, so
      its rows sum to the record's cdr_potential_mtpa (landfill-gas recommendations excepted, below).
    - The other groups are decided afresh with _decide_for on their own feedstock and passed through
      the same transport cap; a wet stream with no reachable store gets no pathway and no credit.
    - MSW is always credited as residual MSW to WtE + CCS (new or retrofit), as in the CDR potential
      atlas: a landfill-gas retrofit only reaches the gas its landfill collects, so it cannot stand
      for the region's whole MSW stream. This holds in 'no viable pathway' regions too.
    `strict_cap` mirrors how the scope calls apply_transport_cap (EU passes avail)."""
    av = _avail(avail)
    co2 = stream_co2(region)
    base = _base_dom(region)
    main_group = feedstock_group(eff_dom) if rec_key and rec_key != "none" else None
    picks = {}
    for g in ("dry", "wet"):
        if g == main_group:
            picks[g] = (rec_key, dict(region, dominant_feedstock=eff_dom))
            continue
        d = _dom_for_group(g, region)
        sreg = dict(region, dominant_feedstock=d)
        p, runner = _decide_for(sreg, storage_access, has_retrofit, av, d)
        if tcost:
            p, runner, _ = apply_transport_cap(p, runner, d, sreg, tcost_for_dom(tcost, base, d),
                                               avail if strict_cap else None)
        picks[g] = (p, sreg)
    rows, total = [], 0.0
    for fs in ("ag", "forestry", "manure", "wwtp", "msw"):
        c = co2[fs]
        if c <= 0:
            continue
        if fs == "msw":
            p, eff = "wte_ccs", WTE_BIOGENIC_CAPTURE
        else:
            p, sreg = picks[STREAM_GROUP[fs]]
            if p == "none":
                rows.append({"fs": fs, "pathway": None, "eff": 0.0, "mtpa": 0.0})
                continue
            eff = net_efficiency(p, sreg)
        v = c * eff
        total += v
        rows.append({"fs": fs, "pathway": p, "eff": round(eff, 3), "mtpa": round(v, digits)})
    return rows, round(total, digits)


# --------------------------------------------------------------------------
def applicable_pathways(dom, avail=None):
    """Pathways that physically suit the region's dominant feedstock. Retrofit-only pathways
    (beccs_pp / wte_ccs / ad_ccs) are included only where an existing facility of that type is
    within reach (avail flag set)."""
    av = _avail(avail)
    if dom == "manure_wet":         # wet: never combustion, never solid-biomass (no biochar/burial)
        lst = ["injection", "bio_oil_htl"]   # direct injection, else HTL bio-oil (densified, haulable)
        if av["ad"]:
            lst.insert(1, "ad_ccs")
            lst.insert(1, "ad_ccs_inj")
        if av["ad_rng"]:
            lst.insert(1, "ad_rng_ccs")
            lst.insert(1, "ad_rng_ccs_inj")
        return lst
    if dom == "msw":
        lst = ["burial", "biochar"]
        if av["wte"]:
            lst.insert(0, "wte_ccs")
        if av["lf"]:               # gas-collecting landfill in range: both LFG pathways apply
            lst = ["lfg_ccs", "lfg_rng_ccs"] + lst
        return lst
    # dry: ag_dry / forestry_woody / mixed
    dry = ["beccs", "injection", "bio_oil", "burial", "biochar"]
    if av["pp"]:
        dry.insert(1, "beccs_pp")
    return dry


def fit_score(region, pathway, storage_access, avail=None, tcost=None):
    """Region-fit score for ranking: intrinsic KPI score + local modifiers. When a transport
    cost is supplied (`tcost` = per-payload delivered $/tCO₂), a storage-dependent pathway whose
    payload cannot be delivered under TRANSPORT_MAX_USD is hard-demoted (it is not viable here),
    and one below the cap takes the same graduated soft penalty the headline KPI uses."""
    av = _avail(avail)
    p = PATHWAYS[pathway]
    score = kpi_score(pathway, storage_access, region)
    density = region.get("feedstock_density")
    nutrient = region.get("nutrient_status")
    centralized = pathway in ("beccs", "beccs_pp", "wte_ccs")
    distributed = pathway in ("bio_oil", "bio_oil_htl", "biochar", "burial")

    if density == "diffuse" and centralized:
        score -= 10
    if density == "diffuse" and distributed:
        score += 4
    if p["needs_geologic_storage"]:
        if storage_access == "good":
            score += 4
        elif storage_access == "moderate":
            score -= 5
    if nutrient == "excess":
        if pathway in ("bio_oil", "bio_oil_htl", "biochar", "ad_ccs", "ad_rng_ccs"):
            score -= 8
        elif pathway in ("burial", "injection", "ad_rng_ccs_inj", "ad_ccs_inj"):
            score += 4
    if pathway == "beccs_pp":
        score += 8 if av["pp"] else -50
    if pathway in ("lfg_ccs", "lfg_rng_ccs"):
        score += 6 if av["lf"] else -50
    # transport-cost demotion (storage-dependent pathways only)
    if tcost and PATHWAY_PAYLOAD.get(pathway) is not None:
        tc = transport_cost_for(pathway, tcost)
        if tc is None or tc > TRANSPORT_MAX_USD or not composite_legs_ok(pathway, tcost):
            score -= 50               # cannot deliver its payload (no eligible well, or over cap)
        else:
            score -= TRANSPORT_KPI_PENALTY.get(transport_band(tc), 0)
    return score


def region_pros_cons(region, pathway, storage_access, nearest_km, avail, anchor, tcost=None):
    """Static profile pros/cons plus region-specific modifiers."""
    prof = PATHWAY_PROFILE[pathway]
    pros = list(prof["pros"])
    cons = list(prof["cons"])
    p = PATHWAYS[pathway]
    density = region.get("feedstock_density")
    nutrient = region.get("nutrient_status")

    # transport-cost note (storage-dependent pathways where a delivered cost is known)
    tc = transport_cost_for(pathway, tcost)
    if tc is not None and not composite_legs_ok(pathway, tcost):
        cons.insert(0, f"One transport leg (CO₂ to its store, or digestate to the injection site) exceeds "
                       f"the ${TRANSPORT_MAX_USD:.0f}/tCO₂ viability cap, so this pathway is not viable here")
    elif tc is not None:
        if tc > TRANSPORT_MAX_USD:
            cons.insert(0, f"Transport to the nearest operating well ~${tc:.0f}/tCO₂ — exceeds the "
                           f"${TRANSPORT_MAX_USD:.0f}/tCO₂ viability cap, so this pathway is not viable here")
        elif tc >= TRANSPORT_BANDS[1]:   # >= $66 (high band, still under cap)
            cons.append(f"Transport to the nearest operating well is costly (~${tc:.0f}/tCO₂)")

    if p["needs_geologic_storage"]:
        if storage_access == "good":
            pros.append("Proximate geologic storage here"
                        + (f" (~{nearest_km} km)" if nearest_km else ""))
        elif storage_access == "moderate":
            cons.append("Geologic storage only moderately accessible — transport adds cost")
        else:
            cons.append("Geologic storage is poor/absent here — a major constraint")

    if density == "diffuse":
        if pathway in ("beccs", "beccs_pp", "wte_ccs"):
            cons.append("Local biomass is diffuse — hauling to a central plant is costly")
        elif pathway in ("bio_oil", "bio_oil_htl", "biochar", "burial"):
            pros.append("Suits the region's diffuse, distributed biomass")
    elif density == "concentrated" and pathway in ("beccs", "beccs_pp", "wte_ccs"):
        pros.append("Biomass is concentrated — supports a central facility")

    if nutrient == "excess":
        if pathway in ("bio_oil", "bio_oil_htl", "biochar", "ad_ccs", "ad_rng_ccs"):
            # Nutrient return is a liability here, not a benefit: drop any nutrient pro.
            pros = [x for x in pros if "nutrient" not in x.lower()]
            cons.append("Returns nutrients to soils already in surplus here")
        elif pathway in ("burial", "injection", "ad_rng_ccs_inj", "ad_ccs_inj"):
            pros.append("Removes carbon and nutrients from an over-fertilized landscape")

    av = _avail(avail)
    if pathway == "beccs_pp":
        if av["pp"] and anchor:
            pros.append(f"Existing mill to retrofit: {anchor}")
        elif av["pp"]:
            pros.append("Existing pulp/bioenergy mill within procurement range to retrofit")
        else:
            cons.append("No existing pulp & paper mill within range to retrofit")
    if pathway == "wte_ccs":
        if av["wte"] and anchor:
            pros.append(f"Existing WtE plant to retrofit: {anchor}")
        elif not av["wte"]:
            cons.append("No existing waste-to-energy plant within range to retrofit")
    if pathway in ("ad_ccs", "ad_rng_ccs", "ad_ccs_inj", "ad_rng_ccs_inj"):
        gate = av[RETROFIT_GATE[pathway]]
        what = ("biomethane-upgrading plant" if pathway in ("ad_rng_ccs", "ad_rng_ccs_inj")
                else "anaerobic-digestion capacity")
        if gate and manure_ad_preferred(region):
            pros.insert(0, "Manure is already digested here — AD+CCS retrofits existing biogas plants")
        elif gate:
            pros.append(f"Existing {what} within range to retrofit")
        else:
            cons.append(f"No existing {what} within range to retrofit")
    if pathway in ("lfg_ccs", "lfg_rng_ccs"):
        if av["lf"] and anchor:
            pros.append(f"Large gas-collecting landfill to retrofit: {anchor}")
        elif av["lf"]:
            pros.append("Large gas-collecting landfill within range to retrofit")
        else:
            cons.append("No qualifying gas-collecting landfill within range to retrofit")
    if pathway == "lfg_rng_ccs" and region.get("_lfg_pref") == "rng":
        pros.append("Landfill already runs a gas-to-RNG project — the upgrading CO2 vent is cheap to capture")
    cons = debit_cons(pathway, region) + cons

    return pros[:4], cons[:4]


def debit_cons(pathway, region):
    """Region-specific cons quantifying the soil-carbon / fertilizer debits netted into efficiency."""
    d = pathway_debits(pathway, region)
    out = []
    if d["soc"] or d["fert"]:
        pct = lambda x: int(x * 100 + 0.5)    # half-up, matching the frontend's Math.round
        txt = (f"Net of counterfactual debits: {pct(d['gross'])}% gross − "
               f"{pct(d['soc'])} pts soil carbon the spread "
               f"{'digestate' if DEBIT_BASIS[pathway] == 'digestate' else 'manure'} would have built "
               f"({SOC_HORIZON_YR}-yr)")
        txt += (f" − {pct(d['fert'])} pts replacement fertilizer" if d["fert"]
                else " (no fertilizer debit: nutrient-surplus region)")
        out.append(txt)
    return out


def _ranked_entry(region, a, badge, storage_access, nearest_km, avail, anchor, tcost):
    pros, cons = region_pros_cons(region, a, storage_access, nearest_km, avail, anchor, tcost)
    deb = pathway_debits(a, region)
    return {
        "key": a,
        "label": PATHWAYS[a]["label"],
        "badge": badge,
        "feedstock": feedstock_group(region.get("dominant_feedstock")),
        "cdr_efficiency": deb["net"],
        "soc_debit": deb["soc"],
        "fert_debit": deb["fert"],
        "cdr_potential_mtpa": cdr_potential_mtpa(region, a, digits=3),
        "transport_usd": transport_cost_for(a, tcost),
        "cost_band": PATHWAYS[a]["cost_band"],
        "pros": pros,
        "cons": cons,
    }


def _fit_badge(sc):
    return "Strong fit" if sc >= 60 else ("Possible" if sc >= 45 else "Poor fit")


def build_ranked(region, rec_key, runner_key, storage_access, nearest_km,
                 avail, anchor, tcost=None):
    """Ordered best->worst list of applicable pathways with pros/cons + fit badge. `tcost`
    (per-payload delivered $/tCO₂) demotes storage-dependent pathways priced out of transport.
    The recommended + runner-up (dominant feedstock) lead; then all remaining options — the dominant
    feedstock's AND those of any other feedstock with a meaningful potential — merged by fit score,
    each tagged with its feedstock and CDR potential."""
    dom = region.get("dominant_feedstock")
    base = _base_dom(region)
    tc = tcost_for_dom(tcost, base, dom)
    apps = applicable_pathways(dom, avail)
    for k in (rec_key, runner_key):          # always include the engine's picks
        if k not in apps:
            apps.append(k)

    scores = {a: fit_score(region, a, storage_access, avail, tc) for a in apps}
    ranked = [_ranked_entry(region, rec_key, "Recommended", storage_access, nearest_km,
                            avail, anchor, tc),
              _ranked_entry(region, runner_key, "Runner-up", storage_access, nearest_km,
                            avail, anchor, tc)]
    rest = [(scores[a], _ranked_entry(region, a, _fit_badge(scores[a]), storage_access,
                                      nearest_km, avail, anchor, tc))
            for a in apps if a not in (rec_key, runner_key)]
    for sd in secondary_feedstocks(region, dom, avail):
        sreg = dict(region, dominant_feedstock=sd)
        stc = tcost_for_dom(tcost, base, sd)
        sapps = applicable_pathways(sd, avail)
        if sd == "msw":
            sapps = [a for a in sapps if a in MSW_CAPTURE_PATHWAYS]
        for a in sapps:
            sc = fit_score(sreg, a, storage_access, avail, stc)
            rest.append((sc, _ranked_entry(sreg, a, _fit_badge(sc), storage_access, nearest_km,
                                           avail, anchor, stc)))
    rest.sort(key=lambda t: -t[0])
    return ranked + [e for _, e in rest]


NO_OPTION_RATIONALE = (
    "No strong near-term BiCRS pathway here: municipal waste is the only significant feedstock "
    "but there is no waste-to-energy plant within range to retrofit with capture (and MSW is "
    "landfilled, not a removal feedstock), while other biomass — agricultural and forestry "
    "residues, manure — is limited. The options below are marginal at best."
)


def build_ranked_none(region, storage_access, nearest_km, avail, anchor):
    """Ranked list for a 'no good BiCRS option' region: the technically-applicable pathways,
    scored and badged honestly (no pinned recommendation)."""
    dom = region.get("dominant_feedstock")
    apps = applicable_pathways(dom, avail)
    scores = {a: fit_score(region, a, storage_access, avail) for a in apps}
    ranked = []
    for a in sorted(apps, key=lambda a: -scores[a]):
        sc = scores[a]
        badge = "Possible" if sc >= 45 else "Poor fit"
        pros, cons = region_pros_cons(region, a, storage_access, nearest_km, avail, anchor)
        ranked.append({
            "key": a, "label": PATHWAYS[a]["label"], "badge": badge,
            "feedstock": feedstock_group(dom), "cdr_potential_mtpa": cdr_potential_mtpa(region, a, digits=3),
            "cdr_efficiency": net_efficiency(a, region), "cost_band": PATHWAYS[a]["cost_band"],
            "soc_debit": pathway_debits(a, region)["soc"],
            "fert_debit": pathway_debits(a, region)["fert"],
            "pros": pros, "cons": cons,
        })
    return ranked


# --------------------------------------------------------------------------
# Rationale + caveats + flags
# --------------------------------------------------------------------------
def build_rationale(region, rec_key, storage_access, nearest_km,
                    has_retrofit, anchor_name, anchor_type, transport=None):
    """`transport` (optional) = {"usd": delivered $/tCO₂ for the recommended pathway, "km": routed
    transport distance, "well": destination name}. When present (US/CA/EU cost-based scopes), the
    storage description is framed in transport-cost terms rather than great-circle distance."""
    dom = region.get("dominant_feedstock")
    density = region.get("feedstock_density")
    nutrient = region.get("nutrient_status")
    p = PATHWAYS[rec_key]
    eff_pct = int(round(net_efficiency(rec_key, region) * 100))

    feed_desc = {
        "ag_dry": "dry agricultural residues",
        "forestry_woody": "woody forestry residues",
        "msw": "municipal solid waste",
        "manure_wet": "wet animal manure / biosolids",
        "mixed": "mixed biomass residues",
    }.get(dom, "biomass residues")

    if transport and transport.get("usd") is not None:
        # cost-based scopes: describe the delivered route to the chosen storage well
        km = transport.get("km")
        well = transport.get("well")
        det = f"~${round(transport['usd'])}/tCO₂ delivered" + (f" over ~{km} km" if km else "") \
            + (f" to {well}" if well else "")
        storage_desc = {
            "good": f"good (low-cost) geologic storage access ({det})",
            "moderate": f"moderate geologic storage access ({det})",
            "poor": "poor geologic storage access (no affordable route to a storage well)",
        }[storage_access]
    else:
        dist = f"{nearest_km} km" if nearest_km is not None else "no mapped"
        storage_desc = {
            "good": f"good geologic storage access (nearest qualifying storage ~{dist})",
            "moderate": f"moderate geologic storage access (~{dist})",
            "poor": "poor/absent geologic storage access",
        }[storage_access]

    anchor_clip = ""
    if has_retrofit and anchor_name:
        anchor_clip = f" with a retrofittable {anchor_type} anchor ({anchor_name})"

    base = f"{density.capitalize()} {feed_desc}, {nutrient} nutrient status, {storage_desc}"

    if rec_key == "beccs_pp":
        return (f"{base}{anchor_clip} -> BECCS retrofit of existing pulp & paper / bioenergy "
                f"maximizes CDR efficiency ({eff_pct}%) plus energy co-product -- Frontier's "
                f"top-preferred use of biomass.")
    if rec_key == "beccs":
        return (f"{base}{anchor_clip} -> BECCS (combustion + capture) delivers {eff_pct}% CDR "
                f"efficiency with an energy co-product, Frontier's most-preferred pathway where "
                f"feedstock is concentrated near storage.")
    if rec_key == "wte_ccs":
        return (f"{base} -> WtE + CCS captures biogenic CO2 from municipal waste already being "
                f"combusted ({eff_pct}% CDR efficiency, energy co-product).")
    if rec_key == "lfg_ccs":
        return (f"{base}{anchor_clip} -> no WtE plant in range, but a large gas-collecting landfill "
                f"is: combusting its collected landfill gas and capturing the ~100%-biogenic CO2 "
                f"(LFG+CCS, ~{eff_pct}% of the collected-gas carbon) turns a fugitive-methane source "
                f"into removal. Only the captured CO2 is counted as CDR; avoided methane is a "
                f"co-benefit.")
    if rec_key == "lfg_rng_ccs":
        return (f"{base}{anchor_clip} -> the landfill runs/plans a gas-to-RNG project, whose "
                f"upgrading step already vents a near-pure CO2 stream that is cheap to capture "
                f"(LFG-RNG+CCS). The RNG displaces fossil gas; only the separated CO2 is removal "
                f"(~{eff_pct}% CDR efficiency), the RNG carbon being avoidance, not CDR.")
    if rec_key == "injection":
        if dom == "manure_wet":
            return (f"{base} -> wet wastes are unsuited to combustion (thesis sec 2.2); Vaulted-style "
                    f"slurry injection delivers ~{eff_pct}% net CDR efficiency (after the forgone-"
                    f"soil-carbon and fertilizer-replacement debits) with PFAS-destruction co-benefit.")
        return (f"{base} -> with proximate geologic storage, Vaulted-style slurry injection is "
                f"cheaper on balance than bio-oil for these residues and removes more carbon "
                f"(>{eff_pct - 1}% CDR efficiency): raw biomass is injected at nearby wells rather "
                f"than pyrolyzed to densify it for long-haul transport. Bio-oil overtakes only as "
                f"wells get more distant.")
    if rec_key in AD_INJ_PARENT:
        cap = ("captures the near-pure CO2 its biomethane upgrading already vents"
               if rec_key == "ad_rng_ccs_inj" else
               "combusts the biogas on site and captures all its carbon")
        return (f"{base} -> much of the manure here already flows to anaerobic digesters, so the "
                f"retrofit {cap} AND injects the digestate (~{round(DIGESTATE_C_SHARE * 100)}% of the "
                f"feed carbon) into geologic storage instead of spreading it: ~{eff_pct}% net CDR "
                f"efficiency after the forgone-soil-carbon and fertilizer-replacement debits, versus "
                f"~{round(net_efficiency(AD_INJ_PARENT[rec_key], region) * 100)}% without injection.")
    if rec_key in ("ad_ccs", "ad_rng_ccs"):
        if rec_key == "ad_rng_ccs":
            how = (f"capturing the near-pure CO2 its biomethane upgrading already vents ({eff_pct}% "
                   f"of the manure carbon; the RNG carbon is avoidance, not CDR)")
        else:
            how = (f"combusting the biogas on site and capturing all its carbon ({eff_pct}% of the "
                   f"manure carbon; the rest stays in the digestate)")
        if manure_ad_preferred(region):
            return (f"{base} -> much of the manure here already flows to anaerobic digesters, so "
                    f"AD+CCS retrofits existing biogas plants by {how}, and is preferred over "
                    f"injection.")
        return (f"{base} -> anaerobic digestion + CCS, {how}; never combustion of the raw "
                f"feedstock.")
    if rec_key == "bio_oil":
        return (f"{base} -> diffuse residues distant from concentrated storage favor modular "
                f"bio-oil sequestration via pyrolysis (Charm-style roving model, ~{eff_pct}% CDR "
                f"efficiency) returning biochar + nutrients.")
    if rec_key == "bio_oil_htl":
        return (f"{base} -> wet feedstock far from affordable geologic storage favors hydrothermal "
                f"liquefaction (HTL) to a stable bio-crude (~{eff_pct}% CDR efficiency): it handles "
                f"the wet biomass without drying and densifies the carbon for haulage to a distant "
                f"well. Pricier than direct injection, so used only where storage is distant.")
    if rec_key == "burial":
        return (f"{base} -> with excess nutrients and no viable geologic storage, biomass burial "
                f"offers >{eff_pct - 1}% CDR efficiency at low cost without needing CO2 storage "
                f"(Kodama/Graphyte model).")
    if rec_key == "biochar":
        return (f"{base} -> distributed biochar returns nutrients to soils ({eff_pct}% CDR "
                f"efficiency); lower preference but storage-independent.")
    return base


# Wildfire-management residue outside the quantified streams (US: FACTS+TWIG; Portugal: modelled).
# Caveats, not tonnage: docs/wildfire_research/scoping_europe.md, scoping_row.md (2026-10-19).
_WF_MED = ("Mediterranean wildfire fuel management (shrub clearing, fuel breaks, thinning) generates "
           "woody residue, mostly left, mulched or burned today, but no open treated-area or biomass "
           "data exist here, so it is not quantified (Portugal is modelled from AGIF in the Europe scope).")
WILDFIRE_CAVEAT = {
    "AUS": ("Wildfire fuel reduction here is mostly hazard-reduction burning, which leaves no collectable "
            "biomass; mechanical treatment was ~10% of NSW's 2023-24 program (13,840 of 139,927 ha, "
            "secondary source). Not quantified."),
    "CHL": ("Mandated plantation firebreaks and post-megafire (2017, 2023) salvage generate woody residue, "
            "but only firebreak length (km) is reported; not quantified."),
    "TUR": "Wildfire fuel-management work is reported only as firebreak km or single years; not quantified.",
    "ISR": "Wildfire fuel-management work is reported only as firebreak km or single years; not quantified.",
    "KOR": ("Post-wildfire salvage after the 2025 fires (~104,000 ha burned, unverified) is not reported as "
            "a volume; not quantified."),
    "ZAF": ("Invasive alien plant clearing (Working for Water) is a large woody stream — e.g. 551,550 t on "
            "8,900 ha within 50 km of the Coega IDZ (Mugido et al. 2014, S. Afr. J. Sci.) — but no "
            "national initial-clearing area or biomass is available, so it is not quantified."),
    "IN-Uttarakhand": ("Chir-pine needle collection for fire prevention is a documented stream (modelled "
                       "potential ~1.3 Mt/yr in Uttarakhand, unverified); actual collection is small. "
                       "Not quantified."),
    "IN-Himachal_Pradesh": ("Chir-pine needle collection for fire prevention is a documented stream; "
                            "actual collection is small. Not quantified."),
    "IND": ("Chir-pine needle collection for fire prevention (Uttarakhand, Himachal Pradesh) is a "
            "documented stream; actual collection is small. Not quantified."),
    "PRT": ("The Europe scope adds a MODELLED wildfire fuel-management residue for mainland Portugal "
            "(~0.16 Mt DM/yr, AGIF reported area x 2.3 t/ha); not included in this national figure."),
}
for _c in ("ESP", "GRC", "ITA", "HRV", "CYP", "FRA"):
    WILDFIRE_CAVEAT[_c] = _WF_MED
WILDFIRE_MED_NUTS = {"ES", "EL", "IT", "HR", "CY"}
WILDFIRE_MED_FR = {"FRI1", "FRJ1", "FRJ2", "FRK2", "FRL0", "FRM0"}


def wildfire_caveat(region):
    """Caveat for wildfire-management residue that is NOT quantified here (or modelled), else None.
    Global scope: by region id (ISO3 or India state id). Europe scope: Mediterranean NUTS-2."""
    rid = region.get("id") or ""
    if rid.startswith("EU-"):
        nuts, cntr = region.get("nuts_id") or rid[3:], region.get("cntr") or rid[3:5]
        if cntr == "PT":
            return ("Forestry here includes a MODELLED wildfire fuel-management residue (AGIF mainland "
                    "fuel-management area x 2.3 t DM/ha collected, allocated by woodland + shrubland "
                    "area); AGIF's reported area excludes most private and municipal work.") \
                if num(region.get("forestry_residues_fuels_odt_mt")) > 0 else None
        if cntr in WILDFIRE_MED_NUTS or nuts in WILDFIRE_MED_FR:
            return _WF_MED
        return None
    return WILDFIRE_CAVEAT.get(rid)


def build_caveats_flags(region, rec_key, runner_key, only_low_conf, anchor_type,
                        nutrient_alt=False):
    caveats = []
    flags = []
    dom = region.get("dominant_feedstock")

    # Note: burial-related explainer caveats (excess-nutrient rationale, burial durability)
    # are intentionally omitted -- the internal Frontier audience already knows them. The
    # durability trade-off still appears in the ranked-options pros/cons. Frontier-exclusion
    # flags (corn-ethanol, RNG, purpose-grown) are retained below.

    # National-rollup caveat for large heterogeneous countries
    if region.get("level") == "country" and region.get("id") in LARGE_HETEROGENEOUS:
        extra = (" See the subnational (state/province) cells for spatially-resolved recommendations."
                 if region.get("id") in HAS_SUBNATIONAL else "")
        caveats.append(
            "National rollup -- feedstock type/density, storage access, and nutrient status "
            "vary substantially sub-nationally; the optimal pathway is local." + extra
        )

    # Storage-confidence caveat
    if only_low_conf:
        caveats.append(
            "Only low-confidence geologic storage mapped nearby (e.g. cratonic / basalt "
            "settings); treated as no viable storage pending appraisal."
        )

    # (RNG+CCS / AD+CCS is no longer flagged as excluded -- Frontier is open to it as an
    #  offtake option. Its partial-CDR trade-off is surfaced in the ranked-options cons.)

    # Corn-ethanol exclusion: a US phenomenon. Scope to US regions so we do NOT mislabel
    # sugarcane ethanol (Brazil/Argentina/Colombia) or wheat ethanol (UK) -- which Frontier
    # does not exclude -- as corn ethanol.
    notes = (region.get("notes") or "").lower()
    country = region_country(region)
    if country == "USA" and (anchor_type == "ethanol" or "corn" in notes):
        flags.append(
            "Corn-ethanol+CCS excluded by Frontier (food/land competition, marginal "
            "additionality, thesis exclusions); not recommended despite local ethanol capacity."
        )

    # Never recommend purpose-grown crops -- guarded by construction, but flag if the
    # feedstock narrative leans on dedicated energy crops.
    if "energy crop" in notes or "purpose-grown" in notes or "miscanthus" in notes or "switchgrass" in notes:
        flags.append(
            "Purpose-grown energy crops excluded by Frontier (land-use competition, "
            "thesis exclusions); recommendation uses residues only."
        )

    wf = wildfire_caveat(region)
    if wf:
        caveats.append(wf)
    return caveats, flags
