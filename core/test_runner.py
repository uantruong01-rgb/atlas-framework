"""
ATLAS Framework - Test Runner
Runs generated test files and collects results.
"""
import subprocess
import sys
import time
from pathlib import Path
from datetime import datetime
from typing import Callable, Optional
from loguru import logger

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import config


class TestResult:
    def __init__(self, test_id: str, file_path: Path):
        self.test_id    = test_id
        self.file_path  = file_path
        self.status     = "pending"   # pending | running | passed | failed | error
        self.output     = ""
        self.duration   = 0.0
        self.started_at = None
        self.ended_at   = None
        self.screenshots: list[Path] = []

    @property
    def passed(self) -> bool:
        return self.status == "passed"

    def to_dict(self) -> dict:
        return {
            "test_id":    self.test_id,
            "file":       self.file_path.name,
            "status":     self.status,
            "duration":   round(self.duration, 1),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "output":     self.output[-3000:],  # limit to 3000 chars
        }


class TestRunner:
    """Runs test files and collects results."""

    def __init__(self):
        self.generated_dir = config.projects_dir / "generated"
        self.generated_dir.mkdir(parents=True, exist_ok=True)

    def list_tests(self) -> list[dict]:
        """List all saved test files."""
        tests = []
        for f in sorted(self.generated_dir.glob("test_*.py")):
            tests.append({
                "test_id":  f.stem.replace("test_", "").upper(),
                "filename": f.name,
                "path":     str(f),
                "size":     f.stat().st_size,
                "modified": datetime.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m-%d %H:%M"),
            })
        return tests

    def get_test_code(self, filename: str) -> str:
        """Read the code of a test file."""
        path = self.generated_dir / filename
        if path.exists():
            return path.read_text(encoding="utf-8")
        return ""

    def delete_test(self, filename: str) -> bool:
        """Delete a test file."""
        path = self.generated_dir / filename
        if path.exists():
            path.unlink()
            return True
        return False

    def run_test(
        self,
        filename: str,
        on_output: Optional[Callable[[str], None]] = None,
        timeout: int = 300,
    ) -> TestResult:
        """
        Run a single test file and return a TestResult.
        on_output: callback that receives each output line in real time.
        """
        path = self.generated_dir / filename
        test_id = path.stem.replace("test_", "").upper()
        result = TestResult(test_id, path)

        if not path.exists():
            result.status = "error"
            result.output = f"File not found: {path}"
            return result

        # Clear old screenshots before running
        self._clear_screenshots()

        result.status     = "running"
        result.started_at = datetime.now()
        start_time        = time.time()

        logger.info(f"Running test: {filename}")

        try:
            proc = subprocess.Popen(
                [sys.executable, str(path)],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                cwd=str(config.projects_dir.parent),
                bufsize=1,
            )

            output_lines = []
            for line in proc.stdout:
                line = line.rstrip()
                output_lines.append(line)
                if on_output:
                    on_output(line)

            proc.wait(timeout=timeout)
            result.output   = "\n".join(output_lines)
            result.duration = time.time() - start_time
            result.ended_at = datetime.now()

            if proc.returncode == 0:
                result.status = "passed"
                logger.success(f"✅ {test_id} PASSED ({result.duration:.1f}s)")
            else:
                result.status = "failed"
                logger.error(f"❌ {test_id} FAILED ({result.duration:.1f}s)")

        except subprocess.TimeoutExpired:
            proc.kill()
            result.status   = "error"
            result.output   = "⏰ Test timeout (5 minutes)"
            result.duration = time.time() - start_time
            result.ended_at = datetime.now()

        except Exception as e:
            result.status   = "error"
            result.output   = str(e)
            result.duration = time.time() - start_time
            result.ended_at = datetime.now()

        # Collect screenshots after run
        result.screenshots = sorted(
            config.screenshots_dir.glob("*.png"),
            key=lambda x: x.stat().st_mtime,
        )

        return result

    def run_multiple(
        self,
        filenames: list[str],
        on_result: Optional[Callable[[TestResult], None]] = None,
        timeout: int = 300,
    ) -> list[TestResult]:
        """Run multiple tests sequentially."""
        results = []
        for filename in filenames:
            result = self.run_test(filename, timeout=timeout)
            results.append(result)
            if on_result:
                on_result(result)
        return results

    def _clear_screenshots(self):
        """Delete old screenshot files."""
        for f in config.screenshots_dir.glob("*.png"):
            try:
                f.unlink()
            except Exception:
                pass
