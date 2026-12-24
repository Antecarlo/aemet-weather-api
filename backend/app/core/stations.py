"""The stations this API serves.

Only AEMET's two meteorological Antarctic stations report temperature, pressure and wind; the
radiometric ones (89064R, 89064RA) do not, so they are left out on purpose. Adding a station is
one line here. Names and coordinates are AEMET's, copied from its records.
"""

from types import MappingProxyType

from app.processing.models import Station

STATIONS = MappingProxyType(
    {
        station.station_id: station
        for station in (
            Station("89064", "JCI Estacion meteorologica", -62.66325, -60.38959, 12.0),
            Station("89070", "GdC Estacion meteorologica", -62.97697, -60.67528, 12.0),
        )
    }
)
