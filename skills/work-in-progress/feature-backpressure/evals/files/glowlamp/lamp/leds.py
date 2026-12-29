def show(level, kelvin):
    with open("/dev/lamp0", "w") as device:
        device.write(f"{level:.3f} {kelvin}\n")
