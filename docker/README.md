# Docker — S-MANET

Build and run the S-MANET CLI in a container.

## 1. Build the image

From the **project root** (`smanet/`):

```bash
docker build -t smanet -f docker/Dockerfile .
```

## 2. Run (show help)

```bash
docker run --rm smanet
```

## 3. Run server or client

```bash
docker run --rm -p 9000:9000 smanet server
docker run --rm smanet client --help
```

Adjust ports and arguments as needed for your topology. Use `--network host` if you need host networking.

## 4. Optional dependencies

If the image is built with optional deps (e.g. yaml), they are already included when using `pip install -e .` with pyproject.toml.
