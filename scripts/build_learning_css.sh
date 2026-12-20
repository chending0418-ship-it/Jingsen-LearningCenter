#!/usr/bin/env bash
# Regenerate after changing utility classes in the six pages below.
# Ship the result with the app. Production needs neither npm nor a CSS CDN.
set -euo pipefail
cd "$(dirname "$0")/.."
pages=(
  static/english.html static/admin.html static/admin_create.html
  static/admin_detail.html static/admin_skills.html static/admin_word_matching.html
)
# Keep fractional alpha values intact. Hex rounding can change translucent pixels.
# Include inline JS templates, toast states and validation classes.
sources=$(IFS=,; echo "${pages[*]}")
npx --yes tailwindcss@3.4.17 --content "$sources" -o static/learning_utilities.css
