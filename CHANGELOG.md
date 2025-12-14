# Changelog

All notable changes to this project will be documented in this file.

## [0.1.0](https://github.com/wlad031/pypihole/releases/tag/v0.1.0) - 2025-03-08

### Added
- Initial release of **pypihole**
- `PiHoleClient` for interacting with Pi-hole v6 HTTP API (SID-based authentication)
- Automatic authentication and session refresh with optional session persistence to file
- CNAME management API:
  - `list_cnames()`
  - `get_cname_target()`
  - `add_cname()`
  - `delete_cname()`
  - `ensure_cname()` with strict and non-strict modes
- Typed result model for CNAME operations (`CNameResult`, `CNameAction`)
- Custom exception types for authentication and conflict handling
- Minimal, dependency-light design suitable for homelab automation

