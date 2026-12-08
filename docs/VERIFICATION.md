# Verification record

Checked on 8 December 2026. This record describes the independent publishing copy; Desktop originals were inspected read-only.

## Existing tests and functional checks

19 backend tests; 4 frontend tests. Frontend production build and frontend lint passed. Actual saved evaluation UI was captured from a live local backend. Saved exact-match and parse-valid counts were checked against the CSV.

## Checks not established

No base-model download, full live generation, CUDA run or retraining was performed. Inference tests use doubles for model objects. SQL validation, schema checks and read-only demo execution are covered by real local tests.

## Secrets and privacy review

No Gitleaks finding was detected in the publishing candidate. The local SQLite database was excluded to avoid carrying any prior query history. The app regenerates its synthetic demo data.

Gitleaks scans were supplemented by credential-named literal checks, notebook/source inspection, large-file review and a separate scan of BroFarmAi history. Pattern scanning cannot prove the absence of every secret or private record. No credential was tested against a provider.

## JavaScript dependency audit

`npm audit` reported the following affected installed packages from the existing lockfile. The table includes transitive and development dependencies; a registry match does not establish reachability in this application. No lockfile or application source was changed.

| Package | Severity | Direct dependency |
| --- | --- | --- |
| `@typescript-eslint/eslint-plugin` | moderate | no |
| `@typescript-eslint/parser` | moderate | no |
| `@typescript-eslint/type-utils` | moderate | no |
| `@typescript-eslint/typescript-estree` | moderate | no |
| `@typescript-eslint/utils` | moderate | no |
| `@vitest/mocker` | moderate | no |
| `cross-spawn` | critical | no |
| `dompurify` | high | no |
| `minimatch` | moderate | no |
| `monaco-editor` | low | no |
| `tinypool` | critical | no |
| `typescript-eslint` | moderate | yes |
| `vitest` | critical | yes |
| `ws` | high | no |

<details>
<summary>Registry advisory references</summary>

- [ws: Memory exhaustion DoS via unbounded automatic pong responses](https://github.com/advisories/GHSA-37g9-w4hg-h9qr)
- [Tinypool: Prototype Pollution gadget in worker options leads to Remote Code Execution](https://github.com/advisories/GHSA-5gmw-xhrv-c9v3)
- [DOMPurify: IN_PLACE returns a force-removed rawtext root whose text carries attacker markup — pure HTML reparse executes](https://github.com/advisories/GHSA-6688-9rhm-gjv2)
- [Vitest: Path Traversal / Arbitrary File Read via @vitest/mocker Redirect Mock](https://github.com/advisories/GHSA-82fw-gwwq-j7x9)
- [Tinypool: Prototype Pollution Gadget to RCE in run() options](https://github.com/advisories/GHSA-85c8-ppgw-ccpr)
- [DOMPurify: SMIL attributeName=href guard is skipped when PARSER_MEDIA_TYPE is application/xhtml+xml](https://github.com/advisories/GHSA-c6gr-qvv4-5v3f)
- [minimatch: minimatch.escape() output matches more or less than the literal input](https://github.com/advisories/GHSA-c859-jr93-m5j4)
- [DOMPurify SAFE_FOR_TEMPLATES bypass: split template expressions survive in attached shadow root content on DOM output modes](https://github.com/advisories/GHSA-cg2g-xh64-v4q7)
- [minimatch has potential denial of service via globparts amplification](https://github.com/advisories/GHSA-g3hv-75wg-m249)
- [cross-spawn: Command injection on Windows when spawning batch files](https://github.com/advisories/GHSA-ghv9-86vm-4v8m)
- [DOMPurify SAFE_FOR_TEMPLATES bypass: nested <form> makes a template expression reassemble when sanitized output is reparsed](https://github.com/advisories/GHSA-hrxw-jjj6-2g2j)
- [cross-spawn: Argument injection on Windows via backslashes before a double quote](https://github.com/advisories/GHSA-m6qr-m48x-3xhh)
- [DOMPurify IN_PLACE: hook that removes a parent or sibling leaves the detached subtree's event handlers armed (incomplete fix for GHSA-p98j-92pf-mc4p)](https://github.com/advisories/GHSA-mrv2-3pqr-j5jr)
- [DOMPurify: IN_PLACE: node-removing afterSanitize hook leaves detached subtree event handlers armed, causing DOM XSS](https://github.com/advisories/GHSA-p98j-92pf-mc4p)
- [DOMPurify: SAFE_FOR_TEMPLATES bypass: template expressions reassemble when sanitized output is reparsed (nested <form> and orphaned end tags)](https://github.com/advisories/GHSA-qm7q-q8h9-jg8q)
- [Vitest: Code injection via unauthenticated manual mock registration](https://github.com/advisories/GHSA-qxg6-89mg-rqv8)
- [cross-spawn: Command injection on Windows when the command is not a plain program name or path](https://github.com/advisories/GHSA-w3gc-668g-rf8f)

</details>

## Python dependency audit

`pip-audit` matched known advisories for these installed runtime packages. Versions were resolved from the unchanged requirements; this is not a reachability assessment.

| Package | Installed version | Distinct reported IDs |
| --- | --- | --- |
| `transformers` | `4.57.6` | 6 |

The audit also flagged environment packaging tools (`pip`, `setuptools`), which are outside application source and are reported separately from runtime packages.

## Source preservation

Application source, dependency manifests, model artifacts and notebook bytes are preserved. Changes are limited to README/documentation, custom SVG assets, genuine screenshots, .gitignore and an example environment file. Generated caches/dependencies are excluded. Existing source issues are documented rather than silently repaired. No new license was added.
