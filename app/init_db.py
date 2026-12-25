from .database import init_db


def main() -> None:
    path = init_db(seed=True)
    print(f"Database initialized: {path}")


if __name__ == "__main__":
    main()
