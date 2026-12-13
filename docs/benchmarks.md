# Performance benchmarks

The four standalone benchmark scripts are maintained together with the integration branch.

| Script | Scope | Result artifact |
| --- | --- | --- |
| tests/benchmark_spatial.py | Blender BVHTree vs Open3D distance and first-hit rays; thread scaling | spatial-benchmark |
| tests/benchmark_point_cloud_kdtree.py | SciPy cKDTree vs Open3D exact KNN | point-cloud-kdtree-benchmark |
| tests/benchmark_point_cloud_viewers.py | Point cloud CPU preview and native object updates | point-cloud-viewer-benchmark |
| tests/benchmark_mesh_viewers.py | Indexed mesh preview and native object updates | mesh-viewer-benchmark |

The branch benchmark/consolidated-suite runs all four scripts after the smoke suite. Individual benchmark branch names select one script. Benchmarks use Open3D 0.19.0 on the pinned Blender 4.5.10 Linux runner; smoke tests also exercise Open3D 0.20.0. JSON artifacts are uploaded separately. The timing scripts are intentionally not run on ordinary feature pushes. The smoke suite has additional numerical comparisons and microbenchmarks.

Times are CPU-side, hardware- and workload-dependent; no GPU frame-rate or upload measurements. Compare the same workload and configuration. Do not combine independent speedup ratios into an addon-wide performance estimate.

## Previous validated runs

- [Spatial and thread scaling](https://github.com/vicdoval/sverchok-open3d/actions/runs/48262892917)
- [Point cloud viewers](https://github.com/vicdoval/sverchok-open3d/actions/runs/48488321881)
- [KDTree](https://github.com/vicdoval/sverchok-open3d/actions/runs/48970425765)
- [Mesh viewers, before packed edge optimization](https://github.com/vicdoval/sverchok-open3d/actions/runs/49028417197)

The consolidated run measures the current integrated implementations, so the results supersede the corresponding previous measurements for that runner and configuration.
