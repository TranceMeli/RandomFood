"""Erzeugt das RF-Icon und legt eine Desktop-Verknüpfung "RF" an (nur Windows)."""

import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ICON = ROOT / "scripts" / "rf.ico"
PYTHON = ROOT / "backend" / ".venv" / "Scripts" / "python.exe"


def build_icon() -> None:
    size = 256
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((8, 8, size - 8, size - 8), radius=56, fill=(229, 57, 53, 255))  # Tomato
    try:
        font = ImageFont.truetype("arialbd.ttf", 128)
    except OSError:
        font = ImageFont.load_default()
    d.text((size / 2, size / 2), "RF", font=font, fill="white", anchor="mm")
    img.save(ICON, sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])


def build_shortcut() -> None:
    ps = f"""
$desktop = [Environment]::GetFolderPath('Desktop')
$s = (New-Object -ComObject WScript.Shell).CreateShortcut("$desktop\\RF.lnk")
$s.TargetPath = '{PYTHON}'
$s.Arguments = '"{ROOT / "scripts" / "start_app.py"}"'
$s.WorkingDirectory = '{ROOT}'
$s.IconLocation = '{ICON}'
$s.Description = 'RandomFood starten'
$s.Save()
"""
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)


if __name__ == "__main__":
    build_icon()
    build_shortcut()
    print("Verknüpfung RF auf dem Desktop angelegt.")
