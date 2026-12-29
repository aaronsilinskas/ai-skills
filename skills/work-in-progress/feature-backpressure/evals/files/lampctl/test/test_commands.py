import pytest

from lampctl.commands import COMMANDS
from lampctl.cli import build_parser


class FakeTransport:
    def __init__(self):
        self.sent = []

    def request(self, frame):
        self.sent.append(frame)
        return b""


@pytest.mark.parametrize(
    "line",
    [
        "desk on",
        "desk off",
        "desk color 1 1 1",
        "desk schedule 1 1",
        "desk scene 1",
        "desk alarm 1 1",
        "desk fade 1 1",
        "desk strobe 1",
        "desk timer 1",
        "desk group 1",
        "desk rename den",
        "desk calibrate 1 1 1",
    ],
)
def test_command_sends_one_frame(line):
    args = build_parser().parse_args(line.split())
    transport = FakeTransport()
    COMMANDS[args.command].run(args, transport)
    assert len(transport.sent) == 1
