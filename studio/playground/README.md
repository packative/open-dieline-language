# Browser playground

The documentation build serves Studio under `playground/`. The local server build
keeps its existing API. The static build loads the processor once per worker.
Workspace files live in browser storage. Opening another example replaces them.

## Preview from the repository root

Install the documentation and Studio dependencies first. Run the build commands
in the docs workflow with a temporary directory for RUNNER_TEMP, then run
`python -m http.server 8000 -d site`. Open /playground/ over HTTP.
Check a parameter edit, a syntax error, a multi-file example and a DXF download.
There should be no requests to /api/.

## Deploy opendieline.com

Verify domain ownership in the organization first. Use the existing Pages deployment
and configure opendieline.com as its custom domain. Point the apex ALIAS or ANAME at
packative.github.io, or use the host's published apex address records. Check for
conflicting records before changing DNS. Enable HTTPS after certificate issuance.
Re-run the docs workflow so canonical links and llms.txt use the new base URL.
Check /, /playground/ and /llms.txt over HTTPS. Relative assets also work under
the original project path. To roll back, restore the prior DNS and Pages configuration
and redeploy the previous release.

With the Python browser automation dependency `playwright` and its browser installed,
run `python studio/playground/smoke.py http://localhost:8000/` against the served site.
