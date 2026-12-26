# Introduction

Welcome to the IDA documentation.

## Getting Started

The `Makefile` system provides an interface for all development functionality.

You can get `make` help at any time with:

```bash
make
# Which is an alias for...
make help
```

### API keys

The development database needs no credentials of yours: `docker-compose.yml`
sets them. The keys for the services outside it (the DAM's API, Zotero and
Plausible) come from `config/env.web.dev`, which is gitignored. Ask a maintainer
for its contents and create the file before you start the stack, because compose
mounts it into the app container.

### Initialization

To initialize the developer environment for the first time, invoke the
following.

```bash
make init
make db.migrate
make app.manage args="ensure_tenants"
make app.manage args="ensure_oauth"
make app.manage args="create_superuser"
```

Once everything is built you can come back and start the environment
at anytime with:

```bash
make dev
```

This command will also tail the Docker logs in the terminal for your
reference.
