<!-- markdownlint-disable -->
<div align="center">

<img width="128" src="https://github.com/BuildTheEarth/assets/blob/main/logos/logo_tools.gif?raw=true" />

# bte-projection

_Python implementation of the BuildTheEarth projection._

![official](https://go.buildtheearth.net/official-shield)
[![chat](https://img.shields.io/discord/706317564904472627.svg?color=768AD4&label=discord&logo=https%3A%2F%2Fdiscordapp.com%2Fassets%2F8c9701b98ad4372b58f13fd9f65f966e.svg)](https://discord.gg/buildtheearth)

</div>
<!-- markdownlint-restore -->

## Installation

```sh
pip install "git+https://github.com/BuildTheEarth/projection#subdirectory=python"
```

## Usage

The package exports two functions, `to_geo` and `to_minecraft`, plus their batch variants `to_geo_batch` and `to_minecraft_batch`. You can find their usage below:

### `to_geo`

Converts Minecraft `x` and `z` coordinates to geographical `latitude` and `longitude` pairs.

```py
from bte_projection import to_geo, MinecraftCoordinate

# or: minecraft_coordinates = (4411832, -4736410)
minecraft_coordinates = MinecraftCoordinate(x=4411832, z=-4736410)

geographical_coordinates = to_geo(minecraft_coordinates)

print(geographical_coordinates)  # GeographicalCoordinate(latitude=49.558426293456534, longitude=22.810605505503275)
print(geographical_coordinates.latitude, geographical_coordinates.longitude)
```

### `to_minecraft`

Converts geographical `latitude` and `longitude` coordinates to Minecraft `x` and `z` pairs.

```py
from bte_projection import to_minecraft, GeographicalCoordinate

# or: geographical_coordinates = (49.55843154291236, 22.810606562070433)
geographical_coordinates = GeographicalCoordinate(latitude=49.55843154291236, longitude=22.810606562070433)

minecraft_coordinates = to_minecraft(geographical_coordinates)

print(minecraft_coordinates)  # MinecraftCoordinate(x=4411832.184222013, z=-4736410.598983682)
print(minecraft_coordinates.block_x, minecraft_coordinates.block_z)  # 4411832 -4736410
```

### `to_geo_batch` / `to_minecraft_batch`

Convert a list of coordinates at once.

```py
from bte_projection import to_geo_batch, to_minecraft_batch

to_minecraft_batch([(49.55843154291236, 22.810606562070433), (40.7128, -74.006)])
to_geo_batch([(4411832, -4736410), (-8454731, -1061719)])
```

### Errors

Coordinates outside the projection (or non-finite input) raise `OutOfProjectionBoundsError`, a subclass of `ValueError`.

```py
from bte_projection import to_geo, OutOfProjectionBoundsError

try:
    to_geo((1e9, 1e9))
except OutOfProjectionBoundsError:
    print("Out of bounds")
```

## Contribute

This package is part of [a repository](https://github.com/BuildTheEarth/projection) containing the implementation of the projection in different languages. If you want to contribute a new language, please read thru the [specification](../core-spec/SPECIFICATION.md).

To run the tests:

```sh
python -m venv .venv
.venv/bin/pip install -e ".[test]"   # Windows: .venv\Scripts\pip
.venv/bin/pytest
```
