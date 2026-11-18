# Kubernetes version catalogue (schema 1)

`catalog/versions.json` lists the Kubernetes versions whose node images and autoscaler images we publish.
`catalog/versions.json.sig` is a detached Ed25519 signature (base64, one line) over the exact bytes of
`versions.json`. The VirtConsole panel (Kubernetes > Supported Versions > Fetch available versions) downloads both
files from this repository over HTTPS, verifies the signature under the product release signing key and refuses
anything that does not verify. Change the file, re-sign it, publish both files together.

Top level (all required): `schema` (integer, 1), `purpose` (must be `hks-kubernetes-version-catalogue`, so a
signature made for another file can never be replayed here), `revision` (integer, raise it on every change),
`generated_at` (UTC timestamp), `versions` (list).

Per version: `semantic_version` (X.Y.Z), `state` (`active`, `deprecated`, `eol`; the panel treats a version past
`eol_date` as `eol`), `eol_date` (upstream end of life, YYYY-MM-DD, source https://endoflife.date/api/kubernetes.json),
`min_cpu_cores` (1-64), `min_ram_mb` (512-1048576), `supported_upgrade_from` (list of X.Y.Z that may upgrade to this
one: kubeadm upgrades one minor at a time), `min_panel_version`, `cluster_autoscaler_image` (under
`ghcr.io/hypervisor-io/`, tag plus `@sha256:` digest of the published image), `bundled_components` (object of
string versions; the panel reads `cilium` and `ccm_image`, the rest is informational and follows `scripts/bake.sh`),
`notes`, and `images.control_plane` / `images.worker`.

Per image: `name`, `url` (https, a `.qcow2` on `packages.virtconsole.com` or the project's object storage host),
`sha256`, `sha256_source` (`published` when a checksum file sits beside the image, `self-computed` when we
downloaded the file once and hashed it), `size` (bytes, equals the Content-Length; nodes require the size to match
exactly), `distro`, `distro_version`, `variant`, `built` (YYYY-MM-DD).

A version enters the file only when its image answers HTTP HEAD with the listed size and its autoscaler image digest
resolves in the registry (`scripts/validate-catalog.py`).
