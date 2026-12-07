""" The HTTP interface of the collector (CTR.4): the Flask application with its RESTful resources (SWD.4.3) """

from flask import Flask, Response, request
from flask_restful import Api, Resource
from werkzeug.exceptions import MethodNotAllowed, NotFound

from smart_thermostat.collector.data_collector import DataCollector
from smart_thermostat.http.actuator_history_resource import ActuatorHistoryResource
from smart_thermostat.http.current_actuator_resource import CurrentActuatorResource
from smart_thermostat.http.current_temperature_resource import CurrentTemperatureResource
from smart_thermostat.http.device_list_resource import DeviceListResource
from smart_thermostat.http.device_resource import DeviceResource
from smart_thermostat.http.temperature_history_resource import TemperatureHistoryResource
from smart_thermostat.http.temperature_statistics_resource import TemperatureStatisticsResource


class CollectorHttpApi(Api):
    """
    Builds the Flask application and registers every resource on its URI, giving it the DataCollector. The errors
    raised by the framework itself (404 for an unknown URI, 405 for a method that a resource does not offer) are
    written as every other Error (CTR.1.6).
    """

    BASE_PATH: str = "/api"
    DEVICE: str = "/devices/<string:device_id>"

    def __init__(self, collector: DataCollector) -> None:
        self.app: Flask = Flask(__name__)
        super().__init__(self.app, catch_all_404s=True)
        resources: list[tuple[type[Resource], str]] = [
            (DeviceListResource, "/devices"),
            (DeviceResource, self.DEVICE),
            (CurrentTemperatureResource, self.DEVICE + "/temperature/current"),
            (TemperatureHistoryResource, self.DEVICE + "/temperature/history"),
            (TemperatureStatisticsResource, self.DEVICE + "/temperature/statistics"),
            (CurrentActuatorResource, self.DEVICE + "/actuator/current"),
            (ActuatorHistoryResource, self.DEVICE + "/actuator/history"),
        ]
        for resource, path in resources:
            self.add_resource(resource, self.BASE_PATH + path, resource_class_kwargs={"collector": collector})

    def handle_error(self, e: Exception) -> Response:
        if isinstance(e, MethodNotAllowed):
            response: Response = self.make_response(
                {"error": f"method {request.method} not allowed on {request.path}"}, 405)
            response.headers["Allow"] = ", ".join(e.valid_methods or [])
            return response
        if isinstance(e, NotFound):
            return self.make_response({"error": f"resource {request.path} not found"}, 404)
        return self.make_response({"error": "internal error"}, 500)
