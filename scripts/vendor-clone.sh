#!/usr/bin/env bash
set -euo pipefail

# Fetch exact upstream snapshots into ignored local vendor trees. ARIA-owned
# aria_extensions packages are tracked and must survive a fresh bootstrap.
mkdir -p vendor

clone_repo() {
  local name="$1" url="$2" revision="$3" license="$4"
  local dest="vendor/$name"
  local temp_root temp_repo current
  temp_root="$(mktemp -d "${TMPDIR:-/tmp}/aria-vendor.XXXXXX")"
  temp_repo="$temp_root/$name"
  trap 'rm -rf "$temp_root"' RETURN

  if [[ -f "$dest/UPSTREAM_VERSION.md" ]]; then
    current="$(sed -n 's/^Commit: //p' "$dest/UPSTREAM_VERSION.md")"
    if [[ "$current" == "$revision" ]]; then
      echo "$name already matches pinned commit $revision"
      rm -rf "$temp_root"
      trap - RETURN
      return
    fi
    echo "error: $dest contains a different upstream snapshot ($current); refusing implicit replacement" >&2
    return 1
  fi

  # A clean checkout contains only ARIA-owned extension files in this path.
  if [[ -d "$dest" ]]; then
    local unexpected
    unexpected="$(find "$dest" -mindepth 1 ! -path "$dest/aria_extensions" ! -path "$dest/aria_extensions/*" -print -quit)"
    if [[ -n "$unexpected" ]]; then
      echo "error: $dest has unversioned upstream content; refusing to overwrite it" >&2
      return 1
    fi
  fi

  git init -q "$temp_repo"
  git -C "$temp_repo" remote add origin "$url"
  git -C "$temp_repo" fetch --quiet --depth 1 origin "$revision"
  git -C "$temp_repo" checkout --quiet --detach FETCH_HEAD
  [[ "$(git -C "$temp_repo" rev-parse HEAD)" == "$revision" ]] || {
    echo "error: fetched $name revision did not match pin $revision" >&2
    return 1
  }
  [[ -f "$temp_repo/LICENSE" || -f "$temp_repo/LICENSE.md" || -f "$temp_repo/LICENSE.txt" ]] || {
    echo "error: $name snapshot has no root license file" >&2
    return 1
  }

  mkdir -p "$dest"
  # Copy upstream files while excluding ARIA's tracked extension namespace.
  tar -C "$temp_repo" --exclude=.git --exclude=aria_extensions -cf - . | tar -C "$dest" -xf -
  cat > "$dest/UPSTREAM_VERSION.md" <<EOF
# Local upstream snapshot

- Repository: $url
- Commit: $revision
- Upstream license reported by repository review: $license
- Scope: ignored local source checkout; not included in ARIA distributions.
- ARIA-owned extensions in aria_extensions/ are preserved separately.
EOF
  rm -rf "$temp_root"
  trap - RETURN
  echo "$name fetched at $revision (license: $license)"
}

clone_repo "aihawk" "https://github.com/feder-cr/Jobs_Applier_AI_Agent" "a0ed6e1d30ec79c73b411659baf17ccd4a1dc3c7" "MIT; adapter compatibility unverified"
clone_repo "skyvern" "https://github.com/Skyvern-AI/skyvern" "0990e348aca02953e1dfda2ff53955d389cd27c3" "AGPL-3.0"
clone_repo "browser-use" "https://github.com/browser-use/browser-use" "fb2d8d0d31b2ad1203c291c9f304a53e833d360f" "MIT"
clone_repo "openadapt" "https://github.com/OpenAdaptAI/OpenAdapt" "95c0ba7a15e104c825a052d463ea8da2732aa46b" "MIT"

echo "Vendor clone complete"
