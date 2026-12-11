import argparse
import json
import sys
from contextlib import nullcontext
from datetime import datetime
from pathlib import Path
from subprocess import SubprocessError

from . import macos, protocol


def main() -> None:
    parser = argparse.ArgumentParser(prog="ipsmax")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("detect", help="List matching USB serial bridges without opening a port")
    prepare = commands.add_parser("prepare", help="Convert and build upload blocks offline")
    upload = commands.add_parser("upload", help="Write a logo over USB after explicit confirmation")
    recover = commands.add_parser("recover", help="Recover a PNG from a saved upload, without using USB")
    recover.add_argument("input", type=Path)
    recover.add_argument("--output", type=Path, required=True)
    recover.add_argument("--tx-log", action="store_true", help="Read one copied upload from a text log")
    for command in (prepare, upload):
        command.add_argument("image", type=Path)
        command.add_argument("--colors", type=int, choices=range(1, 5), default=4)
        command.add_argument("--dither", action="store_true")
    prepare.add_argument("--slot", type=int, choices=range(1, 11), default=1)
    prepare.add_argument("--preview", type=Path)
    prepare.add_argument("--output", type=Path)
    prepare.add_argument("--hex", action="store_true")
    upload.add_argument("--slot", type=int, choices=range(1, 11), required=True)
    upload.add_argument("--port", help="Select a port from ipsmax detect")
    upload.add_argument("--log", type=Path, help="Save timestamped TX/RX hex to a new file")
    args = parser.parse_args()
    try:
        if args.command == "detect":
            print(json.dumps(macos.detect(), indent=2))
            return
        if args.command == "recover":
            from .recovery import capture_from_log, image_from_capture

            data = capture_from_log(args.input.read_text(encoding="utf-8")) if args.tx_log else args.input.read_bytes()
            slot, image = image_from_capture(data)
            with args.output.open("xb") as stream:
                image.save(stream, format="PNG")
            print(f"Recovered the image sent to slot {slot}: {args.output}")
            return
        from .images import convert

        preview, palette, indices = convert(args.image, args.colors, args.dither)
        if args.command == "prepare" and args.preview:
            with args.preview.open("xb") as stream:
                preview.save(stream, format="PNG")
        rle = protocol.encode_rle(indices)
        blocks = protocol.upload_blocks(args.slot, palette, rle)
        if args.command == "upload":
            run_upload(args, blocks)
            return
        if args.output:
            with args.output.open("xb") as stream:
                stream.write(b"".join(blocks))
        print(f"Slot {args.slot}, {len(palette)} colors, {len(rle)} RLE bytes, {len(blocks)} blocks")
        if args.hex:
            for number, block in enumerate(blocks):
                print(f"{number:02d} ({len(block):3d} B) {block.hex(' ')}")
    except (OSError, ValueError, SubprocessError, ImportError, EOFError, KeyboardInterrupt) as error:
        parser.exit(1, f"ipsmax: {error}\n")


def run_upload(args, blocks) -> None:
    from .transport import upload

    ports = detected_ports()
    if args.port:
        if args.port not in ports:
            raise ValueError("The requested port is not a matching detected USB bridge")
        path = args.port
    else:
        if len(ports) != 1:
            raise ValueError("Use ipsmax detect and select a single matching port with --port")
        path = next(iter(ports))
    if not sys.stdin.isatty():
        raise ValueError("Upload requires an interactive terminal confirmation")
    print(f"Image: {args.image.resolve()} | Port: {path} | Slot: {args.slot}", flush=True)
    phrase = f"WRITE {args.slot}"
    if input(f"Turn the GBA on. This can overwrite the slot. Type {phrase} to proceed: ") != phrase:
        raise ValueError("Confirmation did not match")
    if detected_ports().get(path) != ports[path]:
        raise ValueError("Target USB connection changed after confirmation")
    with args.log.open("x", encoding="utf-8") if args.log else nullcontext(sys.stderr) as log:
        print(f"# {path} slot={args.slot} image={args.image.name}", file=log, flush=True)

        def trace(direction, block, data):
            stamp = datetime.now().astimezone().isoformat(timespec="milliseconds")
            print(f"{stamp} {direction} {block:02d} {len(data):3d} {data.hex(' ')}", file=log, flush=True)

        upload(path, blocks, trace)
    print(f"Slot {args.slot}: all expected ACK bytes received. Check the logo on the GBA.")


def detected_ports() -> dict:
    return {
        port: (device["location_id"], device["session_id"])
        for device in macos.detect()
        for port in device["ports"]
    }


if __name__ == "__main__":
    main()
