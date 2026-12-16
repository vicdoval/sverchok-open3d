SVERCHOK OPEN3D
===============

This is an addon for [Blender][1], that extends [Sverchok][2]
addon. Bringing functionalities from the [Open 3d][7] library.

**Development preview:** the expanded addon has passed headless tests on Linux with Blender 4.5.10 LTS and 5.0.1 (Open3D 0.19.0 and 0.20.0), plus Blender 5.2.1 LTS and 5.3.0 (Open3D 0.20.0). See the [tested combinations](docs/blender_compatibility.md). Point Cloud Smooth requires 0.20. GPU viewport behaviour, other platforms and untested combinations still require validation. Save work before experimenting with large native geometry operations.

[Node documentation](docs/main.rst) · [Examples](docs/open3d_examples.md) · [Release validation checklist](docs/release_validation.md)

Features
--------

The expanded addon contains 92 registered nodes, with native Open3D geometry sockets, reusable raycasting scenes and point cloud spatial indices, and sparse voxel grids.

| Area | Nodes |
| --- | ---: |
| Utilities | 3 |
| Voxel Grid | 8 |
| Point Cloud | 29 |
| Triangle Mesh | 52 |

See the [node menu guide](docs/node_menu.md) for the Point Cloud and Triangle Mesh submenus.

### Main workflows

- Point cloud processing: sampling, filtering, local PCA, density, FPFH, matching, ICP and global registration.
- Triangle meshes: reconstruction, topology operations, surface sections, booleans, ray intersections, thickness and visibility.
- Spatial fields: reuse a Raycasting Scene for distance, occupancy, closest points and Sverchok scalar/vector fields.
- Voxel grids: surface and solid voxelization, sparse boolean operations, morphology and surface extraction.
- Blender integration: direct point cloud and triangle mesh viewport previews, native object viewers, native point cloud import.

See the [documentation index](docs/main.rst) for node-specific inputs, outputs and limitations.

Installation
------------

* Download and Install [Sverchok][2]
* Download the addon ZIP from the branch or release you intend to test. The [master archive][4] is the original release until the integration branch is merged.
* In Blender, go to User Preferences > Addons > install from file > choose
  zip-archive > activate flag beside Sverchok-Open3d.
* In the addon options, check the installed Open3D version or use "Install with Pip". Open3D 0.20 is required for native point cloud smoothing and Triangle Mesh Ambient Occlusion.
* Save preferences, if you want to enable the addon permanently.

Sverchok Addon Template
-----------------------
The other purpose of this add-on is to serve as template to create external Sverchok Add-ons.
Using this repository as template you will have:
* Your own sockets
* Separators in the Add menu
* Sub menus in the added menus
* Link to your own node documentation from Blender UI
* Examples added to the Sverchok Examples menu
* Update your addon from Blender UI

If there is something you don0nt understand in the code please open a issue so I can add more documentation to the code

LICENSE: GPL-3.

[1]: http://blender.org
[2]: https://github.com/nortikin/sverchok
[4]: https://github.com/vicdoval/sverchok-open3d/archive/master.zip
[6]: https://github.com/nortikin/sverchok/wiki/Dependencies
[7]: http://www.open3d.org/