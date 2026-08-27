"""Fetch and print classified AI-provider requests from the VPS access logs."""

import argparse
from datetime import date, datetime, timezone
import os
import re
import shlex
import sys
from dataclasses import dataclass

import paramiko
from dotenv import load_dotenv

from .bot_definitions import BOT_DEFINITIONS, classify_user_agent
from .database import ObservationDatabase
from .network_verification import NetworkVerifier, VERIFICATION_UNAVAILABLE


load_dotenv()

REMOTE_LOG_PATH = "/var/log/nginx/access.log"
REMOTE_LOG_GLOB = f"{REMOTE_LOG_PATH}*"
FILE_MARKER = "__SITE2AI_INSPECTED_LOG_FILE__"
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


def is_compressed_log(path: str) -> bool:
    return path.endswith(".gz")


def build_fetch_command() -> str:
    markers = " ".join(
        f"-F -e {shlex.quote(definition.name)}" for definition in BOT_DEFINITIONS
    )
    return (
        f"for log_file in {REMOTE_LOG_GLOB}; do "
        f"if [ -f \"$log_file\" ]; then "
        f"printf '%s\\n' {shlex.quote(FILE_MARKER)}; "
        f"case \"$log_file\" in *.gz) zgrep {markers} \"$log_file\" || true ;; "
        f"*) grep {markers} \"$log_file\" || true ;; esac; "
        f"fi; done"
    )


def fetch_matching_lines(client: paramiko.SSHClient) -> tuple[str, int]:
    _, stdout, stderr = client.exec_command(build_fetch_command())
    error = stderr.read().decode("utf-8", errors="replace").strip()
    if error:
        raise RuntimeError(f"Remote log command failed: {error}")
    output_lines = stdout.read().decode("utf-8", errors="replace").splitlines()
    inspected_files = sum(line == FILE_MARKER for line in output_lines)
    log_lines = [line for line in output_lines if line != FILE_MARKER]
    return "\n".join(log_lines), inspected_files


def parse_since(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("expected date in YYYY-MM-DD format") from error


def parse_log_timestamp(timestamp: str) -> datetime:
    return datetime.strptime(timestamp, "%d/%b/%Y:%H:%M:%S %z")


def is_on_or_after(request: LogRequest, since: date | None) -> bool:
    return since is None or parse_log_timestamp(request.timestamp).astimezone(
        timezone.utc
    ).date() >= since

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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--since",
        type=parse_since,
        help="only import observations on or after this UTC date (YYYY-MM-DD)",
    )
    arguments = parser.parse_args(argv)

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
            lines, inspected_files = fetch_matching_lines(client)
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
        and is_on_or_after(request, arguments.since)
    ]
    print_results(requests)
    database = ObservationDatabase()
    new_observations = sum(database.insert(request) for request in requests)
    print(f"Parsed: {len(requests)}")
    print(f"New observations stored: {new_observations}")
    print(f"Already present: {len(requests) - new_observations}")
    print(f"Nginx log files inspected: {inspected_files}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())