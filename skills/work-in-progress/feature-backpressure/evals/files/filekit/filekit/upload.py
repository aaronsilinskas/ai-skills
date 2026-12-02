import time

RETRIES = 3


def send(archive):
    raise ConnectionError("no server configured")


def run(archive):
    for attempt in range(RETRIES):
        try:
            send(archive)
            return 0
        except ConnectionError:
            time.sleep(2 ** attempt)
    print("upload failed")
    return 1
