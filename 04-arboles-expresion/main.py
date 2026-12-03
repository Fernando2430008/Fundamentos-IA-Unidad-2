"""Ejecuta la aplicación de escritorio con: python main.py."""
import sys

if __name__ == "__main__":
    try:
        from expression_lab.window import run
    except ImportError as exc:
        print("Faltan dependencias. Ejecuta instalar.bat o: python -m pip install -r requirements.txt")
        print(exc)
        raise SystemExit(1)
    sys.exit(run())
