# Experimental Blender compatibility

The established release gate remains Blender 4.5.10 on Linux with Open3D 0.19.0 and 0.20.0. A separate experimental workflow tests Blender 5.0.1 (both Open3D versions), 5.2.1 LTS and 5.3.0 (Open3D 0.20 only). The latter use a newer bundled Python; the native Open3D 0.20 wheel supports Python 3.13.

All combinations use the same pinned Sverchok commit as the main suite and run registration, geometry regression, addon disable/enable and save/reopen checks. A failure may originate in the pinned Sverchok dependency rather than Open3D; inspect the logs before changing addon code. GPU viewport appearance and Windows/macOS remain outside this headless matrix.

The experimental workflow runs only on its dedicated branch or manual dispatch. Successful results are required before advertising any new supported combination. The minimum Blender metadata has not been changed.
