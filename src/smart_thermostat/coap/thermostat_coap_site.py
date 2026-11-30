""" The resources of the CoAP thermostat """

import aiocoap.resource as resource

from smart_thermostat.coap.actuator_resource import ActuatorResource
from smart_thermostat.coap.coap_thermostat_publisher import CoapThermostatPublisher
from smart_thermostat.coap.temperature_resource import TemperatureResource
from smart_thermostat.thermostat.thermostat import Thermostat


class ThermostatCoapSite:
    """
    /temperature    GET (observable)          latest temperature, SenML+JSON   (C-04)
    /actuator       GET (observable), PUT     actuator state and commands      (C-05, C-06)
    /.well-known/core                         resource discovery (link format)

    Usage: create the site, give `publisher` to the Thermostat, then call connect(thermostat) and build().
    """

    def __init__(self) -> None:
        self.temperature_resource: TemperatureResource = TemperatureResource()
        self.actuator_resource: ActuatorResource = ActuatorResource()
        self.publisher: CoapThermostatPublisher = CoapThermostatPublisher(self.temperature_resource,
                                                                          self.actuator_resource)

    def connect(self, thermostat: Thermostat) -> None:
        """ The PUT commands of /actuator are applied to this thermostat """
        self.actuator_resource.thermostat = thermostat

    def build(self) -> resource.Site:
        site: resource.Site = resource.Site()
        site.add_resource([".well-known", "core"], resource.WKCResource(site.get_resources_as_linkheader))
        site.add_resource(["temperature"], self.temperature_resource)
        site.add_resource(["actuator"], self.actuator_resource)
        return site
