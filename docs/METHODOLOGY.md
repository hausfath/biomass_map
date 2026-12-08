# BiCRS Atlas — Methodology & Sources

Internal Frontier strategy tool. Every estimate in the map carries an uncertainty range
and a cited source, surfaced in each region's detail panel. This document records the
data sources, assumptions, formulas, and caveats behind those numbers.

The atlas operationalizes the central claim of Frontier's BiCRS purchasing POV:
**the optimal BiCRS pathway is local** — it depends on feedstock type (wet vs. dry, woody
vs. herbaceous), feedstock density (concentrated vs. diffuse), proximity to geologic CO₂
storage, nutrient status, and the presence of retrofittable facilities.

---

## 1. Coverage & resolution

- **Global, country-level** for all layers (82 countries carry feedstock data — every major
  biomass-producing economy).
- **Subnational** resolution for the four largest, most internally heterogeneous biomass
  countries: **US states** (DOE Billion-Ton Report), **Canadian provinces** (StatCan / NRCan),
  **Indian states** (MNRE biomass atlas / Hiloidhari et al.), and **Chinese provinces** (NBS
  Statistical Yearbook / Guo et al. 2023). These are drawn as province/state cells instead of a
  single national polygon, since the optimal pathway varies strongly within them (e.g. coastal
  vs. interior China, the Punjab stubble belt vs. southern India, BC forestry vs. Prairie ag).
- The national rollup record for these four still exists (reachable by deep-link) but is flagged
  `superseded_by_subnational` and excluded from the global CDR total to avoid double-counting.
- Regions without compiled data render grey ("no data"); the long tail of small economies is
  not yet populated. This is deliberate — coverage follows data availability, and the thesis
  concentrates accessible waste biomass in the US, Europe, China, and Southeast Asia.

Geometry: Natural Earth 1:50m admin-0 countries + admin-1 provinces/states (US, Canada, India,
China), slimmed to `{id, name}` and bundled as JS (`data/geo/geometry.js`) so the page runs
offline.

---

## 2. Feedstock supply

All tonnages are **recoverable** biomass in million tonnes oven-dry per year (Mt odt/yr),
except MSW which is wet tonnes. Estimates are modelled, not measured inventories; ranges
reflect cross-source spread.

| Feedstock | Method & primary sources |
|---|---|
| **Agricultural residues** | Crop production (FAOSTAT; USDA NASS for US; Eurostat for EU) × residue-to-product ratios × **~30% sustainable removal cap** (the conservative end; rest left for soil carbon/erosion/nutrients). Applied where we compute recoverable from gross; regions taken from a published net/technical potential (e.g. EU JRC-S2BIOM, Australia Crawford 2016) retain that source's own removal assumption. Cross-checked against Slade et al. 2014, IEA 2022, Tripathi et al. 2019, DOE 2023 Billion-Ton Report (US, incl. state level). |
| **Forestry residues** | Logging + processing residues from FAO FRA, DOE Billion-Ton (US), JRC-S2BIOM (EU), NRCan (Canada). |
| **MSW** | World Bank *What a Waste 2.0* (2018) country totals + treatment shares; EPA (US), Eurostat (EU). Biogenic fraction applied: **US ≈ 0.61, EU ≈ 0.50**, higher (~0.55–0.70) in LMICs due to greater organic content. Only the biogenic share counts toward CDR. |
| **Animal manure** | FAO livestock heads × excretion/dry-matter factors; IEA *Outlook for Biogas and Biomethane* (2020). Dry-matter basis. |
| **Human / WWTP biosolids** | IEA biogas outlook; sewage sludge dry solids ≈ population × treatment coverage × solids factor. |

### Derived classifications (drive the recommendation engine)
- `dominant_feedstock` ∈ {ag_dry, forestry_woody, msw, manure_wet, mixed}
- `feedstock_density` ∈ {concentrated, diffuse} — diffuse ag favors distributed pathways (bio-oil, biochar)
- `nutrient_status` ∈ {low, moderate, excess} — *excess* (e.g. China, Netherlands, Denmark; high
  fertilizer use / intensive livestock) makes high-removal pathways (incl. burial) tolerable or
  favored, since nutrient export is less of a constraint (thesis §2.2).

### Sanity check vs. thesis
Country-level sums: **ag residues 1.84 Gt + forestry 0.60 Gt = 2.45 Gt odt/yr**. This sits just
**below** the thesis biomass range of 2.8–4.0 Gt odt **by design** — that range reflects a higher
(~40%) residue-removal assumption, whereas we apply a more conservative **~30%** sustainable-removal
cap (see Feedstock supply, above), which alone lowers the ag stream ~25%. At ~1.47 tCO₂/odt and ~90%
efficiency that is ~3.2 Gt CO₂/yr of gross potential — still within the thesis 2–5 Gtpa. Global MSW
≈ 1.7 Gt/yr (World Bank global ≈ 2.0 Gt; we cover the major producers).

---

## 3. CO₂ storage

Proximity to viable storage is the key factor distinguishing geologic pathways (BECCS,
injection, WtE+CCS) from storage-independent ones (bio-oil, burial, biochar).

