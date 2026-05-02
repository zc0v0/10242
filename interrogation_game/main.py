import sys
import os

game_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, game_dir)

from ui.main_window import MainWindow


def main():
    app = MainWindow()
    app.mainloop()


if __name__ == "__main__":
    main()
