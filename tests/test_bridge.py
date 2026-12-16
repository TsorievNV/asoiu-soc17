import subprocess


def check(path):
    commands = "0\n" * 45 + "1\n" + "0\n" * 4 + "-1\n"
    result = subprocess.run(
        ["vvp", path, "+fw=fw/pet.hex"], input=commands, text=True,
        capture_output=True, timeout=10, check=True,
    )
    frames = [row.split() for row in result.stdout.splitlines() if row.startswith("FRAME ")]
    if len(frames) != 50 or frames[44][2] != "00070707" or frames[-1][2] != "00070708":
        raise RuntimeError(f"Unexpected simulator frames: {frames[-6:]}")
    print("PASS host bridge: 50 frames; feed: 00070707 -> 00070708")
