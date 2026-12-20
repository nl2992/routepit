# Citation check for the M3 related-work additions (2026-12-20)

Each new entry was checked against its DOI record on Crossref (api.crossref.org/works/<DOI>): title, full author
list, venue, year and pages match references.bib. No LLM was used. The context sentence in the paper was checked
against what each paper is about.

| key | DOI | venue, pages | used for |
|---|---|---|---|
| koreeda2021contractnli | 10.18653/v1/2021.findings-emnlp.164 | Findings of EMNLP 2021, 1907-1919 | document-level NLI over contracts with evidence spans |
| sun2022conditionalqa | 10.18653/v1/2022.acl-long.253 | ACL 2022, 3627-3637 | answers that hold only under conditions stated in the document |
| lee2014context | 10.3115/v1/P14-1135 | ACL 2014, 1437-1447 | context-dependent semantic parsing of time expressions |
| thorne2018fever | 10.18653/v1/N18-1074 | NAACL 2018, 809-819 | fact extraction and verification against evidence |
| rashkin2023ais | 10.1162/coli_a_00486 | Computational Linguistics 49(4), 777-840 | attribution of generated text to sources |

Already present and unchanged: kamath2020selective (10.18653/v1/2020.acl-main.503, checked the same way), cosler2023nl2spec, ahmad2020policyqa, zhang2021situatedqa, chen2021timeqa.
Not added: El-Yaniv and Wiener (2010), JMLR has no Crossref DOI to check against and selective prediction is already covered.
