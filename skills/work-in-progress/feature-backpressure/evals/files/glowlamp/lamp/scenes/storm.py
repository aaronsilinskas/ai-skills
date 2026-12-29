from lamp import tunables


def frame(t):
    """Brightness (0 to 1) and colour temperature at `t` seconds."""
    tune = tunables.load("storm")
    since_flash = t % tune["flash_gap_s"]
    flash_s = tune["flash_ms"] / 1000
    if since_flash < flash_s:
        return 1.0, tune["flash_k"]
    glow = max(0, 1 - (since_flash - flash_s) / (tune["afterglow_ms"] / 1000))
    return tune["cloud_level"] + glow * (1 - tune["cloud_level"]) / 2, tune["cloud_k"]
