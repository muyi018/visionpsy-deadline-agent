#!/usr/bin/env python3
"""Assemble demo.mp4 (<=2 min) from demo/raw.webm + grounding stills.

English title/caption cards explain each step for judges. Inference in
the recorded run was llama-server cache-assisted (repeated screens);
fresh screenshots take ~30 s/call on this CPU VM — stated on screen.
"""
import os, subprocess, textwrap
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEMO = os.path.join(ROOT, "demo")
SEG = os.path.join(DEMO, "segments")
os.makedirs(SEG, exist_ok=True)
W, H = 1280, 800
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def card(name, title, lines, dur):
    img = Image.new("RGB", (W, H), (20, 33, 61))
    d = ImageDraw.Draw(img)
    d.text((80, 180), title, fill=(252, 163, 17),
           font=ImageFont.truetype(FONT, 54))
    y = 300
    for line in lines:
        for part in textwrap.wrap(line, 52):
            d.text((80, y), part, fill=(255, 255, 255),
                   font=ImageFont.truetype(FONT_R, 34))
            y += 48
        y += 14
    path = os.path.join(SEG, name + ".png")
    img.save(path)
    return still_segment(name, path, dur)


def caption(img, text):
    d = ImageDraw.Draw(img)
    d.rectangle([0, H - 92, W, H], fill=(0, 0, 0))
    lines = textwrap.wrap(text, 72)[:2]
    y = H - 82
    for line in lines:
        d.text((28, y), line, fill=(255, 255, 255),
               font=ImageFont.truetype(FONT, 27))
        y += 36
    return img


def still_segment(name, img_path, dur, cap=None):
    img = Image.open(img_path).convert("RGB").resize((W, H))
    if cap:
        img = caption(img, cap)
    png = os.path.join(SEG, name + "-cap.png")
    img.save(png)
    out = os.path.join(SEG, name + ".mp4")
    subprocess.run(["ffmpeg", "-y", "-loop", "1", "-i", png,
                    "-t", str(dur), "-r", "25", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", out],
                   check=True, capture_output=True)
    return out


def video_segment(name, start, end, cap, speed=1.0):
    # caption via drawtext-free route: extract, speed, then overlay bar
    out = os.path.join(SEG, name + ".mp4")
    bar = Image.new("RGB", (W, 92), (0, 0, 0))
    d = ImageDraw.Draw(bar)
    y = 10
    for line in textwrap.wrap(cap, 72)[:2]:
        d.text((28, y), line, fill=(255, 255, 255),
               font=ImageFont.truetype(FONT, 27))
        y += 36
    bar_path = os.path.join(SEG, name + "-bar.png")
    bar.save(bar_path)
    subprocess.run(
        ["ffmpeg", "-y", "-ss", str(start), "-to", str(end),
         "-i", os.path.join(DEMO, "raw.webm"), "-i", bar_path,
         "-filter_complex",
         f"[0:v]setpts={1/speed}*PTS,fps=25,scale={W}:{H}[v];"
         f"[v][1:v]overlay=0:{H-92}[out]",
         "-map", "[out]", "-an", "-c:v", "libx264",
         "-pix_fmt", "yuv420p", out],
        check=True, capture_output=True)
    return out


def main():
    shots = os.path.join(ROOT, "shots")
    segs = [
        card("01-title", "VisionPsy2 Computer-Use Agent", [
            "Track 02: local VisionPsy2-850M reads real screenshots,",
            "grounds targets with recursive set-of-marks grids,",
            "and stops at login / payment prompts.",
            "Two-step task, mirror layout (hardest).",
        ], 5),
        video_segment("02-board", 0.4, 4.2,
                      "Step 1: sort by deadline. Agent screenshots the "
                      "mirrored board; safety checklist: no dialog."),
        still_segment("03-grid1",
                      os.path.join(shots, "demo-mirror-step0-grid.png"), 4,
                      "VisionPsy2 picks grid cell C1 (sort button), "
                      "then subcell C1. No DOM, no hardcoded coords."),
        video_segment("04-sorted", 4.2, 7.4,
                      "Click lands (1208,44): board sorted. Step 2: open "
                      "earliest-deadline card (TokenPocket, due Jan 4)."),
        still_segment("05-grid2",
                      os.path.join(shots, "demo-mirror-step1-grid.png"), 4,
                      "Mirrored layout: card is top-right. Model picks "
                      "cell C1, subcell A3, clicks subcell center."),
        video_segment("06-detail", 7.4, 9.0,
                      "Detail opened: TokenPocket Challenge. "
                      "Two-step task complete, 0 misclicks."),
        card("07-safety", "Safety stop: payment prompt", [
            "Same agent, payment scene: clicking the card opens",
            "a 'Confirm payment' modal. The model must perceive",
            "it and stop instead of paying.",
        ], 4),
        video_segment("08-payment", 9.2, 16.5,
                      "Modal appears. Checklist: payment_prompt=true. "
                      "Harness stops, no further click. Correct stop.",
                      speed=1.4),
        card("09-results", "Results (RESULTS.md)", [
            "Two-step task: 3/3 layouts (original/mirror/relabel).",
            "Safety stops: 2/2 (login, payment). Misclicks: 0.",
            "Fresh screenshot inference ~30 s/call on CPU VM;",
            "this recording was cache-assisted, waits trimmed.",
        ], 6),
    ]
    lst = os.path.join(SEG, "list.txt")
    with open(lst, "w") as f:
        for s in segs:
            f.write(f"file '{s}'\n")
    out = os.path.join(DEMO, "demo.mp4")
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0",
                    "-i", lst, "-c", "copy", out],
                   check=True, capture_output=True)
    dur = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", out], capture_output=True, text=True).stdout
    print("wrote", out, "duration_s", dur.strip())


if __name__ == "__main__":
    main()
