# pypihole

[![License](https://img.shields.io/github/license/wlad031/pypihole)](https://github.com/wlad031/pypihole/blob/master/LICENSE)
[![GitHub issues](https://img.shields.io/github/issues/wlad031/pypihole)](https://github.com/wlad031/pypihole/issues)
[![GitHub release](https://img.shields.io/github/v/release/wlad031/pypihole)](https://github.com/wlad031/pypihole/releases)

A small Python client for the Pi-hole v6 HTTP API, focused on managing DNS CNAME records.
Designed as a reusable library for homelab and automation use cases.

## Usage

Replace `tag` with the version you want to install.

```bash
pip install git+https://github.com/wlad031/pypihole.git@tag
```

### Example

```python
from pypihole import PiHoleClient, PiHoleConfig

cfg = PiHoleConfig(
    schema="http",
    host="pihole.lan",
    api_password="YOUR_PIHOLE_PASSWORD",
    session_file="/tmp/pihole-session.json",
)

client = PiHoleClient(cfg)

client.ensure_cname("app.example.com", "traefik.lan")
```

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE.md)  file for details.

