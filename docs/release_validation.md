# Release candidate validation

This checklist is for the expanded Sverchok-Open3D development branch. It does not declare a release or change the addon version.

## Automated gate

- [ ] Current integration commit passes the complete CI matrix on Blender 4.5.10 / Open3D 0.19 and 0.20.
- [ ] Pending feature/fix branches are reviewed and integrated or explicitly deferred.
- [ ] All four standalone benchmarks run against the same candidate commit; record links and runner configuration.
- [ ] Existing and new JSON examples import and evaluate without unexpected missing nodes.
- [ ] Check addon disable/enable and Blender restart without duplicate registration or menu entries.

## Recorded validation

- [x] [Blender 5.x compatibility matrix](https://github.com/vicdoval/sverchok-open3d/actions/runs/49166317476): four combinations passed, in addition to two Blender 4.5.10 jobs.
- [x] [Addon registration lifecycle](https://github.com/vicdoval/sverchok-open3d/actions/runs/49151854953): two reactivation cycles.
- [x] [Native viewer persistence](https://github.com/vicdoval/sverchok-open3d/actions/runs/49151955808): save, reopen, update and deletion.
- [x] [Consolidated benchmarks](https://github.com/vicdoval/sverchok-open3d/actions/runs/49149653474): all four scripts passed on the benchmark branch; not a measurement of every subsequent commit.
- [x] [First candidate ZIP](https://github.com/vicdoval/sverchok-open3d/actions/runs/49166371397): extracted archive passed smoke tests on Open3D 0.20.

These record completed tests on their specific commits. The final candidate still requires its own CI and interactive review.

## Interactive Blender checklist

Use a fresh Blender profile or a separate portable installation and a saved test file. Install a compatible Sverchok build, then the candidate ZIP. Record Blender, OS, Open3D, GPU/backend and commit. Avoid testing over production files.

| Area | Test | Expected |
| --- | --- | --- |
| Registration | Enable addon, inspect Open 3D menu and sockets | All 70 nodes available, correct menu, no registration exceptions |
| Examples | Import the four new examples | Correct links, geometry, expected counts, no extra list nesting |
| Point Cloud Draw Viewer | Toggle points, normals, X-Ray, overlays; change colors and limits | Stable display, correct colors, normal length, clean removal |
| Triangle Mesh Draw Viewer | Faces only, edges only, combined, X-Ray, budget | Correct indexed geometry and colors; no callbacks left after removal |
| Native viewers | Connect, edit, duplicate nodes, change input count, disconnect | Stable objects, independent owners, cleanup of obsolete objects |
| Native attributes | Test colors, UVs, normals, material IDs, radii | Correct values in Spreadsheet and appropriate geometry domains |
| Collection/material | Change destination and material; resize geometry | No unintended loss of assigned material; inspect collection membership |
| Save/reopen | Save with native viewers and reload | Stable ownership and regenerated data; no duplicate objects |
| Spatial queries | Shared scene, several consumers, miss rays, signed distance | Expected distances and IDs; closed-mesh assumptions observed |
| Voxelization | Solid box, union, morphology, greedy surface | Expected cell counts; documented nonmanifold/T-junction limitations |
| Registration | Transform and align a synthetic cloud | Known transform recovered within tolerance |
| Legacy trees | Load representative saved graphs from original addon | No broken links; review intentional behavior corrections |
| Stress | Progressively increase points/triangles; cancel or disconnect | No unexplained retained objects; monitor process RSS and viewport response |

## Release decision

- [ ] Confirm Blender version and platform support; only claim combinations actually tested.
- [ ] Decide the release version, minimum Blender metadata, and Open3D recommendation.
- [ ] Review compatibility changes in masks, transform attributes, reconstruction density, triangle area, joins, and filtering.
- [ ] Document known backend limitations and GPU testing outcomes.
- [ ] Review the final PR diff and release archive before merging to master.

## Known limitations

Headless CI does not exercise GPU drawing or frame rate. Signed distances and occupancy rely on suitable closed geometry; overlapping mesh parity is not a general solid union. Open3D spatial queries use Float32. Greedy voxel meshing may introduce T-junctions. Point cloud smoothing is only available on Open3D 0.20 or newer. Some native algorithms may use substantial memory. The original addon metadata is intentionally unchanged until a release version and supported Blender range are decided.
