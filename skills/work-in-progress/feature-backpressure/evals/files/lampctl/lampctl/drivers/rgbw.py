from lampctl import protocol


class Driver:
    """Turns RGB colours into the four channels of an RGBW lamp."""

    def __init__(self, link):
        self._link = link

    def request(self, frame):
        if frame[1] == protocol.COLOR:
            red, green, blue = frame[3:6]
            white = min(red, green, blue)
            frame = protocol.frame(protocol.COLOR, red - white, green - white, blue - white, white)
        return self._link.request(frame)
