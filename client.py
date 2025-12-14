import json
import os
import urllib.parse
from typing import Dict, List, Optional

import requests

from .config import PiHoleConfig
from .logger import Logger
from .errors import PiHoleAuthError, PiHoleConflictError
from .models import CNameResult, CNameAction


class PiHoleClient:
    """
    Client for interacting with the Pi-hole HTTP API (v6 SID-based authentication).

    Responsibilities:
    - Authenticate and maintain a persistent session (SID)
    - Read/write session state to disk
    - Manage DNS CNAME records
    - Provide a clean, reusable library interface (no Flask dependency)

    This client is stateful and re-authenticates automatically when the session expires.
    """

    PIHOLE_SID_HEADER = "X-FTL-SID"

    def __init__(
        self,
        cfg: PiHoleConfig,
        session: Optional[requests.Session] = None,
        logger: Optional[Logger] = None,
    ):
        """
        Initialize a PiHoleClient.

        Args:
            cfg: PiHoleConfig containing connection and auth details.
            session: Optional requests.Session to reuse HTTP connections.
            logger: Optional logger implementing .info().
        """
        self.cfg = cfg
        self.http = session or requests.Session()
        self.logger = logger
        self._session_data = self._read_session()

        if self._session_data is None:
            self._log("Pi-Hole: session missing/invalid, authenticating...")
            self._session_data = self._authenticate()
            self._write_session(self._session_data)
        else:
            self._ensure_sid()

    def _log(self, msg: str):
        """
        Log a message if a logger is configured.
        """
        if self.logger:
            self.logger.info(msg)

    def _base(self) -> str:
        """
        Return the base URL of the Pi-hole API.
        """
        return self.cfg.base_url

    def _read_session(self) -> Optional[Dict]:
        """
        Load the stored session file from disk.

        Returns:
            Session JSON dict if valid, otherwise None.
        """
        if not os.path.exists(self.cfg.session_file):
            return None
        try:
            with open(self.cfg.session_file, "r") as f:
                data = json.load(f)
            sid = data.get("session", {}).get("sid")
            if not sid:
                return None
            return data
        except Exception:
            return None

    def _write_session(self, data: Dict) -> None:
        """
        Persist session data to disk.

        Args:
            data: Session JSON returned by Pi-hole auth endpoint.
        """
        with open(self.cfg.session_file, "w") as f:
            json.dump(data, f)

    def _authenticate(self) -> Dict:
        """
        Authenticate with Pi-hole and obtain a new session.

        Returns:
            Session JSON dict.

        Raises:
            PiHoleAuthError: If authentication fails with 401.
            requests.HTTPError: For other HTTP errors.
        """
        r = self.http.post(
            f"{self._base()}/api/auth",
            json={"password": self.cfg.api_password},
            timeout=self.cfg.timeout_seconds,
        )
        if r.status_code == 401:
            raise PiHoleAuthError("Pi-Hole authentication failed (401).")
        r.raise_for_status()
        self._log("Pi-Hole: authenticated")
        return r.json()

    def _sid_expired(self, sid: Optional[str]) -> bool:
        """
        Check whether the given session ID is expired or invalid.

        Args:
            sid: Session ID string.

        Returns:
            True if authentication is required, False otherwise.
        """
        if not sid:
            return True
        r = self.http.get(
            f"{self._base()}/api/auth",
            headers={self.PIHOLE_SID_HEADER: sid},
            timeout=self.cfg.timeout_seconds,
        )
        if r.status_code == 401:
            return True
        r.raise_for_status()
        return False

    def _ensure_sid(self) -> str:
        """
        Ensure a valid session ID exists, re-authenticating if necessary.

        Returns:
            Valid session ID string.
        """
        sid = (self._session_data or {}).get("session", {}).get("sid")
        if self._sid_expired(sid):
            self._log("Pi-Hole: session expired, re-authenticating...")
            self._session_data = self._authenticate()
            self._write_session(self._session_data)
            sid = self._session_data["session"]["sid"]
        return sid

    def _authed_headers(self) -> Dict[str, str]:
        """
        Return HTTP headers containing the authenticated SID.
        """
        sid = self._ensure_sid()
        return {self.PIHOLE_SID_HEADER: sid}

    def list_cnames(self) -> List[Dict[str, str]]:
        """
        Retrieve all configured CNAME records from Pi-hole.

        Returns:
            List of dicts with keys: 'domain', 'target'.
        """
        r = self.http.get(
            f"{self._base()}/api/config/dns/cnameRecords",
            headers=self._authed_headers(),
            timeout=self.cfg.timeout_seconds,
        )
        r.raise_for_status()
        raw = r.json()["config"]["dns"]["cnameRecords"]
        out = []
        for item in raw:
            domain, target = item.split(",", 1)
            out.append({"domain": domain, "target": target})
        return out

    def get_cname_target(self, domain: str) -> Optional[str]:
        """
        Get the target of a CNAME record by domain.

        Args:
            domain: CNAME domain to look up.

        Returns:
            Target hostname if found, otherwise None.
        """
        for d in self.list_cnames():
            if d["domain"] == domain:
                return d["target"]
        return None

    def add_cname(self, domain: str, target: str) -> None:
        """
        Add a new CNAME record.

        Args:
            domain: CNAME domain.
            target: Target hostname.
        """
        element = urllib.parse.quote("dns/cnameRecords")
        value = urllib.parse.quote(f"{domain},{target}")
        r = self.http.put(
            f"{self._base()}/api/config/{element}/{value}",
            headers=self._authed_headers(),
            timeout=self.cfg.timeout_seconds,
        )
        r.raise_for_status()
        self._log(f"Pi-Hole: added CNAME {domain} -> {target}")

    def delete_cname(self, domain: str, target: str) -> None:
        """
        Delete an existing CNAME record.

        Args:
            domain: CNAME domain.
            target: Target hostname.
        """
        element = urllib.parse.quote("dns/cnameRecords")
        value = urllib.parse.quote(f"{domain},{target}")
        r = self.http.delete(
            f"{self._base()}/api/config/{element}/{value}",
            headers=self._authed_headers(),
            timeout=self.cfg.timeout_seconds,
        )
        r.raise_for_status()
        self._log(f"Pi-Hole: deleted CNAME {domain} -> {target}")

    def ensure_cname(
        self, domain: str, target: str, strict: bool = False
    ) -> CNameResult:
        """
        Ensure that a CNAME exists with the desired target.

        Behavior:
        - If the CNAME does not exist → create it.
        - If it exists with the same target → no-op.
        - If it exists with a different target → update it (unless strict=True).

        Args:
            domain: CNAME domain.
            target: Desired target hostname.
            strict: If True, raise on target mismatch instead of updating.

        Returns:
            CNameResult describing the performed action.

        Raises:
            PiHoleConflictError: If strict=True and the existing target differs.
        """
        current = self.get_cname_target(domain)

        if current is None:
            self.add_cname(domain, target)
            return CNameResult(
                action=CNameAction.ADDED,
                domain=domain,
                target=target,
            )

        if current == target:
            return CNameResult(
                action=CNameAction.NOOP,
                domain=domain,
                target=target,
                previous_target=current,
            )

        if strict:
            raise PiHoleConflictError(
                f"{domain} exists with target {current}, requested {target}"
            )

        self.delete_cname(domain, current)
        self.add_cname(domain, target)
        return CNameResult(
            action=CNameAction.UPDATED,
            domain=domain,
            target=target,
            previous_target=current,
        )
