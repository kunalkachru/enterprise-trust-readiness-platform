from etrp.config import Settings


def build_uvicorn_config(settings: Settings) -> dict[str, object]:
    return {
        "app": "etrp.app:create_app",
        "factory": True,
        "host": settings.dev_host,
        "port": settings.dev_port,
        "reload": settings.dev_reload,
    }


def main() -> None:
    import uvicorn

    uvicorn.run(**build_uvicorn_config(Settings.from_env()))


if __name__ == "__main__":
    main()