- **Projects** (`kind: site`): operational/under-construction/planned dedicated geologic
  storage and large CCS-with-storage projects — Sleipner, Snøhvit, Northern Lights, Quest,
  ADM Decatur (Illinois), Gorgon, Sinopec Qilu, Tomakomai, Porthos, Greensand, Ravenna (Eni,
  Italy), Petrobras Santos pre-salt (Brazil — the world's largest CO₂ injection), the UK North
  Sea clusters (Endurance, HyNet/Liverpool Bay, Viking), Kasawari (Malaysia), Tangguh
  (Indonesia), Ras Laffan (Qatar), and more. Source: Global CCS Institute Status Report (2024),
  IEA CCUS database, company announcements.
- **Basins** (`kind: basin`): basin-level theoretical capacity (Gt) graded by confidence
  (high/medium/low). Sources: US DOE NATCARB / NETL Carbon Storage Atlas, EU CO2StoP,
  CO2CRC (Australia), and regional storage assessments.

Basin capacities are theoretical and require site appraisal before they can be relied upon.
Storage access is still **poor** in large-biomass regions such as Sub-Saharan Africa (cratons)
and interior India (low-permeability Deccan basalts), pushing them toward burial / bio-oil.
Parts of Southeast Asia and offshore Brazil that once looked storage-limited now host real
offshore CCS projects (e.g. Tangguh, Kasawari, Santos pre-salt), so those regions shift toward
geologic pathways where the biomass is also accessible.

---

## 4. Retrofit-candidate facilities

Existing biogenic-CO₂ point sources that could be retrofitted with capture — pulp & paper
mills, waste-to-energy plants, bioenergy stations, ethanol plants, biogas/AD. Includes the
BiCRS projects named in the thesis (Stockholm Exergi, Ørsted, CO280, Hafslund Celsio, Drax,
ADM, etc.). `est_biogenic_co2_mtpa` and a `retrofit_score` (high/medium/low) capture scale and
retrofit attractiveness. Sources: IEA Bioenergy, company reports, Global CCS Institute, CEWEP
(European WtE), industry registries.

Retrofits are "low-hanging fruit" for near-term BECCS (thesis §2.3): existing biomass logistics
and combustion/grid infrastructure reduce execution risk.

**Retrofit anchors** shown in a region's recommendation are matched by actual location — US
states use point-in-polygon, so a state shows an anchor only if a facility physically sits in it
(most show "none mapped"). Greenfield developers and aggregation hubs (e.g. Arbor, a greenfield
new-build; Super6, a CO₂ aggregation platform) are flagged `existing: false` and never serve as
anchors, since they are not existing facilities one can retrofit.

---

## 5. Best-use-of-biomass recommendation engine

A deterministic, transparent rule set (`scripts/build_recommendations.py`) encoding Frontier's
KPI priority — **CDR efficiency › emissions-avoiding co-product › other co-benefits** — modulated
by storage proximity, retrofit availability, feedstock moisture/density, and nutrient status.

### Pathway constants (thesis §2.1)
| Pathway | CDR efficiency | Cost band ($/tCO₂) | Co-product |
|---|---|---|---|
| BECCS (heat/elec) | 80% | $200–225 | energy |
| BECCS pulp & paper | 80% | $200–225 | energy |
| WtE + CCS | 55% | ~$100–200 | energy |
| Landfill gas + CCS | 52% | $100–200 | energy |
| Landfill-gas RNG + CCS | 33% | $80–180 | low-C fuel (RNG) |
| Biomass waste injection | 90% gross; manure/biosolids net ≈ 75% (Europe) / 70% (elsewhere), 81% in nutrient-surplus regions | $125–285 | PFAS destruction |
| Bio-oil (pyrolysis) | 65% | $140–360 | biochar/nutrients |
| Bio-oil (hydrothermal liquefaction) | 50% gross; manure net ≈ 35% (Europe) / 30% (elsewhere) | $200–400 | nutrients |
| Biomass burial | 90% | <$100–150 | none |
| AD + CCS (all biogas carbon: on-site combustion / fuel cell) | 40% (derived) | $145–300 | energy |
| AD RNG + CCS (capture the upgrading-vent CO₂, sell the biomethane) | 18% (derived) | $80–180 (by analogy to LFG-RNG+CCS) | low-C fuel (RNG) |
| AD RNG + CCS + digestate injection | 68% gross; net ≈ 53% (Europe) / 47% (elsewhere), 61% surplus | $113–257 (C-weighted blend) | low-C fuel (RNG) |
| AD + CCS (all carbon) + digestate injection | 90% gross; net ≈ 75% (Europe) / 69% (elsewhere), 83% surplus | $134–292 (C-weighted blend) | energy |
| Biochar | 30% | ~$100–200 | nutrients |

**AD + CCS efficiencies (derived, 2026-09-25).** The engine applies `cdr_efficiency` to the feed's
dry-matter carbon (manure/biosolids odt × 1.47 tCO₂/odt), so the AD coefficients are derived on
that basis in `scripts/engine_core.py` (`AD_EFF_RNG`, `AD_EFF_ALLC`) from a representative dairy
slurry: FNR 17 Nm³ CH₄/t fresh matter at 9% dry matter (8–10%) → ~189 Nm³ CH₄/odt; biogas 57% CH₄
(55–60%) → ~143 Nm³ CO₂/odt. Only ~45% of slurry carbon becomes biogas (the rest, largely lignin,
stays in the digestate). Upgrading-vent CO₂ ≈ 0.19 of feed carbon × 0.95 capture = **0.18**; all
biogas carbon ≈ 0.45 × 0.90 flue/fuel-cell capture = **0.40** (range ≈ 0.15–0.20 and 0.36–0.45 over
8–10% DM and 55–60% CH₄). These replace a single 0.37, which was the midpoint of the Frontier POV's
two AD rows (*"~44% (from Reverion)"* for fuel-cell AD+CCS and *"~30%, if there's no leakage of
intentionally produced methane"* for traditional/RNG AD+CCS). The POV gives no feedstock basis;
~30% matches crop feedstock (maize silage converts far more of its carbon to biogas), not slurry.
*Sensitivity (POV values 0.30 / 0.44, rebuilt and diffed 2026-09-25):* zero changes to recommended,
runner-up, or ranked-list order in the Europe, Canada and global scopes (the manure branch chooses AD
by AD maturity, not by efficiency); AD CDR on recommended regions rises Europe 9.5 → 15.2 Mt/yr,
global 5.0 → 8.3, Canada 0.3 → 0.4. Methane slip is not netted in the coefficient; it is a debit of ~12% of
captured CO₂ per 1% of CH₄ lost (GWP100) and is listed in the pathway cons.

**Which AD variant.** Mirroring the landfill-gas pair, the engine retrofits what is there: an
**upgrading (biomethane) digester** in reach → AD RNG+CCS (what operating projects such as Nature
Energy/BioCirc and Future Biogas do); only **CHP digesters** → all-carbon AD+CCS. US: AgSTAR
"Biogas End Use" CNG / pipeline gas marks upgrading plants. Europe/Canada/global AD data carry no
output type yet, so the RNG gate falls back to the any-digester gate (**interim**, until the
plant-level inventory in `docs/ad_research/PLAN.md` lands).

**AD + CCS + digestate injection (2026-10-19).** Each AD variant has a twin that also injects the
digestate into geologic storage (biomass-injection site) instead of spreading it. Digestate carbon =
the feed carbon not converted to biogas, from the same derivation (`DIGESTATE_C_SHARE` ≈ 0.55), so
biogas + digestate always sum to the feed. Gross efficiency = parent capture + 0.55 × the injection
process factor (0.90): **0.68** (RNG) and **0.90** (all-carbon). Cost bands and transport are
carbon-weighted blends of the CO₂ leg and the digestate leg; digestate hauls ~1.16× raw slurry per
tCO₂ on the engine's as-injected solids basis (digestion removes carbon, not ash; 20% ash assumed).
**Each leg must clear the $100/tCO₂ cap on its own** (a cheap digestate leg cannot subsidise an
over-cap CO₂ leg); otherwise the engine falls back to the plain AD variant (digestate spread). In
mature-AD regions with storage near, the digestate-injection twin now leads; the plain variant is
runner-up. No project or protocol yet injects *digested* manure (Vaulted Deep and the Isometric
Biomass Geological Storage protocol cover raw slurry / biosolids), flagged in the pathway cons.

**Soil-carbon and fertilizer debits (2026-10-19).** Pathways that take manure/biosolids carbon off
the land are netted for what the spread material would have done (research in
`docs/ad_research/digestate_injection_soil_carbon.md`). Applied only in wet-manure regions to:
raw-slurry **injection** and **HTL bio-oil** (counterfactual: raw slurry spread) and the two
**digestate-injection** twins (counterfactual: digestate spread at the existing digester). Plain
AD+CCS keeps spreading its digestate (no debit). Dry-residue pathways carry no debit: the residue
supply already applies a ~40% sustainable-removal cap for soil carbon.
- *Forgone soil carbon:* share of applied digestate carbon still in soil after H years, Yasso07 run
  of Tampio et al. (2024): *"after 25 years, only around 20-27 % of the added C was left in the soil
  and after 100 years, only 3-4 %"*; interpolated 15 yr 34%, **50 yr 13% (central horizon,
  Isometric feedstock-module fallback)**, 100 yr 3.5%. Per unit feed carbon: digestate 0.55 × 13% =
  0.072; raw slurry × 1.18 (Tampio stable-C shares 26% raw vs 21–23% digested) = 0.085. Raw vs
  digested per feed C ranges from ~1.0 (Thomsen 2013) to ~2 (Karki 2013 Daisy run).
- *Fertilizer replacement:* manure N 0.116 kg per kg feed C, mineral-fertilizer equivalence 0.45
  (raw) / 0.60 (digestate), **production emissions only** (Hoxha & Christensen 2019, IFS 805,
  ammonium nitrate: EU 3.32, North America 6.71 kg CO₂e/kg N; non-European regions use 6.71); P₂O₅
  0.4 × N mass at ~1.2 kg CO₂e/kg (unverified); field N₂O excluded (IPCC applies the same EF1 to
  manure and synthetic N). Debit 0.06 (raw, Europe) to 0.14 (digestate, elsewhere) of feed carbon.
  **Zero in nutrient-surplus regions** (no replacement needed; removing nutrients is a co-benefit).
- Both debits are shown separately on each card ("net of counterfactual debits: X% gross − …").
- *Methods choice to revisit:* HTL from manure carries the full fertilizer debit (assumes no nutrients
  return to land). In practice the HTL aqueous phase retains much of the N and K and the solids the P,
  so this is conservative. With no HTL fertilizer debit, recommended HTL CDR rises US 11.5 → 15.8,
  Europe 10.7 → 12.6, Canada 1.9 → 2.6 Mt/yr (HTL regions outside nutrient surplus).
- *Limitation:* the global scope has no transport model, so its digestate-injection twins (NLD, BEL,
  DNK: 17.1 Mt/yr) are not checked for injection-site reach (as for raw injection there).
- *Not counted:* avoided storage methane, digestate fugitive CH₄/NH₃, capture energy, digestate
  handling losses (Tampio: 12–17% of carbon unaccounted; would lower digestate rows by up to ~0.1).

*Effect (vs the AD-split build):* raw manure injection 0.90 → 0.75 net (Europe); HTL from manure
0.50 → 0.35. Recommendation changes: Europe 5 regions AD RNG+CCS → AD RNG+CCS + digestate injection
(all UK: Lancashire, East Yorkshire & N Lincs, North Yorkshire, Shropshire & Staffs, Gloucs/Wilts/
Bristol, injecting to prospective salt caverns); global 3; US and Canada none (the four Central
Valley dairy counties fail the per-leg rule: CO₂ leg $134–152/tCO₂). Recommended-pathway CDR:
Europe 252.4 → 247.6, US 383.0 → 366.1, Canada 47.6 → 45.3 Mt/yr. UK total 13.8 → 13.9 Mt/yr.
*Sensitivity (rebuilt and diffed):* zero recommendation changes in any scope under a 15-yr or 100-yr
horizon or solid-fraction-only injection (35% of digestate C, 15% of N, 25% of P to solids;
the C share is unverified). Europe recommended CDR: 15 yr 241.4, 100 yr 250.4, solids-only 246.7 Mt/yr.

### Logic (first match wins)
1. **Wet manure** → wet biomass has **no solid-feedstock options** — biochar and burial both need
   dry/solid biomass and are never used here. AD+CCS and slurry injection both place CO₂ (or the
   slurry) into geologic storage, so — like BECCS and WtE+CCS — **both require storage proximity**.
   With storage near: AD+CCS where the region's **AD maturity** is high enough that a large existing
   digester industry can be retrofitted (see below), otherwise direct **injection**. With storage
   **poor** (or where injection's wet-slurry transport exceeds the $100/tCO₂ cap), → **HTL bio-oil**:
   hydrothermal liquefaction densifies the wet feedstock so it can be hauled. Bio-oil is pricier and
   less preferred than direct injection, so it leads only when storage is distant/expensive.
   *Never combustion, biochar, or burial.*

   **AD maturity (data-driven).** Whether AD+CCS leads over injection is set by a continuous
   `ad_maturity` index ∈ [0,1] — *the share of a region's organic/manure AD potential already
   realized as biogas/biomethane* (the IEA "utilization" framing: EU avg ~40%, US/China/India <5%).
   AD+CCS leads where `ad_maturity ≥ 0.15` (a tunable threshold). This replaces a former hardcoded
   list of "mature-AD countries". **Country scores** are transcribed from IEA *Outlook for Biogas
   and Biomethane* (2025, the potential denominator + utilization framing), FAOSTAT bioenergy
   (biogas production), IRENA (capacity cross-check) and the EBA Statistical Report — e.g. Germany
   0.85, Denmark 0.70, Italy 0.45, Netherlands/UK 0.35, France/Sweden/Belgium 0.30; USA 0.03,
   Canada 0.14, China 0.07, India 0.04. Notably the *data* places Spain (0.10), Poland (0.08) and
   Ireland (0.06) **below** threshold despite large potential — their AD industries are barely
   built out — so they lead with injection, a correction over the old subjective list.
   **Sub-national** scores override the country value where real facility data exists: US states
   from EPA AgSTAR digester capacity ÷ state manure potential (California 0.26 — the Central-Valley
   dairy-digester cluster — Vermont, Arizona above threshold); Canada provinces from Canadian Biogas
   Association fleet shares ÷ provincial manure (**Ontario 0.41 and BC 0.49 lead with AD+CCS**;
   Quebec 0.11, Alberta 0.03 lead with injection); EU NUTS-2 refined by AD-facility density within
   each country. Built by `scripts/build_ad_maturity.py` → `data/processed/ad_maturity.json`.
2. **MSW** → capture the biogenic CO₂ from waste already being managed, where storage is near:
   - a **WtE + CCS** retrofit where an existing waste-to-energy plant is within ~50 km (it combusts
     the whole waste stream — preferred where present);
   - else, where a **large gas-collecting landfill** is within ~40 km, a **landfill-gas** pathway,
     chosen to retrofit the landfill's *existing* infrastructure: if the anchor landfill **already
     produces RNG**, → **landfill-gas RNG + CCS** (capture the near-pure CO₂ the gas-upgrading step
     already vents — cheap capture); otherwise → **landfill gas + CCS** (combust the collected gas
     and capture the ~100%-biogenic CO₂). The other variant is the runner-up. (RNG+CCS has lower CDR
     — the RNG carbon is combusted downstream as *avoidance*, not removal — but where an RNG plant
     exists the realistic retrofit is to capture its vent, not tear it out to combust.) **Only the
     captured biogenic CO₂ is counted as CDR**; avoided fugitive methane is a co-benefit, not removal
     — and uncollected methane (gas collection ~75%) is the key uncertainty.
   - with **neither** a WtE plant nor a qualifying landfill in range (or no storage), municipal waste
     is merely landfilled, not a standalone removal feedstock → re-evaluate on the region's
     next-significant feedstock, else "no viable pathway". (Landfill data is the **US scope only**
     today — EPA LMOP; the other scopes lack an equivalent gas-collection dataset, so they fall back
     to the WtE-or-reroute logic.)
3. **Woody / concentrated dry ag** → BECCS where storage is good/moderate, as the **pulp & paper
   retrofit (`beccs_pp`) whenever an existing mill is within reach** (good *and* moderate storage
   alike — the retrofit leverages existing logistics and lower execution risk, and needs the same
   geologic storage as greenfield BECCS), else greenfield BECCS. If storage poor → burial (excess
   nutrients) or bio-oil. Runner-up is **injection** at good storage (it beats bio-oil there — see
   below), **bio-oil** at moderate (densified carbon hauls cheaper when wells are farther).
4. **Diffuse dry ag** → **injection where geologic storage is proximate** (good access), else
   bio-oil (Charm roving model) where wells are distant, or biochar; burial if poor storage +
   excess nutrients.
5. **Mixed / fallback** → BECCS (good storage + retrofit), burial (poor storage), else BECCS.

#### Two bio-oil routes: pyrolysis (dry) vs. HTL (wet)
Bio-oil is split into two pathways by feedstock moisture: **`bio_oil` — pyrolysis** densifies *dry*
biomass (crop/forestry residues; the Charm-style roving model), and **`bio_oil_htl` — hydrothermal
liquefaction** processes *wet* biomass (manure/biosolids) directly without drying. Both densify the
carbon into a haulable bio-crude injected at a well, so both win over direct injection only at
distance; HTL is the costlier, earlier-stage route. The engine never crosses them — dry feedstocks
use pyrolysis, wet feedstocks use HTL.

#### Injection vs. bio-oil for dry residues
Frontier is bullish on Vaulted-style slurry injection: it handles the same dry crop residues
as bio-oil, has higher CDR efficiency (>90% vs. ~65%), and is cheaper on balance — so where
geologic storage (injection wells) is **proximate** it is preferred over bio-oil. Bio-oil's
advantage is only at distance: pyrolysis densifies the carbon (less-carbon-dense raw biomass is
expensive to haul), so it wins when wells are far. The engine therefore routes dry-residue
removal to **injection at good storage access** and **bio-oil (pyrolysis) at moderate/poor access**.
In excess-nutrient regions where injection leads, **burial** is surfaced as the alternative rather
than bio-oil, since bio-oil returns nutrients to soils that are already in surplus.

### Storage proximity
Combines two signals and takes the more favorable: (a) haversine distance from region centroid
to the nearest qualifying project or high/medium basin (good <500 km, moderate <1000 km), and
(b) qualifying storage **within the same country**, graded by confidence. The in-country signal
corrects centroid bias for large countries (e.g. the US, whose Kansas centroid is >500 km from
Gulf Coast / Illinois basins despite world-class in-country storage).

### KPI score (0–100, for coloring/ranking)
`60·efficiency + 25·(energy co-product) + 15·(co-benefit) − 10·(needs storage but poor access)`.

### CDR potential
Two numbers per region (2026-12-08):

- **Recommended-pathway potential** (`cdr_potential_mtpa`): the dominant feedstock group at the
  recommended pathway's efficiency. This is the figure on the recommendation card.
- **Total, all feedstocks** (`cdr_potential_total_mtpa`, with the split in `potential_by_feedstock`):
  every stream at the pathway the decision tree picks for it. This is the headline statistic and the
  bar chart at the bottom of the region panel. `engine_core.feedstock_potentials` builds it:
  - The group the recommendation was made on keeps the recommended pathway.
  - The other groups (crop + forestry residues, manure + biosolids) are decided afresh on their own
    feedstock with the same rules and the same transport cap. A wet stream with no reachable store
    gets no credit (10 EU regions).
  - MSW is always credited as residual waste to WtE + CCS, new or retrofit, including where the
    recommendation is a landfill-gas retrofit or "no viable pathway". This is technical potential,
    not a claim that a plant exists.

Stream carbon (`engine_core.stream_co2`), aligned with the CDR potential atlas:

| Stream | Deliverable biogenic CO₂ |
|---|---|
| Crop residues, biosolids | Mt odt × 1.47 tCO₂/odt |
| Forestry residues | Mt odt × 1.833 tCO₂/odt (wood ~50% C; was 1.47) |
| Manure | Mt odt × managed share × 1.47. Whole-herd records are scaled to the FAOSTAT managed share (treated N / excreted N, 2021-23 mean; e.g. USA 0.46, CHN 0.46, IND 0.21, BRA 0.15, DEU 0.79). Confined-only records (USA and MEX country records) keep 1 |
| MSW | total × (1 − recycled/composted) × biogenic fraction × 0.96 tCO₂/t (high-income) or 0.75 (other). Sub-national records take their country's recycling share. US state and county MSW is rescaled ×0.662 to the EPA 265 Mt national total |

WtE + CCS is credited at 0.85 of that biogenic carbon. The 0.55 shown as its CDR efficiency is the
biogenic share of captured flue CO₂; applying it to an already-biogenic stream counted that share
twice (about 35% low) and is no longer done. The country factors live in
`data/processed/potential_factors.json` (`scripts/build_potential_factors.py`).

These factors apply to the potential math only. The dominant feedstock, the decision tree and the
secondary-feedstock thresholds still use the raw records, so no recommendation or runner-up changed
in any scope (checked record by record against the previous build).

Totals, Mt CO₂/yr (recommended pathway only → all feedstocks): global **3,093 → 4,329**
(crop residues 2,129, forestry 1,013, manure 587, MSW 563, biosolids 36);
US counties 350 → 509; EU NUTS-2 256 → 377; Canadian census divisions 48 → 66. Before this
change the global headline was 2,943. The global figure uses state/province records in place of the
US, Canada, India and China country rollups. Scopes do not reconcile exactly: the US sums to 578 from
state records and 509 from counties, because storage access and pathway choice differ by resolution.

What is still different from the CDR potential atlas (5,114 Mt before its 5% supply-chain loss): the
atlas adds capture at existing facilities (kraft pulp liquor, sugar mills, ethanol fermentation,
existing bioenergy plants; 778 Mt) and nets the feedstock those facilities already use out of the
residue streams (302 Mt); it uses a flat 0.80 for the feedstock total; and it reads US counties and
EU NUTS-2 records where this scope uses states and countries. Its WtE line (563 Mt) matches the MSW
total here.

### Per-region ranked options
Each region also carries a full **best-to-worst ranking** of the pathways applicable to its
dominant feedstock (wet feedstocks exclude combustion, etc.), with region-specific advantages
and disadvantages generated from storage access, feedstock density, nutrient status, and
retrofit availability. The recommended and runner-up pathways are pinned at the top; the rest
are ordered by a fit score (intrinsic KPI score plus local modifiers). This drives the ranked
list shown in the "Best use" layer's detail panel.

**Other feedstocks (2026-10-19).** The list is not limited to the dominant feedstock: every other
feedstock group (dry crop + forestry residues; wet manure + biosolids; biogenic MSW) with a
**meaningful potential** — at least 25% of the largest stream's embodied CO₂ *or* at least 0.05 Mt
CO₂/yr (`SECONDARY_FRAC` / `SECONDARY_ABS_MTPA`, the same rule as the MSW no-WtE fallback) — adds
its applicable pathways, merged with the dominant feedstock's by fit score. Each card is tagged with
its feedstock and shows its own CDR potential (Mt CO₂/yr, on that feedstock's carbon), net
efficiency (with soil-carbon / fertilizer debits where they apply) and delivered cost (slurry
transport rescaled to that feedstock's carbon density). Secondary MSW lists only capture pathways
(WtE+CCS, landfill gas) where an anchor is in reach — landfilled MSW without one is not a removal
feedstock. The headline recommendation, runner-up, map colour and region CDR totals stay on the
dominant feedstock (no headline changed in any scope). Effect: secondary options in 208/214 global
regions, 1,632/3,144 US counties, 264/290 European and 149/293 Canadian regions.

### Retrofit-only pathway gating
**BECCS pulp & paper, WtE+CCS, and AD+CCS only make sense as retrofits of existing facilities
today**, so each is recommendable — and only appears in a region's ranked options — where the region
is within the typical **feedstock-procurement radius** of an existing facility of that type:
- **pulp & paper → `beccs_pp`**: a pulp & paper mill within **~150 km** (pulpwood haul averages
  ~80–93 mi). Bioenergy plants anchor plain BECCS (ungated), not `beccs_pp`.
- **waste-to-energy → `wte_ccs`**: a WtE plant within **~50 km** (local/regional MSW catchment).
- **anaerobic digestion → `ad_ccs` / `ad_rng_ccs`**: cumulative AD capacity within reach (**~15 km**
  for discrete digesters; regional clusters carry their own coverage radius) above a small threshold —
  ADs are individually small, so *cumulative regional capacity* is what matters for a retrofit.
  `ad_ccs` counts all digesters (all-biogas-carbon basis); `ad_rng_ccs` counts only upgrading
  digesters' vent CO₂ (US), else falls back to the all-digester gate (interim, EU/CA/global).

Outside the radius the engine falls back to a non-retrofit pathway (no mill → plain BECCS/injection;
no AD → injection or biochar). For **MSW with no WtE plant in range**, municipal waste is landfilled
rather than a removal feedstock, so the region is re-evaluated on its next-significant biomass —
agricultural / forestry residues or **wet manure + human biosolids** — counted significant if it is
≥ 25% of the MSW potential **or** clears an absolute floor (~0.05 Mt CO₂/yr). The absolute floor
matters for big cities: e.g. Los Angeles' MSW dwarfs its biosolids relatively (~5%), but ~0.3 Mt
CO₂/yr of biosolids is an ample injection feedstock (what Vaulted Deep injects in LA) → injection.
Only if there is no other significant feedstock is the result **"no viable BiCRS pathway"** rather
than a forced burial. The CDR potential, rationale, and ranked options then reflect that effective
feedstock (e.g. biosolids), not the dominant MSW.
Plain BECCS (heat/electricity) is **not**
gated. At country scope (global view) "within radius" reduces to "a facility of that type exists in
the country". **Facility coverage for the gate:** pulp & paper and WtE from the global + EPA
GHGRP / E-PRTR datasets; AD from **EPA AgSTAR** (US livestock digester database, mapped to counties
and aggregated) and **EBA-based regional cumulative clusters** (EU & global biogas regions — German
states, Po Valley, Denmark, France, etc.). Radii are tunable constants (`PROC_RADIUS_KM`) in
`scripts/engine_core.py`.

### Frontier exclusions (flagged, never recommended)
- **Purpose-grown energy crops** — land-use competition; thesis sourcing principles.
- **RNG + CCS / AD + CCS** — *not excluded in this tool* (kept recommendable per user decision,
  2026-09-25). It is preferred over injection for manure in regions of high measured AD maturity (§5),
  and its partial CDR (the RNG carbon is avoidance, not removal) is surfaced in the ranked-options cons.
  Note the Frontier POV §3.4 (late 2024) states Frontier is *"not pursuing biogas/RNG projects at this
  time"*; revisit if that position is updated.
- **Corn-ethanol + CCS** — food/land competition, marginal additionality; flagged where local
  ethanol capacity exists (US corn belt). (Brazilian sugarcane ethanol is *not* excluded.)
- **Burial** carries a mandatory durability caveat (Isometric 2024 protocol projects 1,000-yr;
  Frontier pursuing via prepurchase, not offtake).

---

## 6. Key uncertainties, assumptions & limitations

Everything here is a screening model, not a measured inventory. The items below are ordered by how
much they could change a recommendation if revisited — the top ones are the most worth re-addressing.

### Highest-leverage uncertainties (could flip a recommendation)
1. **Storage proximity is great-circle, not routed, and basin capacities are theoretical.** We screen
   on straight-line distance to the nearest project or assessed basin/formation *boundary* (and an
   in-country/in-basin override). Real CO₂ transport follows pipelines/rail and real injectability
   needs site appraisal — a region we call "good" could be infeasible, and vice-versa. This is the
   single biggest driver of the geologic-vs-storage-independent split (BECCS/injection vs. bio-oil/
   burial/biochar), so it deserves the most scrutiny.
2. **Retrofit-gate radii (`PROC_RADIUS_KM`: pulp&paper 150 km, WtE 50 km, AD 15 km) and the AD
   capacity floor (`AD_MIN_CAP_MTPA = 0.01`) are tunable single-point assumptions.** They decide
   whether `beccs_pp`, `wte_ccs`, and `ad_ccs` are even *offered*. Procurement radii vary widely by
   facility and region; the chosen values are literature midpoints. Widening/narrowing them shifts how
   many regions get a retrofit pathway vs. fall back to greenfield injection/burial.
3. **Centroid artifacts in large/irregular regions.** Distance and facility-presence tests use the
   region centroid. For big or oddly-shaped polygons this misfires — e.g. **Los Angeles County's
   centroid sits in the San Gabriel mountains**, far from its coastal population and the SERRF WtE
   plant, so LA registers *no* WtE in range and re-routes to biosolids injection. The outcome is
   defensible but the mechanism is a geometry artifact; population-weighted centroids would be a fix.
4. **The MSW-fallback significance thresholds** (`SECONDARY_FRAC = 0.25` relative **or**
   `SECONDARY_ABS_MTPA = 0.05` absolute Mt CO₂/yr) decide when a no-WtE city re-routes to its
   secondary feedstock vs. reads "no viable BiCRS pathway." The absolute floor is what lets big-city
   biosolids count (LA case); both constants are judgment calls, not derived.

### Feedstock-supply assumptions (affect magnitudes more than pathway choice)
5. **~30% sustainable-removal cap on agricultural residues** and crop-specific residue-to-product
   ratios. The cap is a single conservative global default standing in for soil-carbon/erosion limits
   that truly vary by soil, climate, and tillage. Drives all dry-residue tonnages. (Applied where we
   compute recoverable from gross; regions taken directly from a published net/technical potential
   keep that source's own removal assumption, so the effective cap is not perfectly uniform.)
6. **MSW biogenic fractions** (US ≈ 0.61, EU ≈ 0.50, ~0.55–0.70 LMIC) applied uniformly within a
   region. Real biogenic share varies by waste stream and season.
7. **CO₂ yield factor ~1.47 tCO₂/odt** applied to crop residues, manure and biosolids (1.833 for wood; MSW 0.96 / 0.75 tCO₂ per t biogenic, see CDR potential). A
   carbon-content midpoint; herbaceous vs. woody and ash content shift it.
8. **Forestry county/region placement.** US within-state forestry is now allocated by **USFS FIA**
   county data (0.7 harvest-removals + 0.3 standing-biomass share — item 2, phase 1), replacing the
   former farm-woodland-acreage proxy that under-represented national forests / industrial timberland.
   **Canada CDs and the EU still use coarser proxies** (CD land area; ENSPRESO at NUTS-2), so they
   remain the weaker spatial layers. State/country totals are always preserved. The US forestry stream
   now also adds a **wildfire-fuels-treatment residue** sub-stream (USFS FACTS — thinning/pile/chipping
   biomass, ~10 Mt odt/yr, concentrated in the fire-prone West); its per-acre yield is a screening
   assumption and its additionality, while high, may partly overlap BT23's "other forest residue".
   *Not yet netted* for the US: residues already consumed by pellet/pulp/bioenergy plants, and
   mill-residue point sources (item 2, later phases) — so the commercial US forestry figure is still a
   gross recoverable estimate, not net-of-utilization.
9. **Manure & WWTP biosolids** rest on livestock-head excretion factors and population × treatment-
   coverage × solids factors — order-of-magnitude reasonable, not facility-metered (except where US
   AgSTAR digester capacity is used for the AD gate).

### Coverage & resolution limits
10. **Country-level scope cannot capture sub-national feedstock/storage mismatch** (interior vs.
    coastal China; corn belt vs. the rest of the US). Large heterogeneous countries (US, China, India,
    Russia, Brazil, Canada, Australia) are rollups carrying a caveat; US/EU detail scopes mitigate this
    for two of them, and China/India/Canada have province/state feedstocks but not the full county-level
    storage/facility overlays.
11. **The long tail of small economies is unpopulated** (renders grey). Coverage follows data
    availability and the thesis focus (US, Europe, China, SE Asia).
12. **EU facility biogenic-CO₂ is estimated from capacity**, since EU ETS zero-rates sustainable
    biomass and there is no clean reported biogenic column — the weakest EU layer, expandable via
    E-PRTR. The US has reported biogenic CO₂ (GHGRP Subpart) and is more reliable.
13. **ENSPRESO is NUTS v2013**; ~33 regions recoded since (mainly France's 2016 reform) fall back to
    population allocation of their country total (flagged per-record).

### Scope of the tool
- Ranges shown in detail panels reflect **cross-source spread, not formal confidence intervals**.
- The tool informs *strategy*; it does not substitute for project-level diligence (biomass sourcing
  verification, LCA boundaries, additionality, durability, execution risk). Burial in particular
  carries a mandatory durability caveat.

---

## 7. Reproducing the data pipeline

```
scripts/engine_core.py           # SHARED decision logic (pathways, decide(), kpi_score,
                                 # ranking, rationale) — imported by both engines below
scripts/build_geo.py             # slim Natural Earth geometry -> data/geo/geometry.js
                                 # (regional feedstock + storage + facilities JSON compiled by subagents)
scripts/merge_validate.py        # merge regional feedstock files -> feedstocks.json; sanity checks
scripts/build_recommendations.py # run the recommendation engine -> recommendations.json
scripts/bundle_data.py           # bundle processed JSON -> src/data_bundle.js (file:// safe)
```

Then open `src/index.html` directly in any browser.
Data schema: `data/SCHEMA.md`. Engine spec: `data/ENGINE_SPEC.md`.

---

## 8. US county-level data

The US county data resolves the United States to ~3,140 counties. It shares the decision framework
via `scripts/engine_core.py`; only the *inputs* are recomputed at county granularity. In the app it
is surfaced together with the Canadian census-division data (§10) as the single **North America**
scope (`src/index.html` → Region scope: **North America**) — the two datasets are built by separate
pipelines but merged into one view, so the US and Canada are seen and compared together. (Originally
a standalone `us.html`; now lazy-loaded within the single app.)

**Pipeline** (`scripts/us/`): `download_raw.sh` stages the public sources, then `build_all.sh` runs
`build_county_geo.py` → `build_basin_geo.py` → `build_county_feedstocks.py` →
`build_us_infrastructure.py` → `build_us_recommendations.py` → `bundle_us.py`. View via the US scope
in `src/index.html`.

**County feedstocks** — "Billion-Ton state totals, spatially disaggregated to counties." Each
feedstock's within-state distribution comes from authoritative county data, then is scaled so a
state's counties sum to that state's existing global-tool total (anchored to the DOE 2023
Billion-Ton Report + USDA NASS):
- *Ag residues*: USDA Census of Agriculture 2022 county crop production (corn, wheat, soy, sorghum,
  barley, oats, rice, cotton, sugarcane) × residue-to-product ratios × ~30% recoverable fraction.
- *Manure*: USDA Census of Ag 2022 county livestock inventory × relative manure (volatile-solids) weights.
- *MSW & WWTP biosolids*: Census Vintage-2023 county population × per-capita allocation of state totals.
- *Forestry*: state forestry-residue total allocated to counties by **USFS FIA forest data**
  (item 2, phase 1 — `build_fia_forestry.py`). The county weight is a within-state blend of
  **0.7 × harvest removals** (avg annual removals of aboveground biomass, dry short tons/yr, forest
  land — the residue-generation proxy: logging residues track what is harvested) **+ 0.3 × standing
  aboveground biomass** (forest presence, which smooths the noisy single-plot removals signal). This
  replaces the former woodland-acreage proxy (Census-of-Ag farm woodland, which under-represented
  non-farm timberland — national forests, industrial timberland — and over-weighted high-acreage,
  low-harvest counties): the top forestry counties shifted from woodland-area outliers (Okanogan WA,
  Fairbanks AK) to the real timber heartland (Lane/Douglas OR, Humboldt CA, Aroostook ME, Grays
  Harbor WA). FIA covers all 50 states (the latest evaluation per state); any state without coverage
  falls back to woodland acreage. State totals are always preserved (anchored to DOE BT23).
  Ag and manure remain the high-confidence county layers.
- *Forestry — wildfire-fuels-treatment residue (added on top).* A separate, largely-**additional**
  forestry sub-stream from **USFS FACTS** Hazardous Fuel Treatments (`build_fuels_residues.py`):
  treatments completed FY2018–2024 of the biomass-*removing* types (Thinning, Biomass Removal,
  Machine Pile (+Burn), Chipping) × a conservative per-type removable oven-dry yield
  (~6–12 odt/acre, mid-range of the western fuels-treatment bioenergy literature), annualized over
  the window and assigned to the county each treatment falls in. Successive activities on the same
  treated unit (thin → machine pile → pile burn) are the same slash, so each unit (identical polygon)
  is counted **once** at its highest-yield activity: 135,536 activity records → 79,931 units,
  **5.87 Mt odt/yr across 606 counties** (an earlier build summed every activity, 10.46 Mt; fixed
  2026-10-19; overlapping-but-not-identical polygons are still not collapsed, so an upper bound).
  **Extended 2026-10-19** (`docs/wildfire_research/scoping_us.md`):
  - *Coverage:* adds DOI (BLM/NPS/FWS/BIA via NFPORS and its successor IFPRS) and state-agency (NASF)
    completed removal-type treatments from **TWIG** (Treatment and Wildfire Interagency Geodatabase,
    CC BY 4.0; 9,290 records), excluding the CAL FIRE/CARB Interagency Treatment Tracker (all dated
    2021–22, multi-agency duplicates, dominated by chipping/mowing/herbicide acres). TWIG and FACTS
    polygons share one dedup key space. Private and tribal treatments are absent from open data.
  - *Yields (recalibrated):* units actually piled or with biomass removed ~13 odt/ac (Barker et al.
    2025: 13.5 ± 2.0 BDT/ac cut, piled and burned across 11 western NFs; CA PFIRS burn permits
    12.9 t/ac; Getting to Neutral 15 BDT/ac); thinning-only, chipping and hand-pile units ~6. A unit
    takes its highest-yield activity. Same-type repeats on one polygon are collapsed (some may be
    genuine re-entries years apart, undercounted; documented assumption).
  - *Result:* **6.91 Mt odt/yr across 817 counties** (USFS 5.48, DOI+state 1.43; ~0.72 M treated
    ac/yr). Low case (flat 5.2 odt/ac, BT23's high-end fire-reduction-thinning mean): 3.74.
    This is gross treated residue, not BT23-style economically available roadside supply (BT23
    extrapolates 1.8–2.9 Mdt/yr for fire-reduction thinnings across its priority landscapes).
  - *Needed-treatment potential (separate layer, not in the forestry total or recommendations):*
    **Roads to Removal** county forestry data (LLNL-led, Pett-Ridge et al. 2023; shared by the R2R
    team, `docs/wildfire_research/roads_to_removal.md`, `scripts/us/build_fuels_r2r.py`): 70 M
    priority acres (40 M USFS + 30 M other) thinned once over 10 yr, trees < 12 in + tops to 80%
    stocking → **110.1 Mt dry/yr** in 174 western counties (workbook: 202 Mt CO₂e/yr), with a
    BDT-weighted acquisition cost of $97.56/short BDT ($77.80–120.57 by road distance and slope;
    Pan et al. 2007, Petitmermet et al. 2019). The per-class totals reproduce the workbook exactly.
    It replaced (2026-10-22) a Wildfire Crisis Strategy scale-up of today's pattern (×1.90 →
    13.1 Mt odt/yr; "up to 20 million additional acres of NFS … up to 30 million additional acres",
    USFS Chief Moore, 16 May 2023), kept here as a low bound. In the 176 counties both cover, R2R is
    109.5 Mt vs 4.2 Mt from completed treatments (county correlation r = 0.34): whole small trees
    (17.3 BDT/ac) vs slash on treated units, and full mechanical thinning vs today's mostly-burn mix.
    **Scenario toggle (2026-10-22):** the North America scope has a *Supply scenario* control —
    "Today" (default) or "R2R thinning (≤$100/BDT)", which sets each county's wildfire-fuels component
    to max(completed-treatment stream, R2R potential in the four accessibility classes ≤ $100/short BDT)
    and reruns transport + recommendations: +72.5 Mt dry/yr in 169 counties, 26 recommendation changes,
    US CDR 349.7 → 432.0 Mt CO₂/yr (`scripts/us/build_r2r_scenario.py`; overlay
    `src/data_bundle_us_r2r.js`). Canada has no R2R data and is unchanged.
  - *Canada:* no open, quantified fuel-treatment or burned-slash dataset outside BC; BC census
    divisions carry a caveat that much harvest slash is pile-burned (already inside the forestry
    residue; one secondary estimate ~3.9 Mt CO₂ in 2019, unverified). BC CRI treatment polygons are
    "Access Only" licensed and tiny (~6,000 ha completed), so not ingested.
  - *Europe (2026-10-19, `docs/wildfire_research/scoping_europe.md`):* no pan-European treatment records
    exist (EFFIS has burned area and fuel maps only). **Portugal** gets a MODELLED stream
    (`scripts/eu/build_fuels_pt.py`): AGIF/SGIFR reported mainland fuel management, 2019–2024 mean
    77,155 ha/yr (65,693–88,058), × 0.92 (drops grazing 5% and controlled fire 3% of the 2024 mix) ×
    2.3 t DM/ha collected (harvester-baler on Cistus shrubland, Bados et al. 2020; high 6.7 t/ha =
    standing shrub load 5 yr after fire, Enes et al. 2020; low 0.6×) → **0.163 Mt DM/yr** (0.098–0.476),
    allocated to the five mainland NUTS-2 by woodland + shrubland area (Eurostat LUCAS lan_lcv_ovw; a
    neutral proxy that likely over-weights Alentejo). AGIF's reported area excludes most private and
    municipal work (undercount). Folded into forestry like the US stream; no recommendation changed.
    Not added to the global-scope PRT total (as with the US stream). ENSPRESO forestry has no
    fire-prevention category, so no double count. Spain, Greece, Italy, Croatia, Cyprus and the
    southern French regions carry a caveat, not a number. Post-fire salvage deferred (no volumes).
  - *Rest of world (`scoping_row.md`):* no global treated-area or biomass dataset exists. Caveats only
    (`engine_core.WILDFIRE_CAVEAT`): Australia (mostly hazard-reduction burning; ~10% mechanical in
    NSW 2023-24, secondary), Chile, Turkey, Israel (firebreak km only), South Korea (2025 salvage
    unreported), India + Uttarakhand/Himachal (pine-needle collection; potential not realised), and
    South Africa: invasive alien plant clearing (Working for Water), e.g. "551 550 tonnes of readily
    accessible woody IAPs scattered across 8900 ha within a 50-km radius of the Coega IDZ" (Mugido et
    al. 2014, S. Afr. J. Sci.), but no national initial-clearing area, so not quantified. Many
    rest-of-world figures are from secondary sources; the primary NSW RFS / FFMVic / FAO pages
    returned 403. This captures the woody material
  from hazardous-fuel thinning and pile burns — today largely **pile-burned or left on site**,
  especially on fire-prone federal land in the interior West (the Sierra Nevada etc.) where there is
  little commercial logging, so the harvest-based commercial layer misses it. It is **folded into the
  county forestry total** (so it drives `dominant_feedstock` + CDR) but kept tagged
  (`forestry_residues_fuels_odt_mt`) and shown separately in the detail panel. Burns that consume
  biomass on site (Broadcast/Fire-Use/Jackpot) and material left dispersed (Lop-and-Scatter,
  Mastication) are excluded. *Caveats:* per-acre yield is a screening assumption; additionality is
  high (pile-burn counterfactual) but there may be partial overlap with BT23's "other forest residue"
  category; supply is policy-driven and seasonal, often favouring distributed pathways (bio-oil /
  biochar / burial) over a central plant.
- *Forestry — current-utilization flag (qualitative, no tonnage change).* The forestry figure is
  **gross recoverable** residue, **not net of competing use**. We deliberately do **not** subtract
  existing demand, because (a) the DOE Billion-Ton basis is itself partly availability-conditioned, so
  re-netting would double-count, and (b) the dominant in-forest-residue sink — **wood-pellet plants** —
  has no public plant-level location data (Forisk is proprietary; only EIA regional aggregates are
  public). Instead, a forestry-dominant county is **flagged** where existing demand already draws on its
  residue/chip stream: **wood-bioenergy** capacity (cumulative biomass-power biogenic CO₂ ≥ 0.1 Mt/yr
  within the pulpwood-haul radius, from the GHGRP bioenergy plants) and/or the **Southeast wood-pellet /
  export belt** (the EIA-63C "South" densified-biomass region — Enviva/Drax supply — which dominates US
  pellet capacity). The flag adds a detail-panel caveat ("the spare stream available to new BiCRS is
  below the gross figure shown") naming the driver(s); it changes no tonnage or recommendation. It is
  **suppressed for a pulp & paper retrofit** (`beccs_pp`) — that reuses the existing mill's feedstock
  logistics, so its *new* residue demand is small and the "already utilized" caveat would mislead.
  ~374 of 856 forestry-dominant counties (850 after the 2026-10-19 fuels fix; flag count not re-tallied) are flagged (greenfield pathways), concentrated in the SE. *(A full quantitative net-of-
  utilization layer and mill-residue point sources remain a later item-2 phase, blocked on the
  proprietary pellet data and on double-count risk with the BECCS-pulp&paper retrofit anchor.)*

**Storage basins (actual polygons)** — NETL NATCARB Atlas assessed saline storage formations
(`NATCARB_Saline_Poly_v1502`, 349 assessed/non-duplicate formations), reprojected from Lambert
Azimuthal Equal-Area to WGS84, simplified, and rounded. A county whose centroid falls inside a
formation has storage on-site.

**Wells** — operational geologic sequestration (EPA GHGRP 2023 Subpart RR reporters), Class VI
permits (issued / draft / pending, curated from the EPA Class VI Data Repository, current to 2026),
and curated Class V biomass-injection / bio-oil projects (Vaulted Deep, Charm Industrial).

**Biogenic point sources & WWTPs** — facility-level biogenic CO₂ from EPA GHGRP 2023 (pulp & paper,
bioenergy, waste-to-energy, ethanol), kept where biogenic CO₂ ≥ 25 kt/yr or biomass dominates; large
WWTPs are NPDES "major" POTWs (≥ 1 MGD) from EPA FRS. **Landfills** come from the **EPA LMOP**
Landfill & Project Database (richer than GHGRP for this: per-landfill location, waste-in-place, LFG
collected, gas-collection Y/N, %CH₄, and project type). We keep gas-collecting landfills whose
collected-gas biogenic CO₂ (full-combustion basis, from LFG-collected mmscfd × %CH₄) ≥ 0.05 Mt/yr —
**231 landfills (102 with a gas-to-RNG project)** — as LFG+CCS / LFG-RNG+CCS retrofit anchors (gate
radius ~40 km).

**County engine upgrades** (`build_us_recommendations.py`) over the global inputs:
- *Transport distance*: inside-a-basin = storage on-site (good); else great-circle to the nearest
  basin boundary AND nearest Class VI / operational well; graded good < 100 km, moderate < 300 km
  (tighter than the global 500/1000 km). These are great-circle screening distances, not routed.
  **Cross-border:** storage proximity ignores the border — US counties are also scored against
  Canadian basins/CCS projects (the WCSB / Quest / ACTL across from the northern-tier states), just
  as Canadian CDs are scored against US wells/basins.
- *Feedstock density*: real residue density (tCO₂/km²) **and** an 80 km haul-radius supply sum decide
  whether biomass is concentrated enough (density ≥ 120 tCO₂/km² and ≥ 0.75 Mt CO₂/yr within reach)
  to anchor a central BECCS/pulp plant; otherwise diffuse → favours injection/bio-oil.
- *Low-supply guard*: counties below ~0.02 Mt CO₂/yr total recoverable supply are flagged (rendered
  muted, recommendation indicative only) rather than forced into a pathway.

**Sanity**: county ag + forestry + manure totals reconcile to the global tool's US state sums
(ag ≈ 257 Mt, forestry ≈ 99 Mt, manure ≈ 143 Mt odt/yr). Raw source files live under
`data/geo/us_raw/` (gitignored; re-fetch with `download_raw.sh`).

---

## 9. EU subnational (NUTS-2) scope

The **Europe scope** of the integrated Atlas (`src/index.html` → Region scope: **Europe**) resolves
to ~290 NUTS-2 regions (EU-27 + UK + Norway). It shares the decision framework via
`scripts/engine_core.py` (imported unchanged); only the inputs are computed at NUTS-2 granularity.
(Originally a standalone `eu.html`; now a lazy-loaded scope within the single app.)

**Pipeline** (`scripts/eu/`): `download_raw.sh` stages the public sources, then `build_all.sh` runs
`build_nuts_geo.py` → `build_storage_geo.py` → `build_nuts_feedstocks.py` → `build_eu_infrastructure.py`
→ `build_eu_recommendations.py` → `bundle_eu.py`. View via the Europe scope in `src/index.html`.

**NUTS-2 feedstocks** — "ENSPRESO NUTS-2 distribution, scaled to country totals." Each feedstock's
within-country distribution comes from the JRC **ENSPRESO** NUTS-2 biomass database (ag residues =
`MINBIOAGRW`; forestry = forest-residue `MINBIOFRSR` + secondary-wood `MINBIOWOOW`; manure = biogas
feedstock `MINBIOGAS`); MSW & biosolids are allocated by NUTS-2 population (Eurostat
`demo_r_pjanaggr3`, 2023 with 2019 fallback for the UK). Each region is then scaled so a country's
NUTS-2 regions sum **exactly** to that country's total already in the global tool (all 29 countries
present). Purpose-grown energy/biofuel crops (`MINBIOCRP*`, `MINBIOLIQ*`, `MINBIORPS*`) are excluded
(Frontier exclusions). ENSPRESO is NUTS v2013; regions recoded since (mainly France's 2016 reform) are
remapped via ENSPRESO's own "NUTS2 conversion" sheet; ~33 still-unmatched regions fall back to
population allocation of their country total (documented per-record in the `source` field).

**CO₂ storage (actual polygons)** — the EU **CO2StoP** database (JRC/SETIS) open-format KML
`StorageUnits_March13.kml`: 325 assessed saline-aquifer / hydrocarbon-field storage units, parsed to
WGS84 polygons. A region whose centroid falls inside a unit has storage on-site.

**Storage projects / hubs** (the "wells" equivalent — Europe has no Class V/VI) — the operational and
planned named projects already in the global tool (Northern Lights, Porthos, Aramis, Greensand, Acorn,
Ravenna, Endurance, HyNet, Sleipner, Snøhvit, …) plus a few curated additions, each with status.

**Biogenic point sources & WWTPs** — the curated European biogenic-CO₂ facilities already in the global
tool (126: pulp & paper, WtE, bioenergy, biogas/AD), with biogenic-CO₂ estimated from capacity (EU ETS
zero-rates sustainable biomass, so there is no clean reported biogenic column — the weakest layer,
expandable via E-PRTR). Large WWTPs are ≥150,000-PE plants from the EEA/EMODnet **UWWTD** (Waterbase).

**NUTS-2 engine upgrades** (`build_eu_recommendations.py`): storage access — inside-a-formation =
on-site, else great-circle to the nearest CO2StoP formation boundary AND nearest storage project,
graded **good < 150 km, moderate < 400 km** (wider than the US, for NUTS-2 scale + offshore-dominant
storage); feedstock density from residue tCO₂/km² (≥ 90 → concentrated; no haul-radius sum, as NUTS-2
regions are large). The manure → AD+CCS preference fires via the data-driven `ad_maturity` index
(§5): most European countries score above the 0.15 threshold (Germany 0.85, Denmark 0.70, …) so their
manure regions lead with AD+CCS where storage is near, while Spain/Poland/Ireland — low realized AD —
lead with injection. NUTS-2 scores are refined within each country by AD-facility density.

**Sanity**: all 29 countries × 4 streams reconcile exactly to the global tool's totals; pathway mix is
geographically coherent (Scandinavia/forestry → BECCS; Po Valley/NL manure → AD+CCS; urban → WtE+CCS;
remote N. Sweden far from storage → bio-oil). Much EU storage is offshore, so inland regions read
`poor` legitimately. Raw sources live under `data/geo/eu_raw/` (gitignored; re-fetch with
`download_raw.sh`).

---

## 10. Canada census-division (CD) data

The Canada data resolves the country to its **293 census divisions** (CDs, the Canadian
county-equivalent). It shares the decision framework via `scripts/engine_core.py` (imported
unchanged); only the inputs are computed at CD granularity, exactly mirroring the US county pipeline.
In the app it is surfaced together with the US county data (§8) as the single **North America** scope
(`src/index.html` → Region scope: **North America**) — one merged view spanning ~3,440 US counties +
Canadian census divisions, summing to ~533 Mt CO₂/yr of CDR potential.

**Pipeline** (`scripts/ca/`): `download_raw.sh` stages the public sources, then `build_all.sh` runs
`build_cd_geo.py` → `build_basin_geo.py` → `build_cd_feedstocks.py` → `build_ca_infrastructure.py` →
`build_ca_recommendations.py` → `bundle_ca.py`. View via the Canada scope in `src/index.html`.

**CD feedstocks** — "province totals, spatially disaggregated to census divisions." Each feedstock's
within-province distribution comes from authoritative CD-level StatCan data, then is scaled so a
province's CDs sum **exactly** to that province's total already in the global tool (the 13 `CA-<Province>`
records in `feedstocks_can_sub.json`, anchored to StatCan / NRCan / IEA):
- *Ag residues*: StatCan **Census of Agriculture 2021** CD field-crop area (table 32-10-0309, hectares of
  residue-producing cereals/oilseeds/pulses; hay, forage and silage excluded) × per-hectare residue
  weights.
- *Manure*: StatCan Census of Ag 2021 CD inventories — cattle (table 32-10-0370, dairy-weighted),
  pigs (32-10-0372) and poultry (32-10-0374) × relative manure volatile-solids weights.
- *MSW & biosolids*: StatCan **2021 Census** CD population (table 98-10-0002) × per-capita allocation
  of province totals.
- *Forestry*: province forestry-residue total allocated to CDs by **land area** (the weakest layer —
  Canada has no clean CD-level timberland inventory; province totals are always preserved).

**Storage basins (curated polygons)** — Canada has no NATCARB/CO2StoP-style open polygon atlas, so the
basins are **curated** simplified extents of the fairways that actually host or are appraised for CO₂
storage: chiefly the **Western Canada Sedimentary Basin** (Alberta, much of Saskatchewan, NE British
Columbia, SW Manitoba — a world-class resource already hosting Quest, ACTL, Aquistore and the Weyburn
complex) and the **Williston Basin** (SE Saskatchewan / SW Manitoba). A CD whose centroid falls inside a
basin has storage on-site. These are first-order, province-scale extents for screening, not site
appraisal.

**CCS projects (the "wells" equivalent)** — Canada has no US-style Class V/VI well system, so the wells
layer is a curated set of Canadian CCS projects and storage hubs with status: operational (Quest, ACTL,
Aquistore, Boundary Dam, Weyburn-Midale, Entropy Glacier), under construction (Polaris/Atlas), and
proposed/appraisal (Pathways Alliance, Enbridge Wabamun, Bison, Meadowbrook, Genesee).

**Biogenic point sources & WWTPs** — curated Canadian biogenic-CO₂ facilities (53: pulp & paper, WtE,
fuel-ethanol, biomass energy, biogas/AD), seeded from the records already in the global tool — ECCC's
GHGRP does not publish a clean biogenic-CO₂ column and is served behind signed/SPA endpoints, so (as for
the EU) biogenic CO₂ is capacity-estimated (the weakest layer, expandable via ECCC GHGRP). Large WWTPs
are curated major urban water-resource-recovery plants. Each facility is reverse-geocoded to its province
via point-in-CD.

**CD engine** (`build_ca_recommendations.py`): storage access — inside-a-basin = on-site, else
great-circle to the nearest basin boundary AND nearest operational/under-construction CCS project, graded
**good < 100 km, moderate < 300 km** (same as the US); feedstock density from residue tCO₂/km² + an 80 km
haul-radius supply sum; CDs below a minimum recoverable supply flagged "low supply". **Cross-border:**
a Canadian CD is also scored against US storage — the North Dakota Class VI wells just across from
southern Saskatchewan, and the US side of the Williston Basin — since CO₂ storage doesn't stop at the
border. (This is what pulls much of the southern prairies and southern Ontario into good/moderate
access.)

**Sanity**: all 13 provinces × 5 streams reconcile exactly to the global tool's province totals; the
pathway mix is geographically coherent and strategically telling — Canada's appraised storage is
concentrated in the prairie WCSB, so the **prairies (AB/SK/MB) enable injection / BECCS / AD+CCS** while
biomass-rich but storage-distant **BC, Ontario, Québec and the Atlantic legitimately read `poor` →
bio-oil / biochar / burial**. (A consequence worth noting: southern-Ontario depleted-reservoir storage is
*not* in the curated basin set, so urban Ontario/Québec read poor and several dense urban CDs fall to "no
viable pathway".) Raw sources live under `data/geo/ca_raw/` (gitignored; re-fetch with `download_raw.sh`).

---

## 11. Multimodal transport cost & route (US + Canada + EU; drives storage access)

For each subnational unit the Atlas estimates the **least-cost combination of truck + rail + ship +
barge** to move material from the region centroid to the nearest viable geologic-storage destination,
the **carbon-density-weighted delivered cost** ($/tCO₂), and a drawable route. Live for the **US,
Canada (cross-border) and EU** scopes (toggle *CO₂ transport route* in Map layers; cost in the detail
panel).

**An engine input in all three detail scopes.** The delivered cost **replaces great-circle distance as
the storage-access signal**: `storage_access` is derived from the CO₂ delivered cost (good ≤ $66/tCO₂,
moderate ≤ $100, poor > $100), and each storage-dependent pathway is **disqualified above $100/tCO₂ for
its own payload** (carbon-density-correct — wet slurry hits the cap far sooner than densified bio-oil),
falling back to bio-oil or a storage-independent pathway (burial/biochar). A soft KPI penalty scales with
the cost band below the cap. Because storage destinations are real wells/projects (not theoretical basin
polygons), this is a much stricter — and economically grounded — signal: mid-distance regions shift
toward **bio-oil** (densify-to-haul) rather than moving CO₂ or wet slurry.

- **North America routes cross-border in BOTH directions** (the US and Canada builds each combine the
  US + Canada transfer nodes *and* wells, so storage doesn't stop at the 49th parallel). A Canadian CD
  goes to whichever store — Canadian (Quest/ACTL/Aquistore/…) or US (e.g. ADM Decatur via the Great
  Lakes, North Dakota Class VI) — is cheapest (~⅔ of CDs route to a US well). Symmetrically, a US county
  can route to a Canadian well: ~30 capture-pathway counties send CO₂ north (e.g. the **Idaho panhandle
  → Quest CCS, Alberta**, closer than any US Class VI well), and ~170 counties reach a Canadian well for
  some payload. (Earlier the US build omitted the Canadian wells, so US→Canada routing never happened —
  fixed so the two scopes are symmetric.)
- **EU** storage is the offshore CCS **projects** (Northern Lights, Porthos, Greensand, Ravenna, …),
  flagged *marine* and reached from coastal ports by **ship** (searoute); inland regions truck/rail/barge
  (Rhine, Danube, Rhône, …) to a port first. Status-tiered like the US (operational vs planned/
  construction).

**Payload-class-aware destinations (well eligibility).** A well's class governs what it can physically
take, so the *eligible destination set* differs by payload:
- **Gaseous CO₂** (the capture pathways — BECCS, BECCS-pp, WtE+CCS, AD+CCS, landfill-gas+CCS) may only
  go to a **CO₂-eligible** well: a Class VI / Subpart-RR well or an offshore CCS project — **not** a
  Class V biomass/bio-oil injection site (Vaulted/Charm). The `co2` payload is costed to the nearest
  *CO₂-eligible* well; if none is affordable, the capture pathway is disqualified by the cap (→ bio-oil
  / burial). US effect: ~97 counties that previously "stored" captured CO₂ at a nearby Class V site now
  correctly route to a real CO₂ well (often far → over cap), so e.g. **Los Angeles flips LFG+CCS →
  burial** (its nearest CO₂ store, Shute Creek, is ~1,460 km away).
- **Bio-oil and wet slurry** (bio-oil/HTL, injection) may use **any** well (Class V *or* VI) — they
  inject organic matter, for which Class V/disposal wells are the natural (and far more numerous) home.
  *Not* restricted (see the Class-V-coverage caveat — our Class V point set is only the curated CDR
  sites, far fewer than the real disposal-well universe, so restricting these payloads would wrongly
  starve them).
- **Storage access** (the good/moderate/poor grade that drives the decision branches) is graded on
  the CO₂ delivered cost to the nearest **CO₂-eligible well** (Class VI/RR or a CCS project). Because
  there is no good inventory yet of where biomass slurry or bio-oil could actually be injected, existing
  CO₂ wells are used as the **proxy** for those locations too — otherwise injection/bio-oil would be
  restricted to the two Class V sites Charm and Vaulted have developed. (Their payload *costs* in the
  US still route to any well.) *History:* the US/Canada transport files had not been regenerated after
  the routing change in `c17051d` and were graded on "CO₂ to the nearest *any* well" (incl. Class V);
  regenerated 2026-10-19 (US 81 county changes, e.g. Sierra counties near Charm but far from a Class VI
  well now grade "poor"). A per-payload grade was tried and **deferred** until a biomass-injection site
  layer exists.

**Delivered cost** = `mass_per_tCO₂(payload) × Σ_legs[mode $/t·km × routed-km] + per-mode handling +
CO₂ liquefaction (for gaseous CO₂ only)`. The **payload carbon density** is the crux — what's hauled
differs by pathway *and feedstock*, so the same distance costs very differently. The mass factor is
derived from the carbon mass-fraction of the material **as transported**: `tonnes hauled / tCO₂ stored
= 0.273 / f_C` (0.273 = 12/44; storing 1 t CO₂ needs 0.273 t C):

| Pathway | Moves to the well | ~f_C as hauled | ~t per tCO₂ |
|---|---|---|---|
| BECCS · BECCS-pp · WtE+CCS · AD+CCS | captured CO₂ (liquefied) | 27% (it's CO₂) | ~1.0 (+ liquefaction) |
| Bio-oil (pyrolysis) | densified bio-oil | ~50% | ~0.55 |
| Bio-oil (HTL) | deoxygenated bio-crude | ~60–65% | ~0.45 |
| Injection — woody residue | ground-woody slurry (~50% C dry, ~30% solids) | ~15% | ~1.8 |
| Injection — crop residue | crop-residue slurry (~45% C dry, ~28% solids) | ~13% | ~2.2 |
| Injection — manure / biosolids | native wet slurry (~38% C dry, ~18% solids) | ~7% | ~4.0 |
| Injection — MSW / mixed | — | ~10% | ~2.6 |
| Biomass burial · biochar | nothing — stored locally | — | 0 (no transport-to-well) |

The injection factor is **feedstock-specific** (a manure slurry is mostly water and lower-carbon, so it
hauls ~2× the mass of woody residue per tCO₂), and bio-oil was corrected from an earlier 0.45 (which
back-implied an optimistic ~60% carbon) to ~0.55 for raw/pyrolysis oil. A long haul therefore leaves
**bio-oil viable but prices slurry-injection out** — especially manure slurry — pushing far-from-storage
manure regions toward **HTL bio-oil** (densify, then haul) and dry residues toward pyrolysis bio-oil;
it is irrelevant to burial/biochar (stored locally). Example: *Polk Co, IA* (corn belt) routes
truck→rail→truck ~900 km to ADM Decatur — **bio-oil ≈ $29, crop slurry ≈ $129 /tCO₂**; a manure region
the same distance would see slurry ≈ $230 (the 4× factor) and so densifies via HTL instead.

**Mode model** (country-level $/t·km, tunable in `scripts/transport_common.py`): truck ~$0.12, rail
~$0.035, coastal ship ~$0.015, river barge ~$0.012, plus per-mode handling and a one-off ~$25/t CO₂
liquefaction. **Routing (v2):** a multimodal graph solved with a small per-region Dijkstra
(`scripts/us/build_us_transport.py` → `transport_us.json`), over:
- **Rail** — the **233 real NTAD intermodal (TOFC/COFC) terminals** (was 44 curated), so the truck
  first-mile to a railhead is short and realistic (built by `build_transport_nodes.py` from the NTAD
  feed; nodes in `data/geo/transport_nodes_us.json`).
- **Coastal ship** — port-to-port legs routed by **`searoute`**: real sea distance and a marine-lane
  **geometry that goes around land** (e.g. Gulf→Atlantic rounds Florida), cached at build time.
- **Inland barge** — a curated **navigable-river network** (Mississippi / Ohio / Missouri / Illinois /
  Tennessee corridors as ordered channel waypoints; corridors meet only at real confluences). Barge
  legs route **along the channel and are drawn following the river — never crossing land** — and
  require a connected waterway.

The cost-minimising *path* is payload-independent (carbon density is a scalar multiplier), so one path
is solved per region and scaled per payload. Each ship/barge leg carries its real water geometry for
the map; truck/rail legs are straight.

**Wells tiered by permit confidence.** Routing considers **all 36 US wells**, graded by how likely each
permit stage is to be operational in time for a project starting today (from the Class VI conversion
record — EPA had issued only ~11 final permits against 175–239 under review by 2025, with 3–5-yr
timelines, though state primacy is accelerating issuance):
- **Firm = operational + issued.** An *issued* Class VI permit has cleared the hard regulatory gate
  (~80–90% reach injection), so it is treated like operating storage — it can earn **"good"** access
  where the delivered cost is cheap. (1,161 US counties route to an issued well, e.g. ADM Decatur, Wabash.)
- **Draft** permit (public-comment stage, ~55–70%) → usable but **capped at "moderate"** and flagged.
- **Pending** application (no draft yet, ~30–50%, slow) → used **only as a fallback** when nothing firmer
  is affordable, capped at "moderate" and flagged speculative.

The same tiering applies to Canada (cross-border) and to the EU storage projects (under-**construction**
→ firm; **planned** → pending). This is also what lets river barging matter: Ohio-Valley counties barge
to the *issued* Wabash well; far-south counties reach the Louisiana "CCS-alley" *draft* wells. (There is
**no Class V well beyond the curated CDR sites** — EPA's UIC inventory publishes only state-level
*counts*, not locations; Class V/II well coordinates sit with ~30 state agencies, no clean national set.)

**Remaining caveats:** land legs (truck/rail) use great-circle × a mode detour factor rather than
real road/rail-network geometry, so drawn land legs are straight and their distance is approximate.
US rail terminals are the real NTAD set; **Canada and EU transfer nodes (rail hubs, ports, river
corridors) are curated major-node sets** (v1) — expandable to full national datasets later. *Planned
(v3):* real road/rail network geometry for land legs.

**Delivered (all-in) CDR cost.** Each pathway's `cost_band` (thesis §2.1) is its **conversion/capture**
cost only. The detail panel and ranked options therefore also show a **delivered cost** =
`conversion band + payload-weighted transport-to-well` (the §11 figure), e.g. BECCS pulp & paper in a
county that pays ~$64/tCO₂ to deliver its CO₂ reads *delivered ≈ $264–289/tCO₂ (conversion $200–225 +
transport ~$64)*. It is a **range** (the conversion band is wide), shown only in the transport-aware
scopes (US/CA/EU); storage-independent pathways (burial/biochar) carry no transport-to-well term, and
the global scope omits the line (no routed transport). This is **display-only** — it does not yet
re-order the ranking, which is still driven by the KPI plus the §11 transport cap/penalty; folding
total delivered cost into the ranking itself remains a possible refinement.

---

## 12. Consolidated data sources

Every layer, with its source and resolution. "Scope" = which view consumes it
(**G** global country-level; **US** county data + **CA** Canada census-division data, which
together form the combined **North America** scope; **EU** NUTS-2 scope).

### 12.1 Feedstock supply

| Layer | Scope | Source(s) | Resolution / method |
|---|---|---|---|
| Ag residues | G | FAOSTAT crop production × residue-to-product ratios × ~30% removal cap (published net/technical-potential sources keep their own); cross-checked Slade et al. 2014, IEA 2022, Tripathi et al. 2019 | Country |
| Ag residues | G (sub) | **US** DOE 2023 Billion-Ton + USDA NASS; **EU** JRC-S2BIOM; **Canada** StatCan crop production (Nov 2023); **China** NBS 2022 output + Liu et al. 2013 RPR; **India** MNRE atlas / Hiloidhari et al. + Agriculture Census | State / province |
| Ag residues | US | USDA **Census of Agriculture 2022** county crop production (corn, wheat, soy, sorghum, barley, oats, rice, cotton, sugarcane) × RPR × ~30% | County, scaled to BT23 state totals |
| Ag residues | EU | JRC **ENSPRESO** `MINBIOAGRW` | NUTS-2, scaled to country totals |
| Ag residues | CA | StatCan **Census of Agriculture 2021** CD residue-crop area (32-10-0309) × per-ha residue weight | Census division, scaled to province totals |
| Forestry residues | G | FAO FRA; **US** Billion-Ton; **EU** JRC-S2BIOM; **Canada** NRCan | Country / state |
| Forestry residues | US | State BT total allocated by **USFS FIA** county forest data (0.7 harvest-removals + 0.3 standing-biomass share) | County, scaled to state |
| Forestry — fuels residue | PT (EU scope) | **AGIF** national fuel-management area × shrub-clearing yield (MODELLED) | NUTS-2 by woodland + shrubland area; added to forestry total |
| Forestry — fuels potential (layer only) | US West | **Roads to Removal** (LLNL 2023) county thinning potential + acquisition cost by accessibility class | County FIPS; not in totals |
| Forestry — fuels residue | US | **USFS FACTS** + DOI/state via **TWIG** hazardous-fuel treatments (2018–2024 completed removal types, one unit once × per-type odt/ac, annualized) | County point-in-polygon; added to forestry total; WCS scale-up as a separate potential |
| Forestry — utilization flag | US | GHGRP wood-bioenergy capacity (in-range) + **EIA-63C** South pellet/export region | Qualitative caveat only; no tonnage change |
| Forestry residues | EU | ENSPRESO `MINBIOFRSR` (forest residue) + `MINBIOWOOW` (secondary wood) | NUTS-2, scaled |
| Forestry residues | CA | Province total allocated by CD land area *(weakest spatial layer — no CD timberland inventory)* | Census division, scaled |
| MSW | G | World Bank *What a Waste 2.0* (2018) totals + treatment shares; EPA (US); Eurostat (EU); biogenic fraction US≈0.61 / EU≈0.50 / LMIC 0.55–0.70 | Country |
| MSW & biosolids | US | Census **Vintage-2023** county population × per-capita allocation of state totals | County |
| MSW & biosolids | EU | Eurostat `demo_r_pjanaggr3` (2023; 2019 fallback UK) population allocation | NUTS-2 |
| MSW & biosolids | CA | StatCan **2021 Census** CD population (98-10-0002) × per-capita allocation of province totals | Census division |
| Animal manure | G | FAO livestock heads × excretion/dry-matter factors; IEA *Outlook for Biogas and Biomethane* (2020) | Country |
| Animal manure | US | USDA Census of Ag 2022 county livestock × volatile-solids weights | County, scaled to state |
| Animal manure | EU | ENSPRESO `MINBIOGAS` | NUTS-2, scaled |
| Animal manure | CA | StatCan Census of Ag 2021 CD cattle/pigs/poultry (32-10-0370/0372/0374) × manure-VS weights | Census division, scaled |
| Human / WWTP biosolids | G | IEA biogas outlook; population × treatment coverage × solids factor | Country |
| Nutrient status | G/sub | FAO FAOSTAT fertilizer use per ha 2022; Zhang et al. 2015 (China); AAFC (Canada) | Country / province |

### 12.2 CO₂ storage

| Layer | Scope | Source(s) | Form |
|---|---|---|---|
| Storage projects / hubs | G/EU | Global CCS Institute Status Report (2024), IEA CCUS database, company announcements | Points (operational / construction / planned) |
| Storage basins (capacity) | G | US DOE NATCARB / NETL Carbon Storage Atlas, EU CO2StoP, CO2CRC (Australia), regional assessments | Basin points, graded high/med/low |
| Saline storage formations | US | NETL **NATCARB** `NATCARB_Saline_Poly_v1502` (349 assessed formations), reprojected LAEA→WGS84 | **Polygons** |
| Storage formations | EU | JRC/SETIS **CO2StoP** `StorageUnits_March13.kml` (325 units) | **Polygons** |
| Wells — operational | US | EPA **GHGRP 2023 Subpart RR** reporters | Points |
| Wells — Class VI | US | EPA **Class VI Data Repository** (issued / draft / pending, to 2026) | Points |
| Wells — Class V | US | Curated biomass-injection / bio-oil (Vaulted Deep, Charm Industrial) | Points |
| Storage basins | CA | **Curated** simplified extents — Western Canada Sedimentary Basin (WCSB) + Williston (no open Canadian polygon atlas) | **Polygons** |
| CCS projects / hubs | CA | Curated (Quest, ACTL, Aquistore, Boundary Dam, Weyburn, Polaris/Atlas, Pathways, Wabamun, …); status operational / construction / proposed | Points (the "wells" layer) |

### 12.3 Retrofit-candidate facilities (and the gate)

| Layer | Scope | Source(s) | Notes |
|---|---|---|---|
| Biogenic point sources | G | IEA Bioenergy, company reports, Global CCS Institute, CEWEP (European WtE), industry registries | pulp&paper, WtE, bioenergy, ethanol, AD |
| Biogenic point sources | US | EPA **GHGRP 2023** (pulp&paper, bioenergy, WtE, ethanol), kept where biogenic CO₂ ≥ 25 kt/yr | Facility-level, reported biogenic CO₂ |
| Landfills (LFG gate) | US | EPA **LMOP** Landfill & Project Database (2024) — location, LFG collected, gas-collection Y/N, %CH₄, project type | 231 gas-collecting landfills ≥ 0.05 Mt CO₂/yr → LFG+CCS / LFG-RNG+CCS anchors |
| Biogenic point sources | EU | Curated European facilities (126); biogenic CO₂ estimated from capacity *(weakest EU layer)* | Expandable via E-PRTR |
| Biogenic point sources | CA | Curated (53: pulp&paper, WtE, fuel-ethanol, biomass energy, biogas/AD), seeded from the global tool; biogenic CO₂ capacity-estimated *(ECCC GHGRP has no clean biogenic column)* | Expandable via ECCC GHGRP |
| Anaerobic digesters (AD gate) | US | EPA **AgSTAR** livestock digester database, mapped to counties & aggregated | 459 matched → 191 county nodes |
| Anaerobic digesters (AD gate) | EU/G | **EBA-based regional cumulative clusters** (German states, Po Valley, Denmark, France, …) | `facilities_ad.json`, each with `proc_radius_km` |
| Anaerobic digesters (AD gate) | CA | Curated regional AD/RNG clusters (ON Golden Horseshoe, QC, S. Alberta, Fraser Valley) | each with `proc_radius_km` |
| Large WWTPs | US | EPA **FRS / NPDES** "major" POTWs (≥ 1 MGD) | Points |
| Large WWTPs | EU | EEA/EMODnet **UWWTD** (Waterbase), ≥ 150,000-PE plants | Points |
| Large WWTPs | CA | Curated major urban water-resource-recovery plants | Points |

### 12.3a AD maturity (AD+CCS-vs-injection for wet manure)

The continuous `ad_maturity` index (§5) — *biogas/biomethane actually produced ÷ sustainable
biomethane potential* — built by `scripts/build_ad_maturity.py` → `data/processed/ad_maturity.json`.

| Role | Scope | Source(s) |
|---|---|---|
| Potential (denominator) | G | **IEA *Outlook for Biogas and Biomethane*** (2025) — sustainable biomethane potential + utilization framing |
| Production (numerator) | G | **FAOSTAT** bioenergy (biogas production, bulk CSV); **IEA** production for biomethane-led markets; **IRENA** capacity cross-check |
| Manure share / EU detail | EU | **EBA Statistical Report** (feedstock-mix shares, plant counts) |
| Sub-national | US | **EPA AgSTAR** operating-digester capacity ÷ state manure potential (e.g. California 0.26) |
| Sub-national | CA | **Canadian Biogas Association** provincial fleet shares ÷ provincial manure (Ontario 0.41, BC 0.49) |
| Sub-national | EU | AD-facility density vs **JRC ENSPRESO** `MINBIOGAS` per NUTS-2 (within-country refinement) |

### 12.4 Geometry

| Layer | Scope | Source |
|---|---|---|
| Country + admin-1 polygons | G | Natural Earth 1:50m admin-0 + admin-1 (US, Canada, India, China), slimmed to `{id,name}` |
| County polygons | US | US Census TIGER/cartographic boundaries (~3,140 counties) |
| Census-division polygons | CA | StatCan **2021 Cartographic Boundary File** (ArcGIS GeoJSON), 293 census divisions |
| NUTS-2 polygons | EU | Eurostat **GISCO** NUTS-2 geojson (EU-27 + UK + Norway, ~290 regions) |

### 12.5 Key model constants (all tunable, in `scripts/engine_core.py`)

| Constant | Value | Role |
|---|---|---|
| `ODT_TO_CO2` | 1.47 tCO₂/odt | Crop residue, manure, biosolids → CO₂ yield |
| `FOREST_TCO2_PER_ODT` | 1.833 tCO₂/odt | Forestry residues (potential math only) |
| `WTE_BIOGENIC_CAPTURE` | 0.85 | WtE + CCS capture on biogenic carbon (potential math only) |
| `PROC_RADIUS_KM` | pulp&paper 150 / WtE 50 / AD 15 km | Retrofit-gate procurement radii |
| `AD_MIN_CAP_MTPA` | 0.01 Mt CO₂/yr | Cumulative AD capacity to enable `ad_ccs` (all biogas carbon) or `ad_rng_ccs` (upgrading-vent CO₂) |
| `AD_MATURITY_THRESHOLD` | 0.15 | `ad_maturity` score at/above which AD+CCS leads over injection for wet manure |
| `SECONDARY_FRAC` / `SECONDARY_ABS_MTPA` | 0.25 / 0.05 | MSW-fallback significance (relative OR absolute) |
| Storage grading (G) | good < 500 km / moderate < 1000 km | Centroid → nearest storage |
| Storage grading (US) | **cost-based**: good ≤ $66 / moderate ≤ $100 / poor > $100 (per tCO₂) | §11 transport cost replaces distance |
| Storage grading (CA) | good < 100 km / moderate < 300 km | distance (transport model not yet extended) |
| Storage grading (EU) | good < 150 km / moderate < 400 km | NUTS-2 scale, offshore-dominant |
| `TRANSPORT_BANDS` / `TRANSPORT_MAX_USD` | 33 / 66 / 100 ; cap 100 ($/tCO₂) | cost-band labels + storage-dependent cutoff |
| `TRANSPORT_KPI_PENALTY` | low 0 / medium 4 / high 8 | soft KPI penalty by cost band |

**Current coverage:** global 214 regions (2 "no viable pathway"); US 3,144 counties (266 "no viable
pathway" under cost-based access); Canada 293 census divisions (17 "no viable pathway"); EU 290 NUTS-2
regions (0). Raw source
files for the detail scopes live under `data/geo/us_raw/`, `data/geo/ca_raw/`, and `data/geo/eu_raw/`
(gitignored; re-fetch via each scope's `download_raw.sh`).
