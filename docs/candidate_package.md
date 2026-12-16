# Candidate archive

A candidate archive is built from the exact tested Git commit, not a local working directory. The dedicated feature/candidate-package workflow produces an artifact named `sverchok-open3d-candidate` from the Open3D 0.20 job after its smoke, persistence and isolated extraction tests pass. Verify that the entire workflow, including the 0.19 job, is green before using the candidate.

The artifact contains:

- sverchok_open3d-candidate.zip: the legacy Blender addon ZIP, with a single sverchok_open3d root directory.
- COMMIT.txt: source commit hash.
- SHA256SUMS: integrity checksum for the addon ZIP.

Download the artifact from the successful Actions run, extract the outer artifact ZIP, and select the inner addon ZIP in Blender Preferences > Add-ons > Install from Disk. Use a separate profile or portable Blender for testing. Enable a compatible Sverchok first. Open3D remains an external dependency installed via the addon preferences; use 0.20 for all features. Avoid installing multiple copies under different module names.

The workflow checks loading and computation from the extracted archive in a clean addon directory; it does not automate the interactive installation UI. It is not a published GitHub release or a Blender Extensions package. Version metadata remains unchanged pending a release decision. A new candidate must be built after integrating additional changes.

The first candidate passed all checks in [run 49166371397](https://github.com/vicdoval/sverchok-open3d/actions/runs/49166371397). The feature/candidate-package-rc1 branch rebuilds the archive from the combined integration commit plus this documentation; it does not create a release tag.
