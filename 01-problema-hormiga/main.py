"""Punto de entrada principal para el problema de la hormiga (GUI o CLI)."""

from __future__ import annotations

import sys


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if "--cli" in args or "-h" in args or "--help" in args:
        if "--cli" in args:
            args.remove("--cli")
        from ant_solver.cli import run_cli

        return run_cli(args)

    try:
        from ant_solver.gui import launch_gui
    except ModuleNotFoundError as exc:
        if exc.name and exc.name.startswith("PySide6"):
            print(
                "Error: PySide6 no está instalado en este intérprete de Python.\n"
                "Soluciones:\n"
                "  1) Ejecuta 'iniciar.bat' (prepara e inicia el entorno automático).\n"
                "  2) O usa el modo consola sin GUI: python main.py --cli --algo all",
                file=sys.stderr,
            )
            return 1
        raise

    return launch_gui()


if __name__ == "__main__":
    raise SystemExit(main())
