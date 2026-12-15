# Third-party notices and scope of the software licence

The [MIT licence](LICENSE) applies to original SentinelIDS software and associated documentation to the extent the stated copyright holder has the right to license them. It does not relicense third-party material. No third-party copyright, licence, attribution or notice is superseded. The MIT grant itself is not modified by the project's separate operational release gate.

## Dataset and research materials

UNSW-NB15 is not MIT-licensed by this project. The [official UNSW provider page](https://research.unsw.edu.au/projects/unsw-nb15-dataset), consulted 2026-12-15, grants free academic research use, requires agreement with the authors for commercial use, and requests citation of five specified papers. See [dataset verification](docs/dataset_verification.md). Permission to redistribute the data or derived model artifacts is not established by this statement. Do not distribute dataset copies, private ledgers, row-level predictions or trained models through this project. Publisher articles, supplied templates, quotations and other third-party material retain their respective rights. Verify all required citations and publication metadata at the source before the chapter is submitted.

## Dependencies and container components

The exact 73 project dependency pins are listed in [requirements.txt](requirements.txt). The [runtime lock](docker/runtime.lock), [verification lock](docker/verification.lock), [base image record](docker/base.json) and [CI documentation](docs/block34_ci.md) identify additional installation and execution contexts. Dependencies, transitive packages, CPython, OS packages, base image layers, fonts, and GitHub Actions retain their own licences and notices. This file is a scope and inventory pointer, not a complete third-party licence bill of materials or a compatibility opinion. The Docker image is not being distributed. Before any authorized distribution, inspect the actual artifacts, enumerate applicable licences including bundled/native components, preserve required licence texts and notices and satisfy any additional obligations. A vulnerability audit does not establish licence compatibility.

## Release status

SEC-13 OPEN; production model loading and export disabled; Windows private audit storage unverified; production release BLOCKED. See the [academic source-only scope decision](docs/block37_academic_scope.md). No model, dataset, packaged dependency or image redistribution is authorized. Public source availability and DOI must be verified separately.
