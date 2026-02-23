"""
Tests for Dockerfile configuration.

Ensures the Dockerfile uses ENTRYPOINT (not CMD) so that
docker-compose run arguments (e.g. --stdin) are appended
to the Python command instead of replacing it entirely.
"""
import re
from pathlib import Path

import pytest


DOCKERFILE_PATH = Path(__file__).resolve().parent.parent.parent / "Dockerfile"


class TestDockerfileEntrypoint:
    """Verify Dockerfile uses ENTRYPOINT for correct argument passing."""

    def test_dockerfile_exists(self):
        assert DOCKERFILE_PATH.is_file(), "Dockerfile not found at project root"

    def test_uses_entrypoint_not_cmd(self):
        """ENTRYPOINT allows `docker-compose run <service> --stdin` to work.

        If CMD is used instead, extra arguments replace the entire command,
        causing 'executable file not found' errors.
        """
        content = DOCKERFILE_PATH.read_text()

        # Should have ENTRYPOINT with the python command
        assert re.search(
            r'^\s*ENTRYPOINT\s+\[.*"python".*"socialosintagent\.main".*\]',
            content,
            re.MULTILINE,
        ), "Dockerfile must use ENTRYPOINT (not CMD) for the main application command"

        # Should NOT have CMD with the python command (CMD for default args is ok)
        has_cmd_with_python = re.search(
            r'^\s*CMD\s+\[.*"python".*"socialosintagent\.main".*\]',
            content,
            re.MULTILINE,
        )
        assert not has_cmd_with_python, (
            "Dockerfile should not use CMD for the main application command; "
            "use ENTRYPOINT so that docker-compose run arguments are appended"
        )
