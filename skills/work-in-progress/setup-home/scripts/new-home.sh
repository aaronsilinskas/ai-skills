#!/bin/sh
# Prints "new home" or "existing home": existing when a readable page in
# projects/, README.md aside, has a path naming this repo's root, the same
# test as registry.sh's "the home's page".
#
# Usage: sh new-home.sh
# Run from anywhere inside the repo.

. "$(dirname "$0")/lib.sh"
tab=$(printf '\t')

root=$(git rev-parse --show-toplevel) || exit 1
cd "$root" || exit 1
while IFS= read -r n; do
  [ -n "$n" ] || continue
  IFS=$tab read -r kind a rest <<END
$(parse_page "projects/$n.md")
END
  if [ "$kind" = readable ] && names_folder "$a" "$root"; then
    echo "existing home"
    exit 0
  fi
done <<END
$(page_names)
END
echo "new home"
