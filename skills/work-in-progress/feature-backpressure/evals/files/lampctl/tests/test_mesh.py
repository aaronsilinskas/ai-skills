from lampctl.mesh import Node


def deliver(sender, receiver, now):
    for _, data in sender.outbox:
        receiver.receive(sender.address, data, now)
    sender.outbox.clear()


def test_payload_reaches_a_neighbour_that_announced_itself():
    desk, hall = Node(1), Node(2)
    hall.announce(now=0)
    deliver(hall, desk, now=0)

    assert desk.send(2, b"on", now=1)
    deliver(desk, hall, now=1)

    assert hall.inbox == [(1, b"on")]


def test_send_without_a_route_is_refused():
    assert not Node(1).send(9, b"on", now=0)
