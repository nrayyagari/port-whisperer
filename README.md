# Port Whisperer

A beautiful CLI tool to see what's running on your ports - with Docker container support.

## Features

- Shows Docker container port mappings (host → container)
- Shows host processes listening on ports
- Process tree visualization (-t flag)
- Clear host/container port distinction

## Install

```bash
pip install -e .
```

Or run directly:

```bash
python main.py
```

## Usage

```bash
# Show all Docker container ports
python main.py

# Include host processes
python main.py --all

# Inspect specific port
python main.py 7092

# Show process tree
python main.py 7092 --all -t
```

## Options

- `port` - Specific port to inspect
- `--all` - Show all ports including host processes
- `-t, --tree` - Show process tree in details