"""<<main>> Main — точка входа приложения."""
from parcelflow.injector import ApplicationInjector


class Main:
    @staticmethod
    def main() -> None:
        ApplicationInjector().createApplication()


if __name__ == "__main__":
    Main.main()
