Triangle Mesh Bounding Ellipsoid
================================

Computes the native minimum-volume oriented bounding ellipsoid using
Khachiyan's algorithm. Requires a build with
get_oriented_bounding_ellipsoid (0.20 or newer). Robust permits native
point perturbation for degenerate inputs; fewer than four vertices
are rejected.

Center, Radii (semi-axis lengths), Matrix (rigid local-to-world frame)
and Volume describe the analytical ellipsoid. Ellipsoid is a triangulated
sphere transformed to that frame and radii, with adjustable Resolution;
the tessellated representation is only an approximation of the boundary.
The source is unchanged.
