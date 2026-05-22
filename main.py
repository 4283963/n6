import sys
import os
from PyQt5.QtWidgets import QApplication

from storage import Storage, _resolve_data_path
from ui import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    data_file = _resolve_data_path("records.json")
    storage = Storage(data_file)

    window = MainWindow(storage)
    window.show()

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
