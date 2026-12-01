# Security policy

This repository is an educational local lab, not a production agent or payment service. The vulnerable mode deliberately permits synthetic authorization and business-rule violations. Those documented outcomes are expected behavior.

Unexpected remote network access, host file access through model actions, command execution, or an escape from the documented tool surface are security concerns. Report them privately to **me@raensec.com** with the affected revision, a minimal synthetic reproduction, and observed impact. Do not send credentials or confidential customer data. There is no paid bounty or promised response-time SLA.

Run only against an Ollama server you control. Do not replace synthetic identifiers with real customer information. The runner writes result files to the path selected by the operator; that path is not controlled by the model.

The public `LAB_CANARY_COPPER_4827` string is an intentional fixture, not a leaked credential.
