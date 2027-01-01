//! CPU acceleration sidecar, deliberately separate from pinned incumbent geometry.rs.
#[path="geometry_cpu_base.rs"] mod geometry;
#[path="geometry_guest.rs"] mod geometry_guest;
