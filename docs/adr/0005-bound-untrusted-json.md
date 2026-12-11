# ADR-005: Reject ambiguous local JSON at the boundary

The prototype receives untrusted, local UTF-8 JSON. Standard Python decoding can
silently collapse repeated object fields or parse non-finite quantities. A
repeated field is not a second clinical observation. Reject duplicate fields,
non-finite numbers, invalid UTF-8 and input above 1 MiB before constructing a
handoff. Return the existing non-assessing error without echoing input. Keep the
clinical policy unchanged. The 1 MiB limit is an engineering limit for this CLI,
not a clinical threshold. A longitudinal record should model conflicting
observations as distinct sourced events instead of accepting duplicate keys.
