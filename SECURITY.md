# Security

## Reporting a vulnerability

Report a vulnerability privately, not in a public issue. Open the **Security** tab of
this repository and choose **Report a vulnerability**. Give the version or commit, the
part affected, the steps or the smallest program that shows the problem, and what an
attacker gains.

You get an answer within 5 working days. A confirmed vulnerability is fixed in a patch
release and published as a GitHub security advisory, with credit to the reporter unless
you ask otherwise.

## Scope

- The Python package `open-dieline-language` in `validator/`: the syntax checker, the reference
  processor and the DXF export. For example: a program that reads files outside the
  import directory, or runs code.
- ODL Studio in `studio/`: the server and the web app. For example: a request that
  reads files outside the workspace, or a program that runs script in the browser.
- The workflows in `.github/workflows/`.

The language itself is a specification. A rule that lets a program describe a wrong or
unsafe dieline is a defect; report it with the "Defect report" issue form.

ODL Studio is a local tool. It binds to `localhost` and has no authentication. Running
it on a public address is outside the supported use.

## Supported versions

Only the latest release receives security fixes. Before 1.0, there are no maintenance
branches.
