"""Spawns the Antigen engine fat jar in HTTP mode and reads its loopback port banner.

The jar and ``java`` are resolved via env with a sibling-repo default for cross-repo development;
a published package would instead fetch the pinned engine binary on first run (architecture §3).
The plugin owns the single engine process for the whole pytest run (spawn in ``pytest_configure``,
kill in ``pytest_unconfigure``).
"""

import os
import re
import subprocess
import sys
import threading
from pathlib import Path
from typing import Optional

_PORT_BANNER = re.compile(rb"ANTIGEN_PORT=(\d+)")


def default_jar_path(rootdir: Path) -> Path:
    override = os.environ.get("ANTIGEN_ENGINE_JAR")
    if override:
        return Path(override)
    return (
        rootdir
        / ".."
        / "antigen"
        / "antigen-engine"
        / "build"
        / "libs"
        / "antigen-engine-1.0.0-SNAPSHOT-all.jar"
    ).resolve()


class EngineProcess:
    def __init__(self, rootdir: Path, jar_path: Optional[Path] = None) -> None:
        self._rootdir = rootdir
        self._jar_path = (jar_path or default_jar_path(rootdir)).resolve()
        self._java_bin = os.environ.get("ANTIGEN_JAVA", "java")
        self._proc: Optional[subprocess.Popen] = None
        self.port: int = 0

    def start(self, timeout_s: float = 30.0) -> int:
        if not self._jar_path.exists():
            raise FileNotFoundError(
                f"[Antigen] engine jar not found at {self._jar_path}. "
                f"Build it (./gradlew :antigen-engine:shadowJar) or set ANTIGEN_ENGINE_JAR."
            )

        print(f"[Antigen] spawning engine: {self._java_bin} -jar {self._jar_path} http", file=sys.stderr)
        self._proc = subprocess.Popen(
            [self._java_bin, "-jar", str(self._jar_path), "http"],
            cwd=str(self._rootdir),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        # The port banner is the one line the engine writes to stdout; pump stderr to ours.
        threading.Thread(target=self._pump_stderr, daemon=True).start()

        port = self._read_port(timeout_s)
        self.port = port
        print(f"[Antigen] engine listening on port {port}", file=sys.stderr)
        return port

    def _read_port(self, timeout_s: float) -> int:
        result: dict = {}

        def reader() -> None:
            assert self._proc and self._proc.stdout
            for line in self._proc.stdout:
                match = _PORT_BANNER.search(line)
                if match:
                    result["port"] = int(match.group(1))
                    return

        thread = threading.Thread(target=reader, daemon=True)
        thread.start()
        thread.join(timeout_s)
        if "port" not in result:
            self.stop()
            raise TimeoutError("[Antigen] timed out waiting for engine ANTIGEN_PORT banner")
        return result["port"]

    def _pump_stderr(self) -> None:
        if not self._proc or not self._proc.stderr:
            return
        for line in self._proc.stderr:
            sys.stderr.buffer.write(line)
            sys.stderr.flush()

    @property
    def pid(self) -> Optional[int]:
        return self._proc.pid if self._proc else None

    def stop(self) -> None:
        if not self._proc:
            return
        pid = self._proc.pid
        try:
            if sys.platform == "win32":
                # Popen.terminate() is unreliable against the JVM on Windows; kill the process
                # tree by pid (documented adapter gotcha). /T also reaps any child it spawned.
                subprocess.run(
                    ["taskkill", "/PID", str(pid), "/T", "/F"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    check=False,
                )
            else:
                self._proc.terminate()
                try:
                    self._proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self._proc.kill()
        except Exception:
            pass
        finally:
            self._proc = None
