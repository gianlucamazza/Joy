# Public release policy (EU/Italy review pending)

Open-source software, original research design, synthetic fixtures and a minimal project-origin statement can be shared without distributing original records. No legal opinion or blanket permission is implied.

Clinical animal data are not automatically human special-category health data, but linked owner/client/staff information can be personal data under GDPR. Removing names is not enough if linkage remains reasonably possible. See GDPR recital 26 and articles 4, 5 and 6: https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng/ ; Italian Garante guidance on re-identification: https://www.garanteprivacy.it/web/guest/home/docweb/-/docweb-display/docweb/10036817 .

## Public case-release checklist (all gates required)
- Confirm authority from the animal's owner/client and relevant rights holders; obtain documented permission where applicable. Determine lawful basis, notice and rights handling for any personal-data processing.
- Review necessity of each attribute; remove people, contacts, exact dates, institutions, microchip, signatures, record numbers, image metadata and other linkage clues.
- Assess contextual re-identification, including public repository owner, social posts, rare combinations and longitudinal values; do not call pseudonymized records anonymous.
- Review copyright and permissions for any report images, templates or third-party narrative; prefer original factual summaries.
- Obtain clinical review of chronology, outcome and limitations; no diagnosis report means owner-reported outcome only.
- Review final staged files, history, issue bodies, CI logs and attachment paths before any public commit. Public Git history and forks may persist even after deletion.
- Record approval privately. No real records or identifying details in public issues.

For deployment, separate legal/privacy/security and veterinary professional review is required. No hosted collection or clinical release at this stage. Apache-2.0 applies only to original software and documentation.
