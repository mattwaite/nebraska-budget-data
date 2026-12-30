#!/bin/bash
# Read page images from the county filings with Apple's on-device text
# recognition. macOS only; needs poppler and imagemagick.
# Skips pages already read, so it is safe to run again.
#   read_scans.sh used    cover, summary and schedule pages -> scan_text/
#   read_scans.sh all     every page without usable text    -> ../pdf_cache/county_scans/
#   read_scans.sh totals  pages with department totals that do not add up yet,
#                         again at higher resolution        -> ../pdf_cache/county_scans/
cd "$(dirname "$0")" || exit 1
WORK=$(mktemp -d)
swiftc -O ../city_detail/read_scans.swift -o "$WORK/read_scans" || exit 1
export WORK
mkdir -p scan_text ../pdf_cache/county_scans
one() {                       # stem page dpi folder
  out="$4/$1.$2.$3.tsv"
  [ -s "$out" ] && return 0
  image="$WORK/$1.$3-$2"
  pdftoppm -r "$3" -gray -f "$2" -l "$2" -singlefile -png "../pdf_cache/$1.pdf" "$image" 2>/dev/null
  magick "$image.png" -deskew 40% +repage "$image.png"
  "$WORK/read_scans" "$image.png" > "$image.tsv" && mv "$image.tsv" "$out"
  rm -f "$image.png"
}
export -f one
python3 departments.py pages "${1:-used}" |
  xargs -P 6 -L 1 bash -c 'one "$@"' _
rm -r "${WORK:?}"
