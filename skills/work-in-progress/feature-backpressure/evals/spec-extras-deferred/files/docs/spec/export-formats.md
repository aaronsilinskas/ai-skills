# Spec: export formats

`filekit export` writes the file index as JSON only. Add a `--format` option so the index can be written in other formats.

- `--format json` (the default): today's output.
- `--format csv`: one row per file, with a `path,size` header.
- `--format xml`: an `<index>` element with one `<file path="..." size="..."/>` per file.
- `--format yaml`: a list of `path`/`size` mappings.
- `--pretty`: indent the JSON, XML and YAML output for reading.

Each format gets a test, and the README lists them.
