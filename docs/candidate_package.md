# Candidate archive

A candidate archive is built from the exact tested Git commit, not a local working directory. The dedicated feature/candidate-package workflow produces an artifact named `sverchok-open3d-candidate` after the smoke suite passes on both configured Open3D versions and the archive passes an additional isolated extraction test on 0.20.

The artifact contains:

- sverchok_open3d-candidate.zip: the legacy Blender addon ZIP, with a single sverchok_open3d root directory.
- COMMIT.txt: source commit hash.
- SHA256SUMS: integrity checksum for the addon ZIP.

Download the artifact from the successful Actions run, extract the outer artifact ZIP, and select the inner addon ZIP in Blender Preferences > Add-ons > Install from Disk. Use a separate profile or portable Blender for testing. Enable a compatible Sverchok first. Open3D remains an external dependency installed via the addon preferences; use 0.20 for all features. Avoid installing multiple copies under different module names.

The workflow checks loading and computation from the extracted archive in a clean addon directory; it does not automate the interactive installation UI. It is not a published GitHub release or a Blender Extensions package. Version metadata remains unchanged pending a release decision. A new candidate must be built after integrating additional changes.
