# Release artifact attestation

The workflow `.github/workflows/release-attestation.yml` is a future release
control. It runs only for a pushed version tag matching `vMAJOR.MINOR.PATCH`
(with an optional prerelease suffix). It rejects a tag whose exact commit is
not already an ancestor of `main`. The build job creates a wheel and source
distribution from that commit with read-only repository permissions. A separate
GitHub-hosted job attests only those two files with the pinned official Sigstore
GitHub attestation action, then verifies each file with `gh attestation verify`
against the repository, trusted workflow path, exact source commit, tag ref,
and SLSA provenance predicate.

## Before enabling a release

A repository owner must first protect the version-tag namespace and the
attestation workflow path, require review on `main`, and confirm the workflow
and its action pins. The current branch is a draft development branch; this
document does not create a tag, dispatch a run, publish a package, or change
existing release gates. Never move a tag after it has been verified.

## Evidence status

No version tag has been created and no run of this workflow has been executed.
Therefore there is no trusted release attestation or cryptographic acceptance
evidence yet. A YAML review or mocked verifier test cannot establish signed
provenance. After the owner has reviewed and merged the workflow and configured
the protections above, a future version-tag run must complete successfully and
the resulting wheel and source distribution must each pass the workflow's
real `gh attestation verify` command before describing them as attested.
