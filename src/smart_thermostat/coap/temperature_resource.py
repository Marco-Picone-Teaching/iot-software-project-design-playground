""" CoAP resource /temperature of the CoAP thermostat (C-04) """

import aiocoap
import aiocoap.resource as resource
from aiocoap.numbers import ContentFormat

from smart_thermostat.codec.senml_temperature_codec import SenmlTemperatureCodec
from smart_thermostat.model.temperature_measurement import TemperatureMeasurement


class TemperatureResource(resource.ObservableResource):
    """
    GET /temperature (observable)
        2.05 Content, Content-Format 110 (application/senml+json): the latest measurement
        5.03 Service Unavailable before the first measurement
    Observers receive a notification at every new measurement.
    """

    # Content-Format 110 (application/senml+json). Careful: ContentFormat.SENML is 112, the CBOR version of SenML
    SENML_JSON_FORMAT: ContentFormat = ContentFormat.by_media_type(SenmlTemperatureCodec.MEDIA_TYPE)

    def __init__(self) -> None:
        super().__init__()
        self.codec: SenmlTemperatureCodec = SenmlTemperatureCodec()
        self.latest: TemperatureMeasurement | None = None

    def update(self, measurement: TemperatureMeasurement) -> None:
        """ Store the new measurement and notify the observers """
        self.latest = measurement
        self.updated_state()

    async def render_get(self, request: aiocoap.Message) -> aiocoap.Message:
        if self.latest is None:
            return aiocoap.Message(code=aiocoap.SERVICE_UNAVAILABLE)
        return aiocoap.Message(code=aiocoap.CONTENT, payload=self.codec.encode([self.latest]).encode("utf-8"),
                               content_format=self.SENML_JSON_FORMAT)
