#!/usr/bin/env python3
"""
Port Whisperer - A beautiful CLI tool to see what's running on your ports
Python port with Docker container support
"""

import argparse
import subprocess
import re
import os
import sys
from typing import List, Dict


def run_cmd(cmd: str) -> str:
    try:
        result = subprocess.run(
            cmd, shell=True, capture_output=True, text=True, timeout=10
        )
        return result.stdout.strip()
    except Exception:
        return ""


def get_docker_ports() -> List[Dict]:
    """Get Docker container port mappings"""
    output = run_cmd("docker ps --format '{{.ID}}|{{.Names}}|{{.Image}}|{{.Ports}}'")
    if not output:
        return []

    ports = []
    for line in output.split("\n"):
        if not line:
            continue
        parts = line.split("|")
        if len(parts) < 4:
            continue

        container_id, name, image, port_str = parts[0], parts[1], parts[2], parts[3]

        if port_str:
            host_port = ""
            container_port = ""
            mapping_display = ""

            host_match = re.search(r"0\.0\.0\.0:(\d+)->(\d+)", port_str)
            if host_match:
                host_port = host_match.group(1)
                container_port = host_match.group(2)
                mapping_display = f"{host_port} → {container_port}"

            if not mapping_display:
                host_match = re.search(r"::(\d+)->(\d+)", port_str)
                if host_match:
                    host_port = host_match.group(1)
                    container_port = host_match.group(2)
                    mapping_display = f"{host_port} → {container_port}"

            if host_port:
                ports.append(
                    {
                        "port": host_port,
                        "container_port": container_port,
                        "process": "docker",
                        "pid": container_id[:12],
                        "project": name,
                        "source": "docker",
                        "mapping": mapping_display,
                        "full_mapping": port_str,
                    }
                )

            if not host_port:
                internal_match = re.search(r"(\d+)/tcp", port_str)
                if internal_match:
                    container_port = internal_match.group(1)
                    ports.append(
                        {
                            "port": "-",
                            "container_port": container_port,
                            "process": "docker",
                            "pid": container_id[:12],
                            "project": name,
                            "source": "docker",
                            "mapping": f"internal only → {container_port}",
                            "full_mapping": port_str,
                        }
                    )
        else:
            ports.append(
                {
                    "port": "-",
                    "container_port": "-",
                    "process": "docker",
                    "pid": container_id[:12],
                    "project": name,
                    "source": "docker",
                    "mapping": "no ports",
                    "full_mapping": "",
                }
            )
    return ports


def get_host_ports() -> List[Dict]:
    """Get host process ports using ss"""
    output = run_cmd("ss -tlnp")
    if not output:
        return []

    ports = []
    lines = output.split("\n")[1:]

    for line in lines:
        parts = line.split()
        if len(parts) < 6:
            continue

        addr = parts[3]
        match = re.search(r":(\d+)$", addr)
        if not match:
            continue

        port = match.group(1)

        pid_match = re.search(r"pid=(\d+)", line)
        pid = pid_match.group(1) if pid_match else "?"

        cmd_match = re.search(r'"([^"]+)"', line)
        process = cmd_match.group(1).split("/")[-1] if cmd_match else "?"

        ports.append(
            {
                "port": port,
                "process": process,
                "pid": pid,
                "project": "-",
                "source": "host",
                "mapping": addr,
            }
        )

    return ports


def print_section(title: str, ports: List[Dict], show_container_port: bool = False):
    if not ports:
        return

    if show_container_port:
        header = f"\n{' ' + title + ' ':=^82}"
        subheader = (
            f" {'HOST':<6} {'CONTAINER':<10} {'PID':<10} {'NAME':<25} {'MAPPING':<15}"
        )
        separator = "-" * 82

        print(header)
        print(subheader)
        print(separator)

        for p in ports:
            host = f":{p['port']}" if p["port"] != "-" else "-"
            container = p.get("container_port", "-")[:10]
            pid = str(p["pid"])[:10]
            name = p["project"][:25]
            mapping = p.get("mapping", "")[:15]

            print(f" {host:<5} {container:<10} {pid:<10} {name:<25} {mapping:<15}")
    else:
        header = f"\n{' ' + title + ' ':=^82}"
        subheader = (
            f" {'PORT':<8} {'PID':<8} {'PROCESS':<15} {'PROJECT':<30} {'MAPPING':<20}"
        )
        separator = "-" * 82

        print(header)
        print(subheader)
        print(separator)

        for p in ports:
            port = f":{p['port']}" if p["port"] else "-"
            pid = str(p["pid"])[:8]
            process = p["process"][:15]
            project = p["project"][:30]
            mapping = p.get("mapping", "")[:20]

            print(f" {port:<7} {pid:<8} {process:<15} {project:<30} {mapping:<20}")

    print(f"\n  {len(ports)} ports")


def get_process_tree(pid: str) -> str:
    """Get process tree for a PID"""
    output = run_cmd(f"pstree -p {pid} 2>/dev/null || ps auxf --ppid {pid} 2>/dev/null")
    return output if output else "No tree available"


def main():
    parser = argparse.ArgumentParser(
        description="Port Whisperer - See what's running on your ports"
    )
    parser.add_argument("port", nargs="?", help="Specific port to inspect")
    parser.add_argument(
        "--all", action="store_true", help="Show all ports (including system)"
    )
    parser.add_argument(
        "-t", "--tree", action="store_true", help="Show process tree in details"
    )

    args = parser.parse_args()

    docker_ports = get_docker_ports()
    host_ports = get_host_ports() if args.all else []

    if args.port:
        found = False
        all_ports = docker_ports + host_ports
        for p in all_ports:
            if p["port"] == args.port:
                print(f"\n  Port {args.port} details:")
                print(f"    Process: {p['process']}")
                print(f"    PID: {p['pid']}")
                print(f"    Project: {p['project']}")
                print(f"    Source: {p['source']}")
                if p.get("container_port"):
                    print(f"    Host Port: {p['port']}")
                    print(f"    Container Port: {p['container_port']}")
                elif p.get("mapping"):
                    print(f"    Mapping: {p['mapping']}")
                if args.tree:
                    if p["source"] == "host" and p["pid"] not in ["docker", "-"]:
                        tree = get_process_tree(p["pid"])
                        if tree:
                            print(f"\n  Process tree:")
                            print("    " + tree.replace("\n", "\n    "))
                    elif p["source"] == "docker":
                        started = run_cmd(
                            f"docker inspect {p['pid']} --format '{{{{.State.StartedAt}}}}' 2>/dev/null"
                        )
                        if started:
                            print(f"    Container started: {started}")
                found = True
                break
        if not found:
            print(f"\n  No process found on port {args.port}\n")
    else:
        print("\n" + " Port Whisperer ".center(82, "="))
        print_section("Docker Containers", docker_ports, show_container_port=True)
        if args.all:
            print_section("Host Processes", host_ports)

        total = len(docker_ports) + (len(host_ports) if args.all else 0)
        print(f"\n  Total: {total} ports active\n")


if __name__ == "__main__":
    main()
