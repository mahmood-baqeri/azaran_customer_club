
import argparse
import logging
import os
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

ADMIN = Path(__file__).resolve().parent
DJANGO = ADMIN / "django_core"
FRONT = ADMIN.parent / "front"
LOG_DIR = ADMIN / "logs"


def log_output(label, process):
    with process.stdout:
        for line in process.stdout:
            logging.info("[%s] %s", label, line.rstrip())


def is_port_in_use(port, host="127.0.0.1"):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex((host, int(port))) == 0


def kill_port_processes(port):
    port = str(port)

    logging.info("Checking port %s", port)

    if os.name == "nt":
        result = subprocess.run(
            ["netstat", "-ano", "-p", "tcp"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )

        pids = set()

        for line in result.stdout.splitlines():
            parts = line.split()

            if len(parts) < 5:
                continue

            local_address = parts[1]
            state = parts[3]
            pid = parts[4]

            if (
                local_address.endswith(f":{port}")
                and state.upper() == "LISTENING"
                and pid.isdigit()
                and int(pid) != os.getpid()
            ):
                pids.add(pid)

        for pid in pids:
            logging.warning(
                "Stopping PID=%s using port %s",
                pid,
                port,
            )

            subprocess.run(
                ["taskkill", "/PID", pid, "/T", "/F"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )

    else:
        result = subprocess.run(
            ["fuser", "-n", "tcp", port],
            capture_output=True,
            text=True,
        )

        pids = set(result.stdout.split())

        for pid in pids:
            if pid.isdigit() and int(pid) != os.getpid():
                logging.warning(
                    "Stopping PID=%s using port %s",
                    pid,
                    port,
                )

                subprocess.run(
                    ["kill", "-TERM", pid],
                    check=False,
                )

    # Wait until port becomes free
    deadline = time.time() + 10

    while time.time() < deadline:
        if not is_port_in_use(port):
            logging.info("Port %s is free", port)
            return

        time.sleep(0.25)

    raise OSError(
        f"Port {port} is still in use after attempting to stop its process."
    )


def stop_services(processes):
    for _, process in reversed(processes):
        if process.poll() is None:
            if os.name == "nt":
                subprocess.run(
                    [
                        "taskkill",
                        "/PID",
                        str(process.pid),
                        "/T",
                        "/F",
                    ],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    check=False,
                )
            else:
                try:
                    os.killpg(process.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass

    for _, process in processes:
        try:
            process.wait(timeout=8)

        except subprocess.TimeoutExpired:
            if os.name == "nt":
                process.kill()
            else:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass

            process.wait()


def main():
    parser = argparse.ArgumentParser(
        description="Customer Club development launcher"
    )

    parser.add_argument(
        "target",
        nargs="?",
        choices=("backend", "react", "all"),
        default="backend",
    )

    args = parser.parse_args()

    LOG_DIR.mkdir(exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(
                LOG_DIR / "run.log",
                encoding="utf-8",
            ),
        ],
    )

    processes = []
    readers = []

    env = {
        **os.environ,
        "PYTHONPATH": os.pathsep.join(
            filter(
                None,
                (
                    str(ADMIN),
                    str(DJANGO),
                    os.getenv("PYTHONPATH"),
                ),
            )
        ),
        "PYTHONUNBUFFERED": "1",
        "PYTHONIOENCODING": "utf-8",
    }

    def start(label, command, cwd):
        logging.info("Starting %s", label)

        process = subprocess.Popen(
            command,
            cwd=cwd,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            start_new_session=os.name != "nt",
            creationflags=(
                subprocess.CREATE_NEW_PROCESS_GROUP
                if os.name == "nt"
                else 0
            ),
        )

        processes.append((label, process))

        reader = threading.Thread(
            target=log_output,
            args=(label, process),
            daemon=True,
        )

        reader.start()
        readers.append(reader)

    def stop_on_signal(signum, frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, stop_on_signal)

    if hasattr(signal, "SIGBREAK"):
        signal.signal(signal.SIGBREAK, stop_on_signal)

    try:
        host = os.getenv("BACKEND_HOST", "127.0.0.1")
        django_port = os.getenv("DJANGO_PORT", "8000")
        api_port = os.getenv("FASTAPI_PORT", "8001")
        react_port = os.getenv("REACT_PORT", "3000")

        backend_host = (
            "127.0.0.1"
            if host == "0.0.0.0"
            else host
        )

        env["VITE_CLUB_DJANGO_ORIGIN"] = (
            f"http://{backend_host}:{django_port}"
        )

        env["VITE_CLUB_FASTAPI_ORIGIN"] = (
            f"http://{backend_host}:{api_port}"
        )

        # Free ports before starting services
        logging.info("===== FREEING PORTS =====")

        if args.target in ("backend", "all"):
            kill_port_processes(django_port)
            kill_port_processes(api_port)

        if args.target in ("react", "all"):
            kill_port_processes(react_port)

        logging.info("===== PORTS READY =====")

        # Start Django and FastAPI
        if args.target in ("backend", "all"):

            venv_python = ADMIN / ".venv" / (
                "Scripts/python.exe"
                if os.name == "nt"
                else "bin/python"
            )

            python = (
                str(venv_python)
                if venv_python.is_file()
                else sys.executable
            )

            for label, module, port, reload_key in (
                (
                    "Django",
                    "config.asgi:application",
                    django_port,
                    "ENABLE_DJANGO_RELOAD",
                ),
                (
                    "FastAPI",
                    "fastapi_core.asgi:application",
                    api_port,
                    "ENABLE_FASTAPI_RELOAD",
                ),
            ):

                command = [
                    python,
                    "-m",
                    "uvicorn",
                    module,
                    "--host",
                    host,
                    "--port",
                    port,
                ]

                if os.getenv(reload_key, "").lower() in {
                    "1",
                    "true",
                    "yes",
                    "on",
                }:
                    command += [
                        "--reload",
                        "--reload-dir",
                        str(DJANGO),
                        "--reload-dir",
                        str(ADMIN / "fastapi_core"),
                    ]

                start(label, command, DJANGO)

        # Start React / Vite
        if args.target in ("react", "all"):

            node = shutil.which("node")

            vite = (
                FRONT
                / "node_modules"
                / "vite"
                / "bin"
                / "vite.js"
            )

            if not node or not vite.is_file():
                raise OSError(
                    "React requires Node.js and frontend dependencies "
                    "installed in front/"
                )

            start(
                "React",
                [
                    node,
                    str(vite),
                    "--host",
                    host,
                    "--port",
                    react_port,
                    "--strictPort",
                ],
                FRONT,
            )

        # Monitor services
        while True:
            for label, process in processes:
                code = process.poll()

                if code is not None:
                    logging.error(
                        "%s exited with status %s",
                        label,
                        code,
                    )

                    return code if code > 0 else 1

            time.sleep(0.25)

    except KeyboardInterrupt:
        logging.info("Stopping services")
        return 0

    except OSError as error:
        logging.error("%s", error)
        return 1

    finally:
        stop_services(processes)

        for reader in readers:
            reader.join(timeout=2)


if __name__ == "__main__":
    raise SystemExit(main())
