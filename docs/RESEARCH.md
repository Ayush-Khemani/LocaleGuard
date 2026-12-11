# Research and domain grounding

Accessed 2026-12-11. These public references motivate an independent experiment; they do not prove any internal defect, tooling gap or employer endorsement.

- SAP Help, [Financials – Local Versions](https://help.sap.com/docs/SUPPORT_CONTENT/ficountry/5290563650.html): documents country/region-specific financial functionality alongside generic functionality. Supports modeling shared rules and country-specific differences.
- SAP Help, [Local Versions](https://help.sap.com/docs/SAP_S4HANA_ON-PREMISE/26b08c9979fa435faafcf6033ca0cf93/a372c2531bb9b44ce10000000a174cb4.html): local versions build on shared standard functions. Supports the synthetic cross-country regression scenario.
- SAP Help, [Supported Tasks by Country/Region](https://help.sap.com/docs/SAP_S4HANA_ON-PREMISE/1fcc3a0b67f84d4e9fc0ab250cfb433d/e1e45d742b924d9aac6b896527e944a2.html?locale=en-US): examples of country-specific electronic document functionality.
- SAP Careers, [Application Engineering Associate – SAP Globalization](https://jobs.sap.com/en/jobs/744000163885109/application-engineering-associate-sap-globalization/): public role description discusses AI-assisted engineering and Claude Code. Job descriptions may change or expire. Relevance is to publicly described engineering practices, not a claim about SAP's internal needs.
- OpenAI, [Iterating development workflows with Codex](https://developers.openai.com/cookbook/examples/codex/iterating-development-workflows-with-codex): persistent repository guidance and human-gated development history.

## Research backlog
Investigate SAP's public AI development guidance, public GitHub repositories and existing localization testing tools. Record dates, URLs, what is directly established and unresolved questions. Distinguish general testing techniques from evidence of a particular organization needing this product. Do not copy proprietary documentation, request internal access, or imply official affiliation.

## XRechnung sources

- SAP documents sending German XRechnung as UN/CEFACT CII XML through SAP Document and Reporting Compliance. This grounds the document workflow. [SAP Help](https://help.sap.com/docs/SAP_S4HANA_CLOUD/e2d057b7b4df44ba941a040d4dda2956/deb1fb7a60a9429dbc875721eed4c079.html)
- KoSIT's 2026-08-31 configuration identifies the supported XRechnung 3.0 profile and KoSIT Validator 1.6.3. The public test-suite release provides standard fixtures in CII and UBL. [Configuration](https://github.com/itplr-kosit/validator-configuration-xrechnung/releases/tag/v2026-08-31) · [Test suite](https://github.com/itplr-kosit/xrechnung-testsuite/releases/tag/v2026-08-31)
