# Glossary Map

This repo's domain docs are multi-context.
Each context keeps its own glossary and its ADRs in its `docs/adr/`.

## Contexts

- [Skills](./GLOSSARY.md): the terms several skills share (home, project, leak check, hooks), with the decisions that govern them in the root `docs/adr/`
- [kaizen](./kaizen/GLOSSARY.md): the command-line tool in `kaizen/`, with its domain map in `kaizen/docs/domain.md`; it remains until [#369](https://github.com/aaronsilinskas/ai-skills/issues/369) deletes it

## Relationships

- **kaizen → Skills**: kaizen uses the root glossary's terms; its own glossary keeps only the terms that go with it.
