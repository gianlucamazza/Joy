# Research gaps, contradictions and next steps

## 1. Inconsistencies found inside source abstracts (flagged, not corrected)

1. **Peterson 1996 (PMID 8682712).** The conclusion says "hyperkalemia and hypernatremia are characteristic", but the results report hyponatraemia (183/225). This is probably a typographical error; the full text needs checking. See `LAB-001`.
2. **Schofield 2021 (PMID 33555046).** Anorexia and vomiting are both given as 48/66 = "66.7%", but 48/66 is 72.7%. The percentage is withheld. See `CLN-001`.
3. **Eiermann 2025 (PMID 41063657).** It reports 54 dogs with HA, but the sex counts (29 + 26) and the mortality denominator (3/55) imply 55. See `CLN-003` and `PRG-005`.

## 2. Contradictions between sources

| Topic | Conflict | Records |
|---|---|---|
| Sex predisposition | Female excess (Peterson 1996: 71%; Hanson 2016: RR 1.85) vs no sex association (Schofield 2021, multivariable) vs more males (Eiermann 2025) | EPI-001, EPI-003 |
| Basal cortisol ≤2 µg/dL sensitivity | 100% (Lennon, n=13; Bovens, n=14) vs 99.4% (Gold, n=163) and 98.2% (Da Silva, n=55). Specificity ranges from 63.3% to 78.2% | DXT-003 to DXT-007 |
| Basal cortisol ≤1 µg/dL | Sensitivity 100% (Lennon) vs 85.7% (Bovens) | DXT-003, DXT-004 |
| HA prevalence in chronic GI signs | 4% (Hauck 2020) vs 0.9% EEH (Tardo 2024) vs 0.3% (Gallego 2022) | DDX-007 |
| Na:K < 14 "only in Addison's" | Refuted by two whipworm cases with Na:K 13.2 and 15.4 (Ruckstuhl 2002) | DDX-003 |
| Megaoesophagus | Absent in 22 dogs (Melián 1999) vs repeated case reports in glucocorticoid-deficient dogs | CLN-009, CAS-001 |
| Age of EEH vs typical | EEH older (Thompson 2007; Sherrod 2025: 8.3 vs 5.1 y) vs younger (Lifton 1996: < 7 y) vs no difference (Eiermann 2025) | CLN-006 to CLN-008 |
| Crisis risk in EEH | Fewer crises (Emming 2025 survey) vs documented EEH crises (Morris 2025; Abrams-Ogg 2026) | CRI-005 |
| DOCP start dose and route | Label 2.2 mg/kg (EU SPC: subcutaneous) vs AAHA "1.1–1.5 mg/kg may be appropriate" vs low-dose 1.5 → median 1.1 mg/kg (Sieber-Ruckstuhl 2019). Route is SC in the EU SPC, IM in MSD text, IM/SC in AAHA | TRT-002 to TRT-004, TRT-011 |
| DOCP interval | 25–30 days (label/AAHA) vs individualised median 58 days (Jaffey 2017) vs trial mean 38.7 days (SPC) | TRT-003, TRT-005 |
| Prognosis | "Excellent" (Sherrod 2025; Lathan 2018) vs 1.9× relative risk of death (Hanson 2016) vs median 2 y in juvenile NSDTR (Brown 2026) | PRG-001, PRG-003, PRG-004 |
| Frequency metric | 0.06% period prevalence (UK) vs 2.3/10,000 dog-years incidence (Sweden) vs "≈3 of 1,000" cited in Reagan 2020 | EPI-010 |

## 3. Outdated figures retired or down-weighted

- The **1979–1993 series** (Peterson 1996; Kintzer 1997, median survival 4.7 y) are kept with era labels. For current prognosis, prefer Sherrod 2025 (DOCP era: 5.7 y typical, 5.6 y EEH).
- **Fludrocortisone-era dose escalation** (Kintzer 1997) is historical. Fludrocortisone suppresses renin less than DOCP (Baumstark 2014).
- **Terminology.** "Atypical" is used inconsistently in the literature. The package uses "eunatraemic eukalaemic hypoadrenocorticism (EEH)" for the electrolyte-normal phenotype and avoids implying an intact zona glomerulosa (Abrams-Ogg 2026 found trizonal atrophy with normal electrolytes).
- The prior Italian guide's prevalence statement, which cited Kelch 1998 via the Bologna PDF, was **not re-verified** and is not used.

## 4. Areas with insufficient evidence in this release

- **No systematic review or meta-analysis** of diagnostic accuracy was found or included.
- **Mimics without a verified primary source:** sepsis, diabetic ketoacidosis, acute haemorrhagic diarrhoea syndrome and insulinoma are listed only as analytical entries with `evidence_status: no_verified_source_in_this_release` or `partial_inference`.
- **Hyperkalaemia ECG thresholds and frequencies** rest on case reports only.
- **Hypoglycaemia frequency** is not quantified in the verified abstracts.
- **Owner experiences** come from only two peer-reviewed sources (Hupfeld 2022; the Sherrod 2025 questionnaire). The Italian owner-association site in the prior guide was not re-verified and is excluded.
- **Primary-care diagnostic accuracy and diagnostic delay** (time-to-diagnosis distributions) are poorly quantified.
- **ML screening models** have limited external validation (Martineau 2026: sensitivity fell to 58.8% at a 50% threshold) and are not validated on owner-entered data.
- **Hydrocortisone** for long-term management: evidence is limited to surveys.
- **Full texts not reviewed.** Abstract-level extraction may miss assay details and exclusion criteria.

## 5. Prioritised next steps

1. **Veterinary review** (blocking) of all 14 safety proposals and the clinician-only therapy and crisis records, by a licensed veterinarian, ideally a board-certified internist.
2. **Full-text check** of the three flagged inconsistencies and of the diagnostic-accuracy studies (assay, inclusion criteria).
3. **Source the mimics** (sepsis, DKA, AHDS, insulinoma) and ECG hyperkalaemia data from peer-reviewed sources.
4. **License verification** of the open-access articles (BMC, MDPI, Frontiers, Scientific Reports, PMC OA subset) through Europe PMC. The lookup timed out during curation on 2026-12-11, so all are marked non-redistributable.
5. **Ingest at title level only for now:** Friedenberg 2017 (Standard Poodle WGS, PMID 27864587), Safra 2011 (DLA spurious associations, PMID 21741283), Fracassi 2025 (urinary cortisol screening, PMID 39842128) and Guzmán Ramos 2022 (CC-BY review) for classification detail.
6. **Search for a systematic review** and for Italian and German-language literature, to reduce language bias.
7. **Validation design.** Use these records only as retrieval and grounding material. Clinical validation must follow JOY `docs/VALIDATION.md`, with consented blinded cases and excluding the founding case.
