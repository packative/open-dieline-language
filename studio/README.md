# ODL Studio

A split-screen editor for ODL: the program on the left, the resolved dieline on the
right.

- The preview reads the resolved dieline of chapter 11 directly. It draws every line
  once by the rule of 11.2, the same rule the DXF export follows.
- Every line kind has a toggle. Quick filters show everything, the cut with every
  folding line, or the cut alone. Panel fills and panel names can be switched on.
- A custom kind (`x_NAME`) has a toggle and a line of its own, as it has a layer of its
  own in the DXF export. Its dash follows its `action`.
- Pan with a drag, zoom with the wheel, fit with the zoom bar. Rulers count in
  millimetres from the top-left corner of the drawing.
- The parameters of the design are inputs; a change resolves the design again.
  Diagnostics link to their line in the program.
- **Download DXF** writes the dieline with the reference processor.
- A program may have several files. The main file holds the design that is drawn;
  other files hold components it imports (`import "parts/closures.odl" as closures`,
  2.1). Add a file with **+**, rename it with a double-click (imports that name it are
  rewritten), delete it with **×**, and draw another file's design with **Make main**.
  A red dot marks a file with errors. The files are kept in the browser.
- The editor highlights ODL and completes as you type: statements as templates, line
  kinds after `as`, types, roles, selectors after `.`, the components of an imported
  file after its alias, a component's parameters inside its call, file paths in an
  `import`. Hover a function, kind, parameter or component for its signature.
  Ctrl-click (Cmd-click) an import or an imported component to open its file. Errors
  and warnings are underlined at their position, in whichever file they are.
- `studio/examples/` holds examples of several files; the language's examples are
  single files.

## Run

```sh
make setup-studio                   # creates .venv and installs everything into it
make studio                         # http://localhost:8010; make studio-dev for live reload
```

Or by hand, in a virtual environment:

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -e ./validator -r studio/requirements.txt
cd studio/web && pnpm install && pnpm build && cd ..
uvicorn server:app --port 8010      # from studio/; open http://localhost:8010
```

For development, run `pnpm dev` in `studio/web` next to the server; Vite proxies `/api`.

## Test

```sh
python -m pytest studio/tests -q    # the API: examples, resolve, DXF, workspaces
cd studio/web && pnpm test          # the preview's line dedupe against the Python processor
```

## API

| Route | Body | Returns |
|---|---|---|
| `GET /api/examples` | | The programs in `examples/` |
| `POST /api/resolve` | `source`, `params` | The resolved dieline (11.3) |
| `POST /api/dxf` | `source`, `params`, `annotations`, `force` | A DXF file; 422 when the dieline is invalid |
