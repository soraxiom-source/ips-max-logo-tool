"""List matching Apple USB serial interfaces through IOKit registry metadata."""

import re
import subprocess


def detect() -> list[dict]:
    output = subprocess.check_output(
        ["/usr/sbin/ioreg", "-l", "-w", "0", "-r", "-c", "IOUSBHostDevice", "-p", "IOService"],
        text=True,
    )
    devices = []
    stack = []
    for line in output.splitlines():
        node = re.match(r"^([ |]*)\+-o .*?<class ([^,>]+)", line)
        if node:
            depth = len(node[1])
            while stack and stack[-1][0] >= depth:
                stack.pop()
            properties = {}
            if node[2] == "IOUSBHostDevice":
                properties["ports"] = set()
                devices.append(properties)
            stack.append((depth, properties))
            continue
        prop = re.match(r'^([ |]*)"([^"]+)" = (.*)$', line)
        if not prop or not stack or len(prop[1]) != stack[-1][0] + 6:
            continue
        key, value = prop[2], prop[3]
        if key == "IOCalloutDevice":
            for _, ancestor in reversed(stack):
                if "ports" in ancestor:
                    ancestor["ports"].add(value.strip('"'))
                    break
        elif "ports" in stack[-1][1]:
            stack[-1][1][key] = value
    return [
        {
            "vid": "1a86", "pid": "7523",
            "product": device.get("USB Product Name", "").strip('"'),
            "location_id": int(device["locationID"]),
            "session_id": device.get("sessionID"),
            "ports": sorted(device["ports"]),
        }
        for device in devices
        if (device.get("idVendor"), device.get("idProduct")) == ("6790", "29987")
    ]
