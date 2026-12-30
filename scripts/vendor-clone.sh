#!/usr/bin/env bash
set -euo pipefail

# Fetch exact upstream snapshots into ignored local vendor trees. ARIA-owned
# aria_extensions packages are tracked and must survive a fresh bootstrap.
mkdir -p vendor

clone_repo() {
  local name="$1" url="$2" revision="$3" license="$4" env_prefix="$5"
  local dest="vendor/$name"
  local temp_root temp_repo staged previous current unexpected
  local url_var="ARIA_VENDOR_${env_prefix}_URL"
  local revision_var="ARIA_VENDOR_${env_prefix}_REVISION"
  url="${!url_var:-$url}"
  revision="${!revision_var:-$revision}"

  temp_root="$(mktemp -d "vendor/.aria-vendor.XXXXXX")"
  temp_repo="$temp_root/upstream"
  staged="$temp_root/install/$name"
  previous="$temp_root/previous"
  trap 'rm -rf -- "$temp_root"' RETURN

  if [[ -f "$dest/UPSTREAM_VERSION.md" ]]; then
    current="$(sed -n 's/^- Commit: //p' "$dest/UPSTREAM_VERSION.md")"
    if [[ "$current" == "$revision" ]]; then
      echo "$name already matches pinned commit $revision"
      return
    fi
    echo "error: $dest contains a different upstream snapshot ($current); refusing implicit replacement" >&2
    return 1
  fi

  # A clean checkout contains only ARIA-owned extension files in this path.
  if [[ -d "$dest" ]]; then
    unexpected="$(find "$dest" -mindepth 1 ! -path "$dest/aria_extensions" ! -path "$dest/aria_extensions/*" -print -quit)"
    if [[ -n "$unexpected" ]]; then
      echo "error: $dest has unversioned upstream content; refusing to overwrite it" >&2
      return 1
    fi
  fi

  git init -q "$temp_repo"
  git -C "$temp_repo" remote add origin "$url"
  git -C "$temp_repo" fetch --quiet --depth 1 origin "$revision"
  [[ "$(git -C "$temp_repo" rev-parse FETCH_HEAD)" == "$revision" ]] || {
    echo "error: fetched $name revision did not match pin $revision" >&2
    return 1
  }
  git -C "$temp_repo" checkout --quiet --detach FETCH_HEAD
  [[ -f "$temp_repo/LICENSE" || -f "$temp_repo/LICENSE.md" || -f "$temp_repo/LICENSE.txt" ]] || {
    echo "error: $name snapshot has no root license file" >&2
    return 1
  }

  # Fully assemble in a temporary directory before touching the destination.
  mkdir -p "$staged"
  if [[ -d "$dest/aria_extensions" ]]; then
    cp -a "$dest/aria_extensions" "$staged/aria_extensions"
  fi
  tar -C "$temp_repo" --exclude=.git --exclude=aria_extensions -cf - . | tar -C "$staged" -xf -
  cat > "$staged/UPSTREAM_VERSION.md" <<EOF
# Local upstream snapshot

- Repository: $url
- Commit: $revision
- Upstream license reported by repository review: $license
- Scope: ignored local source checkout; not included in ARIA distributions.
- ARIA-owned extensions in aria_extensions/ are preserved separately.
EOF

  # Atomic same-filesystem replacement. If installation fails, restore the
  # original extension-only directory and let the trap remove temporary data.
  if [[ -e "$dest" ]]; then
    mv "$dest" "$previous"
  fi
  if ! mv "$staged" "$dest"; then
    if [[ -e "$previous" ]]; then
      mv "$previous" "$dest"
    fi
    echo "error: failed to install staged $name checkout" >&2
    return 1
  fi

  echo "$name fetched at $revision (license: $license)"
}

clone_repo "aihawk" "https://github.com/feder-cr/Jobs_Applier_AI_Agent" "a0ed6e1d30ec79c73b411659baf17ccd4a1dc3c7" "MIT; adapter compatibility unverified" "AIHAWK"
clone_repo "skyvern" "https://github.com/Skyvern-AI/skyvern" "0990e348aca02953e1dfda2ff53955d389cd27c3" "AGPL-3.0" "SKYVERN"
clone_repo "browser-use" "https://github.com/browser-use/browser-use" "fb2d8d0d31b2ad1203c291c9f304a53e833d360f" "MIT" "BROWSER_USE"
clone_repo "openadapt" "https://github.com/OpenAdaptAI/OpenAdapt" "95c0ba7a15e104c825a052d463ea8da2732aa46b" "MIT" "OPENADAPT"

echo "Vendor clone complete"
