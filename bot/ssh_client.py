"""SSH into a VPS and auto-discover Outline VPN management credentials."""
import io
import json
import re

import paramiko

# Paths Outline installer writes access info to (tried in order)
_ACCESS_PATHS = [
    "/opt/outline/access.txt",
    "/opt/shadowbox/access.txt",
    "/root/outline/access.txt",
    "/home/outline/access.txt",
    "/outline/access.txt",
]


def _load_pkey(key_str: str):
    """Try loading a private key from string, supporting RSA/ECDSA/Ed25519/DSS."""
    from paramiko import RSAKey, DSSKey, ECDSAKey, Ed25519Key

    for cls in (Ed25519Key, ECDSAKey, RSAKey, DSSKey):
        try:
            return cls.from_private_key(io.StringIO(key_str))
        except Exception:
            continue
    raise ValueError(
        "Could not load private key — make sure it is a valid "
        "RSA / ECDSA / Ed25519 / DSS private key."
    )


def _make_client(
    host: str,
    port: int,
    username: str,
    password: str | None,
    private_key_str: str | None,
) -> paramiko.SSHClient:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

    connect_kwargs = dict(
        hostname=host,
        port=port,
        username=username,
        timeout=20,
        look_for_keys=False,
        allow_agent=False,
    )
    if private_key_str:
        connect_kwargs["pkey"] = _load_pkey(private_key_str)
    else:
        connect_kwargs["password"] = password

    client.connect(**connect_kwargs)
    return client


def test_ssh(
    host: str,
    port: int,
    username: str,
    password: str | None = None,
    private_key_str: str | None = None,
) -> tuple[bool, str]:
    """Return (ok, error_message). Closes immediately after testing."""
    try:
        c = _make_client(host, port, username, password, private_key_str)
        c.close()
        return True, ""
    except Exception as e:
        return False, str(e)


def discover_outline(
    host: str,
    port: int,
    username: str,
    password: str | None = None,
    private_key_str: str | None = None,
) -> tuple[str, str]:
    """
    SSH in, read Outline access file, return (api_url, cert_sha256).
    Raises RuntimeError with a human-readable message on failure.
    """
    client = _make_client(host, port, username, password, private_key_str)
    try:
        content = None

        # 1) Try known paths (plain cat, then sudo cat)
        for path in _ACCESS_PATHS:
            for cmd in (f"cat {path} 2>/dev/null",
                        f"sudo cat {path} 2>/dev/null"):
                _, stdout, _ = client.exec_command(cmd)
                out = stdout.read().decode("utf-8", errors="replace").strip()
                if out:
                    content = out
                    break
            if content:
                break

        # 2) Last resort: search the whole FS for access.txt containing "apiUrl"
        if not content:
            _, stdout, _ = client.exec_command(
                "find / -maxdepth 6 -name 'access.txt' 2>/dev/null "
                "| xargs grep -l 'apiUrl' 2>/dev/null | head -1"
            )
            found_path = stdout.read().decode("utf-8", errors="replace").strip()
            if found_path:
                _, stdout2, _ = client.exec_command(
                    f"cat {found_path} 2>/dev/null || sudo cat {found_path} 2>/dev/null"
                )
                out2 = stdout2.read().decode("utf-8", errors="replace").strip()
                if out2:
                    content = out2

        if not content:
            raise RuntimeError(
                "Outline access file not found on the VPS.\n"
                "Make sure Outline VPN Server is installed.\n"
                "Install: https://getoutline.org/get-started/#step-1"
            )

        data = json.loads(content)
        api_url: str = data.get("apiUrl", "")
        cert_sha256: str = data.get("certSha256", "")

        if not api_url or not cert_sha256:
            raise RuntimeError(
                f"Could not parse Outline credentials.\nRaw content:\n{content}"
            )

        # Outline sometimes writes 127.0.0.1 — replace with actual VPS IP
        api_url = re.sub(
            r"(https?://)(?:127\.0\.0\.1|localhost)",
            rf"\g<1>{host}",
            api_url,
        )
        return api_url, cert_sha256

    finally:
        client.close()
