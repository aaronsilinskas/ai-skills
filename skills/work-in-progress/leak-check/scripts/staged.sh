#!/bin/sh
# The leak check on the index, which the home's hook runs before a commit; file names passed are ignored.
# The leak-check skill lists its exit codes and output. Needs python3 3.11 or later.
exec python3 -I "$(dirname "$0")/leak_check.py" staged "$@"
