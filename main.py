import sys
import os
from PyQt6.QtWidgets import QApplication
from ui.main_window import MainWindow


def main():
    # Фикс для корректных путей при запуске из IDE или консоли
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    app = QApplication(sys.argv)
    app.setApplicationName("Verbrannte Erde")

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == '__main__':
    main()