from src.app import app


def main() -> None:
    app.run(debug=False, port=5000)


if __name__ == '__main__':
    main()
