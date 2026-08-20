"""Fetch and print classified AI-provider requests from the VPS access log."""

import os
import re
import shlex
import sys
from dataclasses import dataclass

import paramiko
from dotenv import load_dotenv

from .bot_definitions import BOT_DEFINITIONS, classify_user_agent
from .network_verification import NetworkVerifier, VERIFICATION_UNAVAILABLE


load_dotenv()

REMOTE_LOG_PATH = "/var/log/nginx/access.log"
LOG_LINE_PATTERN = re.compile(
    r'^(?P<ip>\S+)\s+\S+\s+\S+\s+\[(?P<timestamp>[^]]+)\]\s+'
    r'"(?P<method>\S+)\s+(?P<path>\S+)\s+[^\"]+"\s+'
    r'(?P<status>\d{3})\s+\S+\s+"[^\"]*"\s+"(?P<user_agent>[^\"]*)"'
)


@dataclass(frozen=True)
class LogRequest:
    timestamp: str
    ip: str
    method: str
    path: str
    status: str
    user_agent: str
    provider: str
    bot_name: str
    category: str
    verification: str


def parse_log_line(line: str, verifier: NetworkVerifier | None = None) -> LogRequest | None:
    match = LOG_LINE_PATTERN.match(line.strip())
    if not match:
        return None

    fields = match.groupdict()
    definition = classify_user_agent(fields["user_agent"])
    if definition is None:
        return None

    return LogRequest(
        timestamp=fields["timestamp"],
        ip=fields["ip"],
        method=fields["method"],
        path=fields["path"],
        status=fields["status"],
        user_agent=fields["user_agent"],
        provider=definition.provider,
        bot_name=definition.name,
        category=definition.category,
        verification=(
            verifier.verify(definition.provider, definition.name, fields["ip"]).status
            if verifier is not None
            else VERIFICATION_UNAVAILABLE
        ),
    )


def get_configuration() -> tuple[str, str, str, str]:
    values = {
        name: os.environ.get(name, "").strip()
        for name in (
            "SITE2AI_SSH_HOST",
            "SITE2AI_SSH_USER",
            "SITE2AI_SSH_KEY",
            "SITE2AI_SSH_PASSPHRASE",
        )
    }
    missing = [name for name, value in values.items() if not value]
    if missing:
        raise RuntimeError("Missing environment variable(s): " + ", ".join(missing))
    return (
        values["SITE2AI_SSH_HOST"],
        values["SITE2AI_SSH_USER"],
        values["SITE2AI_SSH_KEY"],
        values["SITE2AI_SSH_PASSPHRASE"],
    )


def fetch_matching_lines(client: paramiko.SSHClient) -> str:
    command = "grep " + " ".join(
        f"-F -e {shlex.quote(definition.name)}" for definition in BOT_DEFINITIONS
    ) + f" {shlex.quote(REMOTE_LOG_PATH)} || true"
    _, stdout, stderr = client.exec_command(command)
    error = stderr.read().decode("utf-8", errors="replace").strip()
    if error:
        raise RuntimeError(f"Remote log command failed: {error}")
    return stdout.read().decode("utf-8", errors="replace")

def print_results(requests: list[LogRequest]) -> None:
    if not requests:
        print("No relevant configured AI-provider requests found.")
        return

    for request in requests:
        print(
            f"{request.timestamp} | {request.ip} | {request.method} {request.path} | "
            f"status={request.status} | {request.provider} / {request.bot_name} "
            f"({request.category}) | verification={request.verification} | "
            f"UA={request.user_agent}"
        )


def main() -> int:
    try:
        host, username, key_path, passphrase = get_configuration()
        client = paramiko.SSHClient()
        client.load_system_host_keys()
        client.connect(
            hostname=host,
            username=username,
            key_filename=os.path.expanduser(key_path),
            passphrase=passphrase,
            timeout=15,
            look_for_keys=False,
            allow_agent=False,
        )
        try:
            lines = fetch_matching_lines(client)
        finally:
            client.close()
    except (OSError, paramiko.SSHException, RuntimeError) as error:
        print(f"Unable to fetch access log: {error}", file=sys.stderr)
        return 1

    verifier = NetworkVerifier()
    requests = [
        request
        for line in lines.splitlines()
        if (request := parse_log_line(line, verifier))
    ]
    print_results(requests)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())