import time

from filekit.transport import send


def run(archive, retries=3):
    for attempt in range(retries):
        try:
            send(archive)
            return 0
        except ConnectionError:
            time.sleep(2**attempt)
    print("upload failed")
    return 1
