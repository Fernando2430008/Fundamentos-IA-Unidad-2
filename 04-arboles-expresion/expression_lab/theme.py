"""Paleta clara completa, independiente del tema de Windows."""
from PySide6.QtGui import QColor, QPalette


def light_palette():
    palette = QPalette()
    colors = {
        "Window": "#eef2f6", "WindowText": "#24374a", "Base": "#ffffff",
        "AlternateBase": "#f4f7fa", "Text": "#24374a", "Button": "#f3f6f9",
        "ButtonText": "#24374a", "Highlight": "#d4e2ff", "HighlightedText": "#203e88",
        "ToolTipBase": "#203346", "ToolTipText": "#ffffff", "Link": "#3155b5",
        "LinkVisited": "#694099", "PlaceholderText": "#586b7c", "BrightText": "#ffffff",
        "Light": "#ffffff", "Midlight": "#f4f7fa", "Mid": "#bbc8d5",
        "Dark": "#8393a5", "Shadow": "#475f75", "Accent": "#3155b5",
    }
    for name, color in colors.items():
        palette.setColor(getattr(QPalette.ColorRole, name), QColor(color))
    for role in (QPalette.ColorRole.WindowText, QPalette.ColorRole.Text, QPalette.ColorRole.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled, role, QColor("#7b8997"))
    return palette
