from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"

STUBBED_NETWORK = """
import io, runpy, sys, types, urllib.parse, urllib.request

script, body = sys.argv[1:3]

def answer(url):
    print("REQUEST", url, file=sys.stderr)
    return io.BytesIO(body.encode())

class Response:
    def __init__(self, stream):
        self.stream = stream
    def raise_for_status(self):
        pass
    def json(self):
        import json
        return json.load(self.stream)

requests = types.ModuleType("requests")
requests.get = lambda url, params=None, **_: Response(
    answer(url + "?" + urllib.parse.urlencode(params or {})))
sys.modules["requests"] = requests
urllib.request.urlopen = lambda request, **_: answer(request.full_url)

sys.argv = [script, *sys.argv[3:]]
sys.path[0] = script.rsplit("/", 1)[0]
runpy.run_path(script, run_name="__main__")
"""
"""Runs a script with every request answered by one JSON body and its URL sent to stderr."""


def hourly(*values: float | None) -> list[dict[str, Any]]:
    """PurpleAir history rows, one per hour from midnight UTC on 2025-01-01."""
    midnight = int(datetime(2025, 1, 1, tzinfo=timezone.utc).timestamp())
    return [
        {"time_stamp": midnight + hour * 3600, "pm2.5_cf_1_corrected": value}
        for hour, value in enumerate(values)
    ]


class ScriptTestCase(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def analyze(self, data: Any) -> str:
        path = self.tmp / "history.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return self.run_python(str(SCRIPTS / "analyze_history.py"), str(path)).stdout

    def fetch(
        self, script: str, *args: str, response: Any
    ) -> tuple[Any, dict[str, list[str]]]:
        """The script's JSON output, and the query of the request it made."""
        result = self.run_python(
            "-c", STUBBED_NETWORK, str(SCRIPTS / script), json.dumps(response), *args
        )
        url = result.stderr.split("REQUEST ", 1)[1].splitlines()[0]
        return json.loads(result.stdout), parse_qs(urlsplit(url).query)

    def run_python(self, *args: str) -> subprocess.CompletedProcess[str]:
        result = subprocess.run(
            [sys.executable, "-B", *args],
            capture_output=True,
            encoding="utf-8",
            env={
                "HOME": str(self.tmp),
                "PYTHONIOENCODING": "utf-8",
                "PURPLEAIR_API_KEY": "fake",
                "OPENAQ_API_KEY": "fake",
            },
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return result


class AnalyzeHistoryTest(ScriptTestCase):
    def test_a_day_of_hourly_readings_counts_as_their_average(self) -> None:
        output = self.analyze({"sensor_index": 1, "history": hourly(*[50.0] * 23, 2.0)})

        self.assertIn("Annual mean: 48.0 µg/m³  |  Days: 1", output)
        self.assertIn("5 worst days (µg/m³): [48.0]", output)

    def test_each_day_is_averaged_on_its_own(self) -> None:
        output = self.analyze(hourly(*[10.0, 30.0] * 12, *[40.0, 60.0] * 12))

        self.assertIn("5 worst days (µg/m³): [50.0, 20.0]", output)

    def test_a_missing_reading_is_left_out_of_its_days_average(self) -> None:
        output = self.analyze(hourly(10.0, None, 30.0))

        self.assertIn("5 worst days (µg/m³): [20.0]", output)

    def test_a_day_with_no_reading_is_left_out(self) -> None:
        output = self.analyze(hourly(*[20.0] * 24, *[None] * 24))

        self.assertIn("Days: 1", output)

    def test_days_above_9_count_as_moderate(self) -> None:
        output = self.analyze(
            {
                "sensor_id": 1,
                "daily_values": {
                    "2025-01-01": 9.0,
                    "2025-01-02": 10.0,
                    "2025-01-03": 11.5,
                },
            }
        )

        self.assertIn("Good (≤9): 1d (33%)  Moderate (9–35): 2d (66%)", output)


class FetchOpenaqTest(ScriptTestCase):
    def test_days_above_9_count_as_moderate_in_the_stats(self) -> None:
        readings = [("2025-01-01", 9.0), ("2025-01-02", 10.0), ("2025-01-03", 11.5)]
        output, _ = self.fetch(
            "fetch_openaq.py",
            "history",
            "--sensor-id",
            "1",
            "--stats",
            response={
                "meta": {"found": len(readings)},
                "results": [
                    {
                        "value": value,
                        "period": {"datetimeFrom": {"local": f"{day}T00:00:00Z"}},
                    }
                    for day, value in readings
                ],
            },
        )

        self.assertEqual(output["stats"]["good_days"], 1)
        self.assertEqual(output["stats"]["moderate_days"], 2)


class FetchPurpleairTest(ScriptTestCase):
    def test_a_nearby_query_asks_for_outdoor_sensors_only(self) -> None:
        _, query = self.fetch(
            "fetch_purpleair.py",
            "--lat",
            "0",
            "--lng",
            "0",
            response={"fields": ["sensor_index"], "data": []},
        )

        self.assertEqual(query.get("location_type"), ["0"])


if __name__ == "__main__":
    unittest.main()
